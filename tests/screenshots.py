#!/usr/bin/env python3
"""Capture report screenshots (server must run on :8765)."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
OUT = Path(__file__).resolve().parent.parent / "docs/screenshots"
BASE = "http://localhost:8765"

async def shot(b, name, w, h, lang, action=None, full=False, element=None, scale=1):
    ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=scale, reduced_motion="reduce", bypass_csp=True,
                              permissions=["clipboard-read", "clipboard-write"])
    p = await ctx.new_page()
    await p.goto(f"{BASE}/?lang={lang}")
    await p.wait_for_load_state("networkidle")
    await p.evaluate("document.fonts.ready")
    await p.evaluate("""() => Promise.all([...document.images].map(i => { i.loading = 'eager';
        return i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; }); }))""")
    for y in range(0, 16000, 700):
        await p.evaluate(f"window.scrollTo(0,{y})"); await p.wait_for_timeout(40)
    await p.evaluate("window.scrollTo(0,0)"); await p.wait_for_timeout(500)
    if action: await action(p)
    await p.wait_for_timeout(250)
    if element:
        await p.add_style_tag(content=".site-header{visibility:hidden}")
        await p.locator(element).screenshot(path=str(OUT / f"{name}.png"))
    else:
        await p.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
    await ctx.close()

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path="/usr/bin/google-chrome")
        for lang in ("kk", "ru", "en"):
            await shot(b, f"desktop_home_{lang}", 1440, 900, lang)
            await shot(b, f"mobile_home_{lang}", 390, 844, lang, scale=2)
            await shot(b, f"desktop_full_{lang}", 1440, 900, lang, full=True)
        await shot(b, "tablet_home_ru", 768, 1024, "ru")
        for sec in ("about", "interests", "journey", "experience", "process", "contact"):
            async def go(p, sec=sec):
                await p.evaluate(f"location.hash = '{sec}'"); await p.wait_for_timeout(900)
                for y in range(0, 6000, 600):
                    await p.evaluate(f"window.scrollTo(0,{y})"); await p.wait_for_timeout(40)
                await p.evaluate("window.scrollTo(0,0)"); await p.wait_for_timeout(400)
            await shot(b, f"section_{sec}_en", 1440, 900, "en", action=go, full=True)
            await shot(b, f"section_{sec}_ru_mobile", 390, 844, "ru", action=go, scale=1)
        async def menu(p):
            await p.click(".menu-toggle"); await p.wait_for_timeout(400)
        await shot(b, "mobile_menu_ru", 390, 844, "ru", action=menu, scale=2)
        async def copy(p):
            await p.evaluate("location.hash = 'contact'"); await p.wait_for_timeout(900); await p.click("#copy-email")
        await shot(b, "copy_feedback_kk", 1440, 900, "kk", action=copy, element=".contact-cards")
        async def chip(p):
            await p.click(".topics a[href='#t-books']"); await p.wait_for_timeout(1400)
        await shot(b, "topic_jump_books_ru", 1440, 900, "ru", action=chip)
        await shot(b, "topic_jump_books_kk_mobile", 390, 844, "kk", action=chip, scale=2)
        async def nf(p):
            await p.goto(f"{BASE}/404.html?lang=ru"); await p.wait_for_load_state("networkidle")
        await shot(b, "page_404_ru", 1280, 720, "ru", action=nf)
        async def focus(p):
            await p.keyboard.press("Tab")
        await shot(b, "keyboard_skiplink_en", 1280, 400, "en", action=focus)
        await b.close()
asyncio.run(main())

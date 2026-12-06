#!/usr/bin/env python3
"""Automated test suite for the personal website (Playwright + axe-core).

Usage:
    python3 -m http.server 8765        # from the project root, in another terminal
    python3 tests/run_tests.py [--base http://localhost:8765] [--out docs/test-results.json]

Each test maps to acceptance criteria (AC-xx) in the report's traceability table.
"""
import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
I18N = json.loads((ROOT / "content/i18n.json").read_text(encoding="utf-8"))
LANGS = ("kk", "ru", "en")
AXE = ROOT / "tests/vendor/axe.min.js"
CHROME = "/usr/bin/google-chrome"

results = []


def record(tid, name, acs, ok, detail):
    status = "PASS" if ok is True else ("FAIL" if ok is False else ok)
    results.append({"id": tid, "name": name, "ac": acs, "result": status, "detail": detail})
    print(f"[{status}] {tid} {name} — {detail}")


async def new_page(browser, base, w=1440, h=900, lang="kk", **ctx):
    context = await browser.new_context(viewport={"width": w, "height": h}, **ctx)
    page = await context.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    await page.goto(f"{base}/?lang={lang}")
    await page.wait_for_load_state("networkidle")
    return context, page, errors


async def wait_scroll_settled(page, timeout=4000):
    """Smooth scrolling on a long page can take >1 s; wait until scrollY stops changing."""
    last, still, waited = None, 0, 0
    while waited < timeout:
        y = await page.evaluate("window.scrollY")
        still = still + 1 if y == last else 0
        if still >= 3:
            return
        last = y
        await page.wait_for_timeout(100)
        waited += 100


async def t01_load(browser, base):
    out = []
    ok = True
    for lang in LANGS:
        ctx, page, errors = await new_page(browser, base, lang=lang)
        title = await page.title()
        good = title == I18N[lang]["meta.title"] and not errors
        ok &= good
        out.append(f"{lang}: '{title}', console errors={len(errors)}")
        await ctx.close()
    record("T01", "Page loads in every language with correct <title>, no console/CSP errors", ["AC-01"], ok, "; ".join(out))


async def t02_nav(browser, base):
    ctx, page, _ = await new_page(browser, base)
    hrefs = await page.eval_on_selector_all(".main-nav a", "els => els.map(e => e.getAttribute('href'))")
    bad = []
    for h in hrefs:
        await page.click(f".main-nav a[href='{h}']")
        await page.wait_for_timeout(150)
        state = await page.evaluate("""id => ({visible: [...document.querySelectorAll('main > section')].filter(s => !s.hidden).map(s => s.id),
            current: document.querySelector('.main-nav a[aria-current=page]')?.getAttribute('href'), y: scrollY})""", h[1:])
        if state["visible"] != [h[1:]] or state["current"] != h or state["y"] > 2:
            bad.append(f"{h}:{state}")
    ok = not bad and len(hrefs) == 7
    record("T02", "Section tabs: 7 header buttons each show exactly one section, mark it aria-current, start at the top", ["AC-02"], ok,
           f"tabs={hrefs}; problems={bad or 'none'}")
    await ctx.close()


async def t03_switch(browser, base):
    ctx, page, _ = await new_page(browser, base, lang="kk")
    seq, ok = [], True
    for lang in ("ru", "en", "kk"):
        await page.click(f".lang-switch button[data-lang='{lang}']")
        html_lang = await page.get_attribute("html", "lang")
        title = await page.title()
        h2 = await page.text_content("#about-title")
        desc = await page.get_attribute("meta[name=description]", "content")
        pressed = await page.get_attribute(f".lang-switch button[data-lang='{lang}']", "aria-pressed")
        good = (html_lang == lang and title == I18N[lang]["meta.title"] and h2 == I18N[lang]["about.title"]
                and desc == I18N[lang]["meta.description"] and pressed == "true")
        ok &= good
        seq.append(f"{lang}:{'ok' if good else 'BAD'}")
    record("T03", "Language switch KK→RU→EN→KK updates text, <html lang>, title, meta description, aria-pressed", ["AC-05"], ok, ", ".join(seq))
    await ctx.close()


async def t04_persist(browser, base):
    context = await browser.new_context(viewport={"width": 1280, "height": 800})
    page = await context.new_page()
    await page.goto(base + "/")
    await page.click(".lang-switch button[data-lang='en']")
    await page.goto(base + "/")
    lang1 = await page.get_attribute("html", "lang")
    await page.click(".lang-switch button[data-lang='ru']")
    await page.reload()
    lang2 = await page.get_attribute("html", "lang")
    record("T04", "Chosen language persists after reload (localStorage)", ["AC-06"], lang1 == "en" and lang2 == "ru",
           f"after EN+reload='{lang1}', after RU+reload='{lang2}'")
    await context.close()


async def t05_complete(browser, base):
    problems = []
    for lang in LANGS:
        ctx, page, _ = await new_page(browser, base, lang=lang)
        pairs = await page.eval_on_selector_all("[data-i18n]", "els => els.map(e => [e.dataset.i18n, e.textContent])")
        for key, text in pairs:
            if text != I18N[lang].get(key):
                problems.append(f"{lang}:{key}")
        if lang != "kk":
            body = await page.evaluate("document.querySelector('main').textContent")
            leftover = re.findall(r"[ӘәҒғҚқҢңӨөҰұҮүҺһІі]", body.replace("Ақыл, қайрат, жүректі бірдей ұста,", "").replace("Сонда толық адам боласың елден бөлек.", "").replace("Алтын белгі", ""))
            if leftover:
                problems.append(f"{lang}: {len(leftover)} Kazakh-only letters outside the quote")
        await ctx.close()
    total = sum(len(I18N[l]) for l in LANGS)
    record("T05", "Translation completeness: every tagged element shows its own language; no untranslated Kazakh left", ["AC-05", "AC-07"],
           not problems, f"{total} strings checked; problems={problems[:6] or 'none'}")


async def t06_glyphs(browser, base):
    ctx, page, _ = await new_page(browser, base, lang="kk")
    await page.evaluate("document.fonts.ready")
    res = await page.evaluate("""() => ({
        charset: document.characterSet,
        manrope: document.fonts.check('16px Manrope', 'ӘәҒғҚқҢңӨөҰұҮүҺһІі'),
        serif: document.fonts.check('40px "Cormorant Garamond"', 'ӘәҒғҚқҢңӨөҰұҮүҺһІі')
    })""")
    ok = res["charset"] == "UTF-8" and res["manrope"] and res["serif"]
    record("T06", "UTF-8 + Kazakh letters (ә ғ қ ң ө ұ ү һ і) render with the self-hosted fonts", ["AC-07"], ok, json.dumps(res))
    await ctx.close()


async def t07_overflow(browser, base):
    out, ok = [], True
    for w in (320, 360, 390, 768, 1024, 1280, 1440, 1920):
        for lang in ("kk", "ru"):
            ctx, page, _ = await new_page(browser, base, w=w, h=800, lang=lang)
            sw = 0
            for sec in ("home", "about", "interests", "journey", "experience", "process", "contact"):
                await page.evaluate(f"location.hash = '{sec}'")
                await page.wait_for_timeout(60)
                sw = max(sw, await page.evaluate("document.documentElement.scrollWidth"))
            good = sw <= w
            ok &= good
            if lang == "kk":
                out.append(f"{w}:{'ok' if good else sw}")
            elif not good:
                out.append(f"{w}/ru:{sw}")
            await ctx.close()
    record("T07", "No horizontal overflow on all 7 sections at 8 widths (320–1920 px), KK and RU", ["AC-03"], ok, ", ".join(out))


async def t08_menu(browser, base):
    ctx, page, _ = await new_page(browser, base, w=390, h=844)
    steps = []
    visible_desktop_nav = await page.is_visible(".main-nav a[href='#about']")
    await page.click(".menu-toggle")
    await page.wait_for_timeout(350)
    steps.append(("open", await page.get_attribute(".menu-toggle", "aria-expanded") == "true" and await page.is_visible(".main-nav a[href='#journey']")))
    label_open = await page.get_attribute(".menu-toggle", "aria-label")
    steps.append(("label", label_open == I18N["kk"]["nav.close"]))
    await page.click(".main-nav a[href='#journey']")
    await page.wait_for_timeout(200)
    shown = await page.evaluate("[...document.querySelectorAll('main > section')].filter(s => !s.hidden).map(s => s.id)")
    steps.append(("link closes+shows section", await page.get_attribute(".menu-toggle", "aria-expanded") == "false" and shown == ["journey"]))
    await page.mouse.wheel(0, 1200); await page.wait_for_timeout(200)
    header_top = await page.eval_on_selector(".site-header", "e => e.getBoundingClientRect().top")
    steps.append(("header stays fixed", header_top == 0))
    await page.click(".menu-toggle")
    await page.keyboard.press("Escape")
    focused = await page.evaluate("document.activeElement.className")
    steps.append(("escape closes, focus back", await page.get_attribute(".menu-toggle", "aria-expanded") == "false" and "menu-toggle" in focused))
    ok = all(s[1] for s in steps) and not visible_desktop_nav
    record("T08", "Mobile menu (390 px): open, localized label, link closes & shows section, sticky header, Escape", ["AC-02", "AC-03"], ok,
           "; ".join(f"{n}={'ok' if v else 'BAD'}" for n, v in steps))
    await ctx.close()


async def t09_links(browser, base):
    ctx, page, _ = await new_page(browser, base)
    links = await page.eval_on_selector_all("a[href^='http']", "els => els.map(e => [e.href, e.target, e.rel])")
    bad = [l for l in links if not l[0].startswith("https://") or l[1] != "_blank" or "noopener" not in l[2] or "noreferrer" not in l[2]]
    mail = await page.get_attribute("#email-link", "href")
    record("T09", "External links: HTTPS, new tab, rel=\"noopener noreferrer\"; mailto present", ["AC-09"], not bad and len(links) >= 2 and mail.startswith("mailto:"),
           f"{len(links)} external links, bad={bad}; mailto={mail}")
    await ctx.close()


async def t10_copy(browser, base):
    out, ok = [], True
    for lang in ("kk", "en"):
        ctx, page, _ = await new_page(browser, base, lang=lang, permissions=["clipboard-read", "clipboard-write"])
        await page.evaluate("location.hash = 'contact'")
        await page.click("#copy-email")
        await page.wait_for_timeout(200)
        status = await page.text_content("#copy-status")
        clip = await page.evaluate("navigator.clipboard.readText()")
        expected = await page.get_attribute("#copy-email", "data-copy")
        good = status == I18N[lang]["ct.copied"] and clip == expected
        ok &= good
        out.append(f"{lang}: status='{status}', clipboard={'match' if clip == expected else clip}")
        await ctx.close()
    record("T10", "Copy-email button copies the address and shows a localized confirmation (aria-live)", ["AC-08"], ok, "; ".join(out))


async def t11_axe(browser, base):
    axe_src = AXE.read_text(encoding="utf-8")
    out, ok = [], True
    for lang in LANGS:
        for w in (1440, 390):
            ctx, page, _ = await new_page(browser, base, w=w, lang=lang, reduced_motion="reduce", bypass_csp=True)
            await page.add_script_tag(content=axe_src)
            res = []
            for sec in ("home", "about", "interests", "journey", "experience", "process", "contact"):
                await page.evaluate(f"location.hash = '{sec}'")
                await page.wait_for_timeout(120)
                res += await page.evaluate("""async () => {
                    const r = await axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']}});
                    return r.violations.map(v => ({id: v.id, impact: v.impact, n: v.nodes.length}));
                }""")
            serious = [v for v in res if v["impact"] in ("serious", "critical")]
            ok &= not serious
            out.append(f"{lang}@{w}: {len(res)} violations ({', '.join(v['id'] for v in res) or 'none'})")
            await ctx.close()
    record("T11", "axe-core WCAG 2.1 A/AA + best-practice scan of all 7 sections, 3 languages × desktop/mobile (42 scans)", ["AC-10"], ok, "; ".join(out))


async def t12_keyboard(browser, base):
    ctx, page, _ = await new_page(browser, base)
    await page.keyboard.press("Tab")
    first = await page.evaluate("document.activeElement.className")
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(300)
    on_main = await page.evaluate("document.activeElement.id")
    outline = await page.evaluate("""() => { const b = document.querySelector('.lang-switch button'); b.focus();
        return getComputedStyle(b).outlineStyle; }""")
    await page.evaluate("location.hash = 'process'")
    await page.wait_for_timeout(150)
    det = page.locator("#process details").nth(1)
    await det.locator("summary").focus()
    await page.keyboard.press("Enter")
    opened = await det.evaluate("d => d.open")
    await page.keyboard.press("Enter")
    closed = not await det.evaluate("d => d.open")
    ok = "skip-link" in first and on_main == "main" and outline != "none" and opened and closed
    record("T12", "Keyboard: skip link is first & moves focus to <main>, visible focus ring, <details> opens/closes with Enter",
           ["AC-10"], ok, f"first={first}, focus after skip={on_main}, outline={outline}, details open={opened} close={closed}")
    await ctx.close()


async def t13_assets(browser, base):
    context = await browser.new_context(viewport={"width": 1440, "height": 900})
    page = await context.new_page()
    reqs = []
    page.on("response", lambda r: reqs.append((r.url, r.status)))
    t0 = time.time()
    await page.goto(base + "/?lang=ru")
    await page.wait_for_load_state("networkidle")
    elapsed = time.time() - t0
    external = [u for u, _ in reqs if not u.startswith(base)]
    failed = [(u, s) for u, s in reqs if s >= 400]
    sizes = await page.evaluate("performance.getEntriesByType('resource').reduce((a, r) => a + (r.encodedBodySize || 0), 0) + performance.getEntriesByType('navigation')[0].encodedBodySize")
    ok = not external and not failed and sizes < 600_000
    record("T13", "All assets load (no 4xx/5xx), zero third-party requests, page weight < 600 KB", ["AC-11", "AC-12"], ok,
           f"{len(reqs)} requests, failed={failed}, external={external}, weight={sizes/1024:.0f} KB, load={elapsed*1000:.0f} ms (local)")
    await context.close()


async def t14_404(browser, base):
    ctx, page, errors = await new_page(browser, base)
    await page.goto(base + "/404.html?lang=en")
    h1 = await page.text_content("h1")
    await page.click(".lang-switch button[data-lang='ru']")
    h1_ru = await page.text_content("h1")
    href = await page.get_attribute(".nf a", "href")
    ok = h1 == I18N["en"]["nf.title"] and h1_ru == I18N["ru"]["nf.title"] and href == "/" and not errors
    record("T14", "Custom 404 page: localized, has language switch and a link home (ErrorDocument in .htaccess)", ["AC-12"], ok,
           f"en='{h1}', ru='{h1_ru}', home link='{href}', errors={len(errors)}")
    await ctx.close()


async def t15_nojs(browser, base):
    context = await browser.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 800})
    page = await context.new_page()
    await page.goto(base + "/")
    text = await page.inner_text("main")
    op = await page.eval_on_selector(".reveal", "e => getComputedStyle(e).opacity")
    ok = "Арай Далишова" in text and "Мен туралы" in await page.inner_text("nav") and op == "1"
    record("T15", "Graceful degradation: with JavaScript disabled the full Kazakh content is visible", ["AC-12"], ok,
           f"chars of text={len(text)}, reveal opacity={op}")
    await context.close()


async def t16_motion_photo(browser, base):
    ctx, page, _ = await new_page(browser, base, reduced_motion="reduce")
    anim = await page.eval_on_selector(".t-mind", "e => getComputedStyle(e).animationName")
    op = await page.eval_on_selector("#contact .reveal", "e => getComputedStyle(e).opacity")
    await ctx.close()
    context = await browser.new_context(viewport={"width": 1280, "height": 800})
    page = await context.new_page()
    await page.route("**/assets/img/**", lambda r: r.abort())
    await page.goto(base + "/")
    await page.wait_for_timeout(300)
    ph_visible = await page.is_visible(".portrait-placeholder")
    await context.close()
    ok = anim == "none" and op == "1" and ph_visible
    record("T16", "prefers-reduced-motion disables animation; portrait falls back to monogram if the photo fails", ["AC-10", "AC-12"], ok,
           f"animation={anim}, reveal opacity={op}, placeholder visible={ph_visible}")


def t17_static_security():
    raw = (ROOT / "js/main.js").read_text(encoding="utf-8")
    js = re.sub(r"/\*.*?\*/|(?<!:)//[^\n]*", "", raw, flags=re.S)  # scan code, not comments
    html_ = (ROOT / "index.html").read_text(encoding="utf-8")
    sinks = [s for s in ("innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "document.write", "new Function") if s in js]
    inline_script = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", html_)
    inline_handlers = re.findall(r"\son[a-z]+=", html_)
    inline_style = re.findall(r'\sstyle="', html_)
    csp = "Content-Security-Policy" in html_
    secrets = re.findall(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]", js + html_)
    http_refs = [u for u in re.findall(r'(?:href|src)="(http://[^"]+)"', html_)]
    ok = not (sinks or inline_script or inline_handlers or inline_style or secrets or http_refs) and csp
    record("T17", "Static security: CSP present, no inline script/style/handlers, no HTML sinks, no secrets, no http:// URLs", ["AC-11"], ok,
           f"sinks={sinks}, inline scripts={len(inline_script)}, handlers={len(inline_handlers)}, inline styles={len(inline_style)}, CSP={csp}, secrets={secrets}, http={http_refs}")


async def t18_xss(browser, base):
    ctx, page, _ = await new_page(browser, base)
    fired = []
    page.on("dialog", lambda d: (fired.append(d.message), asyncio.ensure_future(d.dismiss())))
    await page.goto(base + "/?lang=<img src=x onerror=alert(1)>#<script>alert(2)</script>")
    await page.wait_for_timeout(400)
    lang = await page.get_attribute("html", "lang")
    record("T18", "URL injection probe (?lang=<img onerror>, #<script>) is ignored, falls back to a supported language", ["AC-11"],
           not fired and lang in LANGS, f"dialogs={fired}, html lang='{lang}'")
    await ctx.close()


async def t19_meta(browser, base):
    ctx, page, _ = await new_page(browser, base)
    res = await page.evaluate("""() => ({
        h1: document.querySelectorAll('h1').length,
        h2: document.querySelectorAll('h2').length,
        landmarks: ['header','nav','main','footer'].every(t => document.querySelector(t)),
        sections: [...document.querySelectorAll('main > section')].map(s => s.id),
        langBtns: [...document.querySelectorAll('.lang-switch button')].map(b => b.lang),
        viewport: !!document.querySelector('meta[name=viewport]'),
        imgsNoAlt: [...document.querySelectorAll('img')].filter(i => !i.hasAttribute('alt')).length
    })""")
    expected = ["home", "about", "interests", "journey", "experience", "process", "contact"]
    ok = res["h1"] == 1 and res["landmarks"] and res["sections"] == expected and res["langBtns"] == list(LANGS) and res["viewport"] and res["imgsNoAlt"] == 0
    record("T19", "Structure: one <h1>, landmarks, 7 required sections in order, lang buttons labelled with lang, viewport meta", ["AC-01", "AC-04"], ok, json.dumps(res, ensure_ascii=False))
    await ctx.close()


async def t20_topics(browser, base):
    ctx, page, _ = await new_page(browser, base, lang="en")
    steps = []
    chips = await page.eval_on_selector_all(".topics a", "els => els.map(e => e.getAttribute('href'))")
    missing = [c for c in chips if await page.locator(c).count() != 1]
    steps.append((f"{len(chips)} topic chips, all targets exist", len(chips) == 14 and not missing))
    wrong = []
    for c in chips:
        await page.click(f".topics a[href='{c}']")
        await page.wait_for_timeout(120)
        await wait_scroll_settled(page)
        info = await page.evaluate("""sel => { const el = document.querySelector(sel), sec = el.closest('main > section');
            const top = el.getBoundingClientRect().top, vis = [...document.querySelectorAll('main > section')].filter(s => !s.hidden).map(s => s.id);
            const maxScroll = document.documentElement.scrollHeight - innerHeight;
            return {sec: sec.id, vis, top, atBottom: scrollY >= maxScroll - 2,
                    cur: document.querySelector('.topics a[aria-current]')?.getAttribute('href')}; }""", c)
        if info["vis"] != [info["sec"]] or info["cur"] != c or not (info["top"] < 200 or info["atBottom"]) or info["top"] < 0:
            wrong.append(f"{c}:{info}")
    steps.append(("each chip opens its section and scrolls to the info", not wrong))
    await page.goto(base + "/?lang=en#t-books"); await page.wait_for_timeout(300)
    vis = await page.evaluate("[...document.querySelectorAll('main > section')].filter(s => !s.hidden).map(s => s.id)")
    steps.append(("deep link #t-books", vis == ["interests"]))
    await page.click(".main-nav a[href='#journey']"); await page.wait_for_timeout(200)
    steps.append(("focus moves to heading", await page.evaluate("document.activeElement.tagName") == "H2"))
    await page.go_back(); await page.wait_for_timeout(300)
    vis = await page.evaluate("[...document.querySelectorAll('main > section')].filter(s => !s.hidden).map(s => s.id)")
    steps.append(("browser back", vis == ["interests"]))
    await page.click(".lang-switch button[data-lang='kk']")
    steps.append(("chips follow language", await page.text_content(".topics a[href='#t-books']") == I18N["kk"]["topics.books"]))
    ok = all(v for _, v in steps)
    record("T20", "Quick-topic chips jump straight to the information; deep links (#t-books), browser Back, focus, translated chips", ["AC-02", "AC-04"], ok,
           "; ".join(f"{n}={'ok' if v else 'BAD'}" for n, v in steps) + (f" | {wrong[:2]}" if wrong else ""))
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8765")
    ap.add_argument("--out", default=str(ROOT / "docs/test-results.json"))
    args = ap.parse_args()
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME)
        version = browser.version
        for fn in (t01_load, t02_nav, t03_switch, t04_persist, t05_complete, t06_glyphs, t07_overflow, t08_menu, t09_links,
                   t10_copy, t11_axe, t12_keyboard, t13_assets, t14_404, t15_nojs, t16_motion_photo):
            try:
                await fn(browser, args.base)
            except Exception as e:  # a crashing test is a failing test
                record(fn.__name__[:3].upper(), fn.__name__, [], False, f"exception: {e}")
        t17_static_security()
        await t18_xss(browser, args.base)
        await t19_meta(browser, args.base)
        await t20_topics(browser, args.base)
        await browser.close()
    results.sort(key=lambda r: r["id"])
    passed = sum(r["result"] == "PASS" for r in results)
    summary = {"browser": f"Google Chrome {version} (headless, Playwright)", "date": time.strftime("%Y-%m-%d %H:%M"),
               "passed": passed, "total": len(results), "tests": results}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{passed}/{len(results)} passed — {summary['browser']}")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    asyncio.run(main())

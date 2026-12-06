# AGENTS.md — instructions for AI coding assistants

## Scope
Static personal website of Arai Dalishova (KBTU, Information Systems) for Software Engineering TSIS #1.
Seven sections in this order: home, about, interests, journey, experience, process, contact. No backend, no database, no login, no contact form.

## Hard rules
- All visible text lives in `content/i18n.json`. Every key must exist in `kk`, `ru` and `en`. Never hard-code text in HTML or JS.
- `index.html`, `404.html` and `js/i18n.js` are generated — edit `src/*.template.html` / `content/*.json`, then run `python3 tools/build.py`.
- Never use `innerHTML`, `insertAdjacentHTML`, `eval`, `document.write`, inline `<script>`, inline `style=""` or `on*=` handlers — the CSP forbids them.
- No third-party requests (CDNs, Google Fonts, analytics). Fonts are self-hosted.
- External links: `https://`, `target="_blank"`, `rel="noopener noreferrer"`, plus a visually hidden "(opens in a new tab)" label.
- Do not invent facts about the author. Do not publish phone, address, ID, grades, documents, or photos of other people.
- Keep WCAG 2.1 AA: text contrast ≥ 4.5:1, visible focus, one `<h1>`, alt text, keyboard support, `prefers-reduced-motion`.

## Commands
```bash
python3 tools/build.py
python3 -m http.server 8765
python3 tests/run_tests.py      # must end with "20/20 passed"
```

## Conventions
- CSS: design tokens in `:root`; mobile breakpoints 1100 / 960 / 640 px; `minmax(0, 1fr)` for grid columns.
- JS: one IIFE in `js/main.js`, `"use strict"`, `textContent`/`setAttribute` only, `localStorage` wrapped in try/catch.
- Commits: `type: short description` (feat, fix, style, docs, test, chore).

## Acceptance criteria (summary)
AC-01 … AC-12 are listed in `docs/01_Report.pdf` (traceability table). A change is done when the build passes the parity check and all tests pass.

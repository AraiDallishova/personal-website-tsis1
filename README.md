# Arai Dalishova — personal website

Personal website built for **Software Engineering — TSIS #1** (KBTU, SITE, 2026) with a documented vibe-coding workflow.
Three languages: **Kazakh (default), Russian, English**. Static site — HTML, CSS, vanilla JavaScript — hosted on InfinityFree over HTTPS.

- Live site: https://araidalishova.free.nf
- Author: Arai Dalishova, Information Systems, 2024–2028
- AI assistant: Claude (Anthropic), model Claude Opus 5.5

## Sections

| # | Section | Anchor |
|---|---------|--------|
| 1 | Home — name, photo, greeting, Abai quote | `#home` |
| 2 | About me — character, values, inspiration | `#about` |
| 3 | Interests — six hobbies + bookshelf (Agatha Christie, John Green, Jack London, Benjamin Franklin) | `#interests` |
| 4 | My path — school, UNT, KBTU, now, AI plans + achievements | `#journey` |
| 5 | Experience — curator at ARYSTAN OFFLINE ACADEMY | `#experience` |
| 6 | How I built this site — stages, first prompt, tools, verification | `#process` |
| 7 | Contact — e-mail (copy), Instagram, GitHub, privacy statement | `#contact` |

Section buttons in the header open one section at a time; a second row of 13 quick-topic buttons (Abai’s words, character, books, achievements, curator, e-mail …) jumps straight to that information. Deep links like `#interests` or `#t-books` and the browser Back button work. Without JavaScript all sections are shown on one long page.

## Project structure

```
index.html, 404.html     GENERATED pages (Kazakh baked in, readable without JS)
.htaccess                HTTPS redirect, security headers, custom 404 (Apache / InfinityFree)
css/fonts.css            self-hosted @font-face rules (Kazakh letters are in cyrillic-ext)
css/style.css            all styles, design tokens at the top
js/i18n.js               GENERATED dictionary (do not edit by hand)
js/main.js               language switch, mobile menu, scroll-spy, reveal, copy e-mail
assets/fonts/            Cormorant Garamond + Manrope woff2 (SIL OFL 1.1) + licences
assets/img/photo.jpg     portrait (optional — monogram is shown if missing)
assets/favicon.svg
content/i18n.json        ALL texts in KK / RU / EN — single source of truth
content/profile.json     e-mail, Instagram, GitHub, photo path
src/*.template.html      page templates with {{key}} placeholders
tools/build.py           builds index.html, 404.html, js/i18n.js; fails if a key is missing in any language
tests/run_tests.py       20 automated tests (Playwright + axe-core)
docs/                    diagrams (Mermaid / PlantUML), test results, screenshots, user-testing sheet
```

## Commands

```bash
python3 tools/build.py                 # rebuild after editing content/*.json or src/*
python3 -m http.server 8765            # preview at http://localhost:8765
pip install playwright                 # once
python3 tests/run_tests.py             # run all tests (server must be running)
```

## Editing content

1. Change text in `content/i18n.json` — the same key in **all three** languages.
2. Change contacts or photo in `content/profile.json` (put the photo at `assets/img/photo.jpg`, portrait ~4:5, < 200 KB).
3. Run `python3 tools/build.py`, then the tests.

## Deployment (InfinityFree)

Upload to `/htdocs` via File Manager or FTP: `index.html`, `404.html`, `.htaccess`, `css/`, `js/`, `assets/`.
Do **not** upload `content/`, `src/`, `tools/`, `tests/`, `docs/`. Free InfinityFree subdomains are protected automatically by a system-wide SSL certificate; open the `https://` address.

## Privacy

No cookies, analytics, trackers or third-party requests (fonts are self-hosted). Only the chosen language is stored in `localStorage`.
Phone number, address, ID numbers, grades and documents are intentionally not published.

## Licences

- Code and texts: © 2026 Arai Dalishova — see `LICENSE`.
- Fonts: Cormorant Garamond and Manrope, SIL Open Font License 1.1 (`assets/fonts/OFL-*.txt`), packaged by Fontsource.
- axe-core (tests only): Mozilla Public License 2.0 (`tests/vendor/axe-LICENSE.txt`).
- Illustrations and favicon: original SVG made for this site.
- Quote: Abai Kunanbayuly (1845–1904), public domain; translations by the author.

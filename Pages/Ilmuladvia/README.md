# Ilmul Advia readers

Each lesson HTML includes its styles and the full variable Noto Nastaliq Urdu font (400–700). Open or upload a single HTML file to read it; no installed Urdu font, font service or sibling `assets/` directory is needed. The three tabbed lessons also include their tab controls. Links to other lessons and the local syllabus PDF still need their original destinations.

The font is the repository’s `Pages/Mahiyatulamraaz/fonts/nastaliq-urdu.woff2`; its copyright notice and SIL Open Font License travel inside each HTML file. On a host with a Content Security Policy, allow inline reader styles and `data:` in `font-src` for single-file use. When the full site is served with only same-origin fonts allowed, the original local TTF is a fallback.

## Editing

Edit lesson content and page-specific styles in the HTML. For shared changes, edit `assets/ilmuladvia.css` or `assets/ilmuladvia-tabs.js`, then run `python3 scripts/ilmuladvia/prepare_ilmuladvia.py`. Use `--check` to detect stale copies without writing. No build step is required to serve the checked-in HTML.

For a new lesson, put `<style id="ia-style"></style>` after the page-specific styles in the head. For a lesson using the shared tabs, also put `<script id="ia-tabs"></script>` at the end of the body. Run the same command to fill these blocks.

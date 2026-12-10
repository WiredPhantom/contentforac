# Urdu bedside notes: one HTML file per lesson

To share a lesson, upload **only its `.html` file**. The 27 diagnosis/practical lessons are in `sareeriyat/`; the 15 management lessons are in `usool-e-ilaj/`. Each file includes its CSS, licensed Nastaliq font, diagrams (where present), questions, answers and source notes. It can be renamed or moved and opened offline without JavaScript. Links inside a lesson jump only within that same file.

The three files named `index.html` are optional **website catalogues**, not lessons to upload. Open either part's catalogue and select **فائل محفوظ کریں** beside the lesson you want to download.

## Maintaining the files

Edit the text in the lesson HTML directly. For a layout change, edit `scripts/unani_bedside/unani_bedside.css` and run `python3 scripts/unani_bedside/prepare_unani_bedside.py` from the repo root. This synchronizes the inline `<style id="daftar-style">` blocks, including the unmodified WOFF2 and its SIL Open Font License. None of those source files need to accompany an upload.

`python3 scripts/unani_bedside/prepare_unani_bedside.py --check` checks for stale styles. To collect just the uploadable lessons in a ZIP, use `python3 scripts/unani_bedside/prepare_unani_bedside.py --check --zip /tmp/unani-bedside-lessons.zip`. Extract it and upload whichever individual HTML files you need.

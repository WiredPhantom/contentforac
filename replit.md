# یونانی طب — مطالعہ کا مجموعہ

A static collection of Urdu-language Unani medicine (طب یونانی) educational pages.

## Project Structure

Everything is grouped **by type**, and inside each type **by subject**.

- **`index.html`** — Landing page with links to all sections
- **`Pages/`** — the finished study pages (open in a browser)
  - `Ilmuladvia/` — علم الادویہ reader pages (mizaj, tarkeeb, masalik, ashkal, …)
  - `Mufradaat/` — مفردات notes by group: `Initial/`, `First/`–`Fourth/` (botanical), `Animals/`, `Minerals/`
    - `mufradat-scientific-names.html` — all 178 advia with Urdu + scientific names, searchable
    - `revision/` — the امتحانی مختصر نوٹس revision page (`mufradat-revision.html`) and its two alternate editions (`n.html`, `n2.html`)
  - `Murakkabat/` — مرکبات pages by syllabus term (`1-First-Term/`, `2-Second-Term/`, `3-Third-Term/`), topics numbered `01`–`34` in NCISM II BUMS order
  - `Mahiyatulamraaz/` — ماہیت الامراض (corrected edition: theory, practical, corrected chapters, fonts)
  - `unani-bedside/` — Unani bedside (sareeriyat, usool-e-ilaj)
  - `modern-pharmacology/`, `modern-pathology/`, `modern-bedside/` (each by `term-N/`), `microbiology/`
  - `modern-visual-credits.html` — image credits for the modern pages
- **`Notes/`** — raw text notes
  - `Murakkabat/` — مرکبات notes, same names as `Pages/Murakkabat/`
  - `Murakkabat remaining/` — the remaining مرکبات by syllabus topic (`T27-…`, `T50-…`)
- **`Jsons/`** — flashcards (`question` / `answer`): `Mufradaat/`, `Murakkabat/` (same names as the pages)
- **`images/mufradat/`** — the مفردات medicine images (pages load them as `/images/mufradat/NNN.jpg`)
- **`assets/`** — shared fonts, CSS and JS
- **`Reports/`** — audits, coverage and review reports: `Ilmuladvia/`, `Mufradaat/` (incl. data JSON used by the scripts), `Mahiyatulamraaz/`, `Murakkabat/`
- **`Syllabus/`** — the syllabus PDF the Ilmul Advia pages link to
- **`scripts/`** — generators and tests, one folder per subject: `ilmuladvia/`, `mufradat/`, `murakkabat_html/`, `unani_bedside/`, `modern/`; plus `check_links.py`
- **`Archive/`** — kept but not in use: the old uncorrected `Mahiyatulamraaz-old/` and old uploads (`uploads/`)

### Checks

```
python3 scripts/check_links.py          # every local link / image in the pages must exist
python3 scripts/<subject>/test_*.py     # per-subject tests (need beautifulsoup4)
```

## How to Run

This is a pure static site (HTML/CSS). It is served with Python's built-in HTTP server:

```
python3 -m http.server 5000
```

The workflow "Start application" handles this automatically on Replit.

## User Preferences

- Content is in Urdu (RTL, Noto Nastaliq Urdu font)
- Keep the by-type folder structure above (Pages / Notes / Jsons / Reports / …); new material goes into the matching type and subject folder

# یونانی طب — مطالعہ کا مجموعہ

A static collection of Urdu-language Unani medicine (طب یونانی) educational pages.

## Project Structure

- **`index.html`** — Landing page with links to all sections
- **`Ilmuladvia/`** — 21 HTML pages covering علم الادویہ (pharmacology) topics: mizaj, tarkeeb, masalik, ashkal, etc.
- **`Notes/Mufradaat/`** — Individual herb/medicine notes organized by group:
  - `First/`, `Second/`, `Third/`, `Fourth/` — Botanical medicines
  - `Animals/` — Zoological medicines
  - `Minerals/` — Mineral/geological medicines
- **`Jsons/Mufradaat/`** — JSON data files for medicines, organized by category (First–Sixth, each file has ~3 advia)
- **`mufradat-scientific-names.html`** — Master reference: all 178 advia with Urdu names + scientific names, searchable

## How to Run

This is a pure static site (HTML/CSS). It is served with Python's built-in HTTP server:

```
python3 -m http.server 5000
```

The workflow "Start application" handles this automatically on Replit.

## User Preferences

- Content is in Urdu (RTL, Noto Nastaliq Urdu font)
- Preserve the existing file/folder structure

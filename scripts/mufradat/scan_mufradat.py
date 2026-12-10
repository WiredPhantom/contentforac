#!/usr/bin/env python3
"""Refresh the inventory from every HTML file; preserve reviewed image assignments.
Requires beautifulsoup4. Scientific spellings are preserved, not corrected.
"""
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup
from mufradat_headings import medicine_headings

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Reports/Mufradaat/medicine-inventory.json'
IDENTITY = '.latin-name,.drug-name-bn,.drug-latin,.sci-name,.botanical,.latin,.herb-name-en,.drug-name-en,.en,.herb-latin,.herb-meta,.herb-meta-item'

def main():
    old = json.loads(OUT.read_text())
    previous = {m['id']: m for m in old['medicines']}
    files, medicines = [], []
    base = ROOT / 'Pages/Mufradaat'
    # medicine notes live in the group folders (First/, Second/, ..., Minerals/);
    # the revision editions and the scientific-name list are not notes.
    notes = [p for p in base.rglob('*.html') if p.parent != base and p.relative_to(base).parts[0] != 'revision']
    for p in sorted(notes):
        source = p.read_text()
        soup = BeautifulSoup(source, 'html.parser')
        intro = p.parent.name == 'Initial'
        files.append({
            'file': str(p.relative_to(ROOT)),
            'headings': [{'tag': e.name, 'text': e.get_text(' ', strip=True)} for e in soup.select('h1,h2,h3,h4,h5,h6')],
            'scientific_name_fields': [e.get_text(' ', strip=True) for e in soup.select(IDENTITY)],
            'kind': 'introductory' if intro else 'medicine_notes',
        })
        if intro:
            continue
        heads = medicine_headings(soup, p)
        offsets = [sum(map(len, source.splitlines(keepends=True)[:e.sourceline-1])) + e.sourcepos for e in heads]
        for idx, (head, start) in enumerate(zip(heads, offsets)):
            key = f'{p.relative_to(ROOT / "Pages/Mufradaat")}#{idx+1}'
            record = previous[key]
            assert record['heading'] == head.get_text(' ', strip=True)
            fragment = BeautifulSoup(source[start:offsets[idx+1] if idx+1 < len(offsets) else len(source)], 'html.parser')
            record['identity_fields_as_written'] = list(dict.fromkeys(e.get_text(' ', strip=True) for e in fragment.select(IDENTITY)))
            record['scientific_name_candidates'] = list(dict.fromkeys(re.findall(r'\b[A-Z][a-z]{2,}\s+[A-Za-z][a-z-]{2,}\b', fragment.get_text(' ', strip=True))))
            medicines.append(record)
    assert len(medicines) == len(previous)
    OUT.write_text(json.dumps({'files': files, 'medicines': medicines}, ensure_ascii=False, indent=2) + '\n')
    print(f'Scanned {len(files)} HTML files; {len(medicines)} detailed medicine headings.')

if __name__ == '__main__':
    main()

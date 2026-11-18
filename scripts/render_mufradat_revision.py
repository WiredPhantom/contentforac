#!/usr/bin/env python3
"""Render a standalone offline revision page from source-derived JSON."""
import html
import json
from pathlib import Path
from urllib.parse import quote
from build_mufradat_revision import LABELS, ROOT

def esc(s): return html.escape(str(s), quote=True)

def main():
    data = json.loads((ROOT/'docs/mufradat/revision-data.json').read_text())
    lookup = {m['id']: m for m in data['medicines']}
    nav = ''; content = ''
    for section in data['sections']:
        nav += f'<a href="#{section["id"]}">{esc(section["label"])}</a>'
        content += f'<section class="chapter" id="{section["id"]}"><h2>{esc(section["label"])} <small>{len(section["medicines"]) or ""}</small></h2>'
        for intro in section.get('introductions', []):
            content += f'<p><a href="{esc(quote(intro["source"]))}">{esc(intro["title"])}</a> — نظری تعارف / اصل نوٹ</p>'
        content += '<div class="cards">'
        for mid in section['medicines']:
            m = lookup[mid]; fields = m['fields']
            content += f'<article id="{m["anchor"]}" data-section="{section["id"]}"><header><span class="number">{m["anchor"].split("-")[-1]}</span><h3>{esc(m["name"])}</h3><button class="save" aria-pressed="false" aria-label="محفوظ کریں: {esc(m["name"])}">☆</button></header>'
            content += '<div class="answers"><dl>'
            for key, label in LABELS.items():
                values = fields[key]
                cls = 'core' if key in ['identity','synonyms','mizaj','actions','benefit','harm','dose'] else 'extra'
                value = '؛ '.join(values) if values else 'اس مختصر اخذ میں واضح نہیں — اصل نوٹ دیکھیں'
                if key == 'synonyms' and len(values) < 3:
                    value += ' — تین نام دستیاب نہیں'
                if key == 'compounds' and len(values) < 2:
                    value += ' — دو نام دستیاب نہیں'
                content += f'<div class="field {cls} {key} {"missing" if not values else ""}"><dt>{esc(label)}</dt><dd dir="auto">{esc(value)}</dd></div>'
            content += '</dl></div>'
            content += f'<footer><a href="{esc(quote(m["source"]))}">اصل تفصیلی نوٹ ↗</a><button class="reveal" aria-expanded="true">جواب چھپائیں</button></footer></article>'
        content += '</div></section>'
    template = (ROOT/'scripts/mufradat_revision_template.html').read_text()
    (ROOT/'mufradat-revision.html').write_text(template.replace('%%NAV%%', nav).replace('%%CONTENT%%', content))
    print('Rendered 234 cards to mufradat-revision.html')

if __name__ == '__main__': main()

#!/usr/bin/env python3
"""Render a standalone offline revision page from source-derived JSON."""
import html
import json
import re
import posixpath
from urllib.parse import quote
from build_mufradat_revision import LABELS, ROOT

# The three revision editions live together in one folder; their links are relative to it.
OUT_DIR = 'Pages/Mufradaat/revision'
REL_ROOT = posixpath.relpath('.', OUT_DIR) + '/'   # '../../../'


def rel(path):
    """Repo-relative path -> link relative to the revision folder."""
    return posixpath.relpath(path, OUT_DIR)

def esc(s): return html.escape(str(s), quote=True)

def join_values(values):
    """A sentence with its own punctuation doesn't need a second delimiter."""
    text = ''
    for value in values:
        if not text or value.startswith(('۔', '،', '؛', '؟', '.', ',', '!')):
            sep = ''
        elif text.endswith(('۔', '،', '؛', '؟', '.', ',', '!', '?', ':')):
            sep = ' '
        else:
            sep = '؛ '
        text += sep + value
    return re.sub(r'۔\s*؛|؛\s*۔', '۔', text)


def range_html(text):
    # Without bidi isolation an RTL line can visually reverse 5–7 to 7–5.
    return re.sub(r'\d+(?:[.٫]\d+)?\s*[–−-]\s*\d+(?:[.٫]\d+)?',
                  r'<bdi class="numeric-range" dir="ltr">\g<0></bdi>', esc(text))


def render_chapters(data, images, image_size):
    lookup = {m['id']: m for m in data['medicines']}
    width, height = image_size
    content = ''
    for section in data['sections']:
        content += f'<section class="chapter" id="{section["id"]}"><h2>{esc(section["label"])} <small>{len(section["medicines"]) or ""}</small></h2>'
        for intro in section.get('introductions', []):
            content += f'<p><a href="{esc(quote(rel(intro["source"])))}">{esc(intro["title"])}</a> — نظری تعارف / اصل نوٹ</p>'
        content += '<div class="cards">'
        for mid in section['medicines']:
            m = lookup[mid]; fields = m['fields']
            content += f'<article id="{m["anchor"]}" data-section="{section["id"]}"><header><span class="number">{m["anchor"].split("-")[-1]}</span><h3>{esc(m["name"])}</h3><button class="save" aria-pressed="false" aria-label="محفوظ کریں: {esc(m["name"])}">☆</button></header>'
            image = m['image']
            caption = images[image].get('caption', '')
            content += (f'<figure class="medicine-visual"><img src="/images/mufradat/{esc(image)}" '
                        f'data-fallback="{REL_ROOT}images/mufradat/{esc(image)}" '
                        f'alt="{esc(m["name"])}" loading="lazy" decoding="async" width="{width}" height="{height}" '
                        'style="max-width:100%; border-radius:8px;">')
            if caption:
                content += f'<figcaption>{esc(caption)}</figcaption>'
            content += '</figure><div class="notes-body"><dl>'
            for key, label in LABELS.items():
                values = fields[key]
                cls = 'core' if key in ['identity','synonyms','mizaj','actions','benefit','harm','dose'] else 'extra'
                note = m.get('field_notes', {}).get(key)
                value = join_values(values)
                held = note and note['kind'] == 'source-conflict'
                if not value and not held:
                    value = 'اس مختصر مسودے میں معلومات واضح نہیں'
                if key in ('synonyms', 'compounds') and 0 < len(values) < (3 if key == 'synonyms' else 2):
                    value += ' — اس کارڈ میں درج نام: ' + '۰۱۲۳'[len(values)]
                status = 'held' if held else ('missing' if not values else '')
                annotation = f'<strong class="field-note" lang="ur" dir="rtl">{esc(note["text"])}</strong>' if note else ''
                value_html = range_html(value) if key == 'dose' else esc(value)
                displayed = annotation + value_html if held or key == 'dose' else value_html + annotation
                content += (f'<div class="field {cls} {key} {status}"><dt>{esc(label)}</dt>'
                            f'<dd dir="auto">{displayed}</dd></div>')
            content += '</dl></div>'
            content += '</article>'
        content += '</div></section>'
    return content


def main():
    data = json.loads((ROOT/'Reports/Mufradaat/revision-data.json').read_text())
    images = {m['filename']: m for m in json.loads((ROOT/'Reports/Mufradaat/image-mapping.json').read_text())}
    content = render_chapters(data, images, (640, 400))
    nav = ''.join(f'<a href="#{s["id"]}">{esc(s["label"])}</a>' for s in data['sections'])
    template = (ROOT/'scripts/mufradat/mufradat_revision_template.html').read_text()
    (ROOT/OUT_DIR/'mufradat-revision.html').write_text(template.replace('%%NAV%%', nav).replace('%%CONTENT%%', content))
    # These independently styled root editions carry the SAME 234 readings.
    # Keep their embedded fonts, scripts, themes and image geometry in place.
    start = '<!-- BEGIN generated revision chapters -->'
    end = '<!-- END generated revision chapters -->'
    for filename, chapters in [('n.html', content), ('n2.html', render_chapters(data, images, (1024, 1024)))]:
        path = ROOT/OUT_DIR/filename
        shell = path.read_text()
        if shell.count(start) != 1 or shell.count(end) != 1 or shell.index(start) >= shell.index(end):
            raise ValueError(f'Invalid revision chapter markers in {filename}')
        path.write_text(shell.split(start)[0] + start + chapters + end + shell.split(end)[1])
    print(f'Rendered {len(data["medicines"])} cards in the main and both alternate editions.')


if __name__ == '__main__':
    main()

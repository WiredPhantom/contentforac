#!/usr/bin/env python3
"""Build source-linked, extractive Urdu exam notes in the existing folder/file order.

No medical facts, extra synonyms, compounds, unit conversions or doses are invented.
The generated page is a revision aid for these notes, not a clinical reference.
"""
import html
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from bs4 import BeautifulSoup
from mufradat_headings import medicine_headings

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/mufradat'
SECTIONS = [('Initial', 'ابتدائی مباحث'), ('First', 'حصہ اول'), ('Second', 'حصہ دوم'),
            ('Third', 'حصہ سوم'), ('Fourth', 'حصہ چہارم'), ('Animals', 'حیوانات'), ('Minerals', 'معدنیات')]
LABELS = {'identity': 'علمی / ماخذی نام', 'synonyms': 'مترادف نام — زیادہ سے زیادہ ۳',
          'mahiyat': 'ماہیت / شناخت', 'mizaj': 'مزاج', 'actions': 'افعال', 'uses': 'استعمال',
          'dose': 'مقدارِ خوراک — ماخذ کے مطابق', 'harm': 'مضر', 'corrective': 'مصلح',
          'substitute': 'بدل', 'compounds': 'مشہور مرکبات — زیادہ سے زیادہ ۲', 'benefit': 'نفع خاص'}
LANG = r'(?:عربی|فارسی|ہندی|سنسکرت|پنجابی|سندھی|گجراتی|بنگالی|مراٹھی|تامل|یونانی)'


def clean(text):
    text = re.sub(r'[^\w\s\u0600-\u06ff.,:;!?()/+°%≈=–—−\-·|×<>]', '', text)
    return re.sub(r'\s+', ' ', text).strip(' ▪:؛|·–—-')


def norm(text):
    return re.sub(r'[\u064b-\u065f\u0670]', '', clean(text))


def natural(path):
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', path.name)]


def classify(text):
    """Return an explicit field heading + any inline content, or a stop marker."""
    t = norm(text)
    if re.search(r'یاد|حفظ|تحقیق|کیمیا|فوری یادداشت', t) and len(t) < 100:
        return ('stop', '')
    if t.startswith('خوراک اور'):
        return ('stop', '')
    if t.startswith('اہم استعمالات'):
        return ('uses', '')
    if t.startswith('افعال') and 'استعمال' in t:
        return ('actions', '')
    if not t or len(t) > 150:
        return None
    # Combined headings are boundaries, not a license to mix their contents.
    if sum(bool(re.search(p, t)) for p in ['مضر', 'مصلح', 'بدل']) > 1:
        return ('stop', '')
    if 'مزاج' in t and 'افعال' in t:
        return ('stop', '')
    patterns = [
        ('mahiyat', r'(?:ماہیت|پہچان|حقیقت)'), ('mizaj', r'مزاج'), ('actions', r'افعال'),
        ('uses', r'(?:استعمال|فوائد)'), ('dose', r'(?:مقدار[ِ ]*خوراک|خوراک|مقدار)'),
        ('harm', r'(?:مضر|مضرت)'), ('corrective', r'مصلح'), ('substitute', r'بدل'),
        ('compounds', r'(?:مشہور[ ]*مرکبات|مرکبات)'), ('benefit', r'نفع[ِ ]*خاص')]
    for key, pattern in patterns:
        match = re.match(r'^(' + pattern + r')(?:\s*[:：]\s*(.*)|\s*$|\s*[—–(\-].*)$', t)
        if match:
            # Preserve original inline wording, including diacritics and units.
            value = clean(text.split(':', 1)[1]) if ':' in text else ''
            return key, value
    if re.search(r'نام|زبان|حفظ|یاد|تحقیق|کیمی|کیمیا|اجزاء|خاندان|اہم نکات|اہم معلومات|ایک نظر|تقابل|اقسام|احتیاط|دوز|موازنہ', t) and len(t) < 80:
        return ('stop', '')
    return None


def unique(values):
    seen = set(); result = []
    for value in values:
        if value and norm(value) not in seen:
            seen.add(norm(value)); result.append(value)
    return result


def first_sentences(values, count=2, budget=270):
    """Extract whole source sentences/lines, never slice a dose or a word."""
    candidates = []
    for value in values:
        candidates.extend(p.strip() for p in re.split(r'(?<=[۔!?])\s+', value) if p.strip())
    selected = []
    for item in unique(candidates):
        if selected and (len(selected) >= count or sum(map(len, selected)) + len(item) > budget):
            break
        selected.append(item)
    return selected


def extract(medicine, fragment):
    for el in fragment.select('script,style,[data-mufradat-image-caption],.mnemonic,.memory-tip,.tip-box,.mnemo,.memory-box,.mnemonic-box'):
        el.decompose()
    lines = [clean(line) for line in fragment.get_text('\n', strip=True).splitlines()]
    lines = [line for line in lines if line and re.search(r'[\u0600-\u06ffA-Za-z0-9]', line)]
    raw = {key: [] for key in LABELS}
    segments = {key: [] for key in LABELS}
    active = None; current = []

    def flush():
        nonlocal current
        if active and current:
            segments[active].append(current)
        current = []

    for line in lines[1:]:
        for label in ['نفع خاص', 'مضر', 'مصلح', 'بدل']:
            if line.startswith(label) and len(line) > len(label) and line[len(label)] not in ' :—–(-':
                line = label + ': ' + line[len(label):]
                break
        event = classify(line)
        if event:
            kind, inline = event
            flush(); active = kind if kind != 'stop' else None
            if active and inline:
                current.append(inline)
        elif active:
            # Never carry layout/navigation fragments into an exam field.
            if re.match(r'^(?:Family|B\.N\.|EN:|Botanical|Scientific)', line, re.I):
                continue
            current.append(line)
    flush()
    # Choose a real content block, not a one-word navigation label. Prefer detailed
    # paragraphs for identity/actions and preserve all unique dosage formulations.
    for key, groups in segments.items():
        groups = [unique(g) for g in groups if g]
        if not groups:
            continue
        if key == 'dose':
            # Use the longest explicit dose block, avoiding duplicate quick summaries.
            raw[key] = max(groups, key=lambda g: len(' '.join(g)))
        else:
            raw[key] = max(groups, key=lambda g: len(' '.join(g)))
    # Identity and names come from explicit header elements / labeled language lines.
    identity = fragment.select_one('.drug-name-bn,.latin-name,.drug-latin,.drug-scientific,.sci-name,.botanical,.latin,.en,.herb-name-en')
    if identity:
        raw['identity'] = [clean(identity.get_text(' ', strip=True))]
    if not raw['identity']:
        raw['identity'] = [line for line in lines[:12] if re.match(r'^(?:B\.N\.:?\s*)?[A-Z][a-z]+\s+[a-z][a-z-]+', line)][:1]
    if not raw['identity']:
        for el in fragment.select('.drug-family,.family-badge,.botanical-name,.drug-botanical'):
            val = clean(el.get_text(' ', strip=True))
            if re.search(r'[A-Z][a-z]+ [a-z]{3,}', val):
                raw['identity'] = [val]; break
    synonyms = []
    for i, line in enumerate(lines):
        match = re.match(r'^(' + LANG + r')\s*[:：]?\s*(.*)$', line)
        if match:
            value = match.group(2).strip()
            if not value and i + 1 < len(lines) and not classify(lines[i+1]):
                value = lines[i+1]
            if value and len(value) < 120 and not re.match(LANG, value):
                first = re.split(r'،| / | /|/ ', value)[0].strip()
                synonyms.append(f'{match.group(1)}: {first}')
    raw['synonyms'] = unique(synonyms)[:3]
    fields = {}
    limits = {'mahiyat': (2, 300), 'mizaj': (2, 190), 'actions': (5, 300), 'uses': (3, 440),
              'harm': (3, 380), 'corrective': (3, 220), 'substitute': (2, 180), 'benefit': (1, 180)}
    for key, values in raw.items():
        values = unique(values)
        if key == 'harm':
            fields[key] = values
        elif key in limits:
            fields[key] = first_sentences(values, *limits[key])
        elif key == 'compounds':
            items = []
            for value in values:
                items.extend(x.strip(' .،') for x in re.split('،|؛', value) if x.strip(' .،'))
            fields[key] = unique(items)[:2]
        else:
            fields[key] = values
    # Dose is deliberately unabridged: numeric ranges, qualifiers, routes and parts
    # remain attached. If the source did not label a dose, do not invent one.
    fields['dose'] = raw['dose']
    return fields, raw


def build_data():
    inventory = json.loads((OUT / 'medicine-inventory.json').read_text())
    by_id = {m['id']: m for m in inventory['medicines']}
    sections = []; records = []
    for folder, label in SECTIONS:
        files = sorted((ROOT / 'Notes/Mufradaat' / folder).glob('*.html'), key=natural)
        if folder == 'Initial':
            sections.append({'id': folder, 'label': label, 'introductions': [
                {'title': BeautifulSoup(p.read_text(), 'html.parser').title.get_text(' ', strip=True),
                 'source': str(p.relative_to(ROOT))} for p in files], 'medicines': []})
            continue
        ids = []
        for p in files:
            source = p.read_text(); soup = BeautifulSoup(source, 'html.parser')
            heads = medicine_headings(soup, p)
            positions = [sum(map(len, source.splitlines(keepends=True)[:h.sourceline-1])) + h.sourcepos for h in heads]
            for index, start in enumerate(positions):
                mid = f'{p.relative_to(ROOT / "Notes/Mufradaat")}#{index+1}'
                m = by_id[mid]
                fragment = BeautifulSoup(source[start:positions[index+1] if index+1 < len(positions) else len(source)], 'html.parser')
                fields, evidence = extract(m, fragment)
                record = {'id': mid, 'anchor': f'medicine-{len(records)+1:03}', 'section': folder,
                          'name': m['alt'], 'source': str(p.relative_to(ROOT)), 'heading_index': index+1,
                          'image': m['image'], 'fields': fields, 'source_blocks': evidence,
                          'missing_fields': [key for key, values in fields.items() if not values]}
                records.append(record); ids.append(mid)
        sections.append({'id': folder, 'label': label, 'medicines': ids})
    return {'title': 'مفردات — امتحانی مختصر نوٹس', 'section_order': [s[0] for s in SECTIONS],
            'policy': 'Extractive source-note revision aid; not medically verified or a prescribing guide. Missing fields are not invented. Doses are not converted.',
            'sections': sections, 'medicines': records}


def main():
    data = build_data()
    (OUT / 'revision-data.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    counts = Counter(key for m in data['medicines'] for key in m['missing_fields'])
    print('Medicines:', len(data['medicines']), 'Missing field counts:', dict(counts))


if __name__ == '__main__':
    main()

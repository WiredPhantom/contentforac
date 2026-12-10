#!/usr/bin/env python3
"""Build source-linked, extractive Urdu exam notes in the existing folder/file order.

No medical facts, extra synonyms, compounds, unit conversions or doses are invented.
The generated page is a revision aid for these notes, not a clinical reference.
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from bs4 import BeautifulSoup, Comment, NavigableString
from mufradat_headings import medicine_headings

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Reports/Mufradaat'
SECTIONS = [('Initial', 'ابتدائی مباحث'), ('First', 'حصہ اول'), ('Second', 'حصہ دوم'),
            ('Third', 'حصہ سوم'), ('Fourth', 'حصہ چہارم'), ('Animals', 'حیوانات'), ('Minerals', 'معدنیات')]
LABELS = {'identity': 'علمی / ماخذی نام', 'synonyms': 'مترادف نام — زیادہ سے زیادہ ۳',
          'mahiyat': 'ماہیت / شناخت', 'mizaj': 'مزاج', 'actions': 'افعال', 'uses': 'استعمال',
          'dose': 'مقدارِ خوراک — ماخذ کے مطابق', 'harm': 'مضر', 'corrective': 'مصلح',
          'substitute': 'بدل', 'compounds': 'مشہور مرکبات — زیادہ سے زیادہ ۲', 'benefit': 'نفع خاص'}
LANG = r'(?:عربی|فارسی|ہندی|سنسکرت|پنجابی|سندھی|گجراتی|بنگالی|مراٹھی|تامل|یونانی)'


def clean(text):
    # Apostrophes and ampersands belong to names (Fuller's Earth, T.Nees & ...).
    text = re.sub(r"[^\w\s\u0600-\u06ff.,:;!?()/+°%≈=–—−\-·|×<>'’&]", '', text)
    return re.sub(r'\s+', ' ', text).strip(' ▪:؛|·–—-')


def norm(text):
    return re.sub(r'[\u064b-\u065f\u0670]', '', clean(text))


def natural(path):
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', path.name)]


def classify(text):
    """Return an explicit field heading + any inline content, or a stop marker."""
    t = norm(text)
    if re.search(r'\bیاد|حفظ|تحقیق|کیمیا|فوری یادداشت', t) and len(t) < 100:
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
        ('uses', r'(?:استعمال|فوائد)'), ('dose', r'(?:مقدار[ِ ]*خوراک|خوراک)'),
        ('harm', r'(?:مضر|مضرت)'), ('corrective', r'مصلح'), ('substitute', r'بدل'),
        ('compounds', r'(?:مشہور[ ]*مرکبات|مرکبات)'), ('benefit', r'نفع[ِ ]*خاص')]
    for key, pattern in patterns:
        match = re.match(r'^(' + pattern + r')(?:\s*[:：]\s*(.*)|\s*$|\s*[—–(\-].*)$', t)
        if match:
            # Preserve original inline wording, including diacritics and units.
            value = clean(text.split(':', 1)[1]) if ':' in text else ''
            return key, value
    if re.search(r'نام|زبان|حفظ|\bیاد|تحقیق|کیمی|کیمیا|اجزاء|خاندان|اہم نکات|اہم معلومات|ضروری معلومات|ایک نظر|تقابل|اقسام|^احتیاط|دوز|موازنہ', t) and len(t) < 80:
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


def value_text(el):
    return clean(el.get_text(' ', strip=True))


def language_names(fragment, lines):
    """Prefer labelled cells. A shared language label is one value, not an empty one."""
    label = rf'{LANG}(?:\s*/\s*{LANG})*'
    pairs = []
    for name in fragment.select('.name-chip > .nc-lang, .id-item > .lbl'):
        value = name.find_next_sibling()
        if value and re.fullmatch(label, value_text(name)):
            pairs.append((value_text(name), value_text(value)))
    if not pairs:
        # Multiple labelled languages can share a single hero/header line.
        parts = [part.strip() for line in lines for part in re.split(rf'\|(?=\s*{LANG}\s*:)', line)]
        for i, part in enumerate(parts):
            match = re.fullmatch(rf'({label})(?:\s*[:：]\s*(.*)|\s+(.+))?', part)
            if not match:
                continue
            value = match[2] or match[3] or ''
            if not value and i + 1 < len(parts) and not classify(parts[i+1]):
                value = parts[i+1]
            if value and len(value) < 120 and not re.match(LANG + r'\b|میں\b', value):
                pairs.append((match[1], value))
    names = []
    for lang, value in pairs:
        first = re.split(r'،|\s+/\s*|/\s+', value)[0].strip()
        if first:
            names.append(f'{lang}: {first}')
    return unique(names)[:3]


def scoped_fields(fragment):
    """Read bounded source values before falling back to the legacy heading scanner.

    Only explicit fields take precedence. A short quick-fact box must not
    replace a longer dose or warning that qualifies a preparation/quantity.
    """
    result = defaultdict(list)
    for el in fragment.select('.sec-nafKhas .sec-body, .sec-nafa .pill-row > .pill, .sec-card.sec-nafaa .tag-list > .tag'):
        result['benefit'].append(value_text(el))
    for el in fragment.select('.sec-miqdar .sec-body'):
        result['dose'].append(value_text(el))
    for paragraph in fragment.select('p.mahiyat-text'):
        # A <br> separates description lines here. Inline emphasis doesn't.
        lines = [[]]
        for node in paragraph.descendants:
            if node.name == 'br':
                lines.append([])
            elif isinstance(node, NavigableString) and not isinstance(node, Comment):
                lines[-1].append(str(node))
        result['mahiyat'].extend(clean(''.join(line)) for line in lines)
    for lab in fragment.select('.qs-item > .qs-label'):
        if norm(value_text(lab)) == 'بدل':
            val = lab.find_next_sibling(class_='qs-val')
            if val:
                result['substitute'].append(value_text(val))
    for box in fragment.select('.sec-dose .dose-box'):
        num, unit = box.select_one('.dose-num'), box.select_one('.dose-label')
        if num and unit and re.fullmatch(r'\d+\s*←\s*\d+', num.get_text(strip=True)):
            # The arrow is the range separator, not decoration. Keep the
            # complete box, including any form/route after the unit.
            num.string = re.sub(r'\s*←\s*', '–', num.get_text(strip=True))
            result['dose'].append(value_text(box))
    marked = defaultdict(list)
    for el in fragment.select('[data-revision-field]'):
        key = el['data-revision-field']
        if key not in LABELS or not value_text(el):
            raise ValueError(f'Invalid marked revision field: {key}')
        marked[key].append(value_text(el))
    result.update(marked)
    return {key: unique(values) for key, values in result.items() if values}


def extract(fragment):
    notes = {}
    for el in fragment.select('[data-revision-hold], [data-revision-note]'):
        key = el.get('data-revision-hold') or el['data-revision-note']
        if key not in LABELS or key in notes or not value_text(el):
            raise ValueError(f'Invalid revision field note: {key}')
        notes[key] = {'kind': 'source-conflict' if el.has_attr('data-revision-hold') else 'note',
                      'text': value_text(el)}
        el.decompose()
    for el in fragment.select('script, style, footer, .footer, .compare-section, '
                              '[data-mufradat-image-caption], .mnemonic, .memory-tip, .tip-box, '
                              '.mnemo, .memory-box, .mnemonic-box, .mnemonic-card, .mnem-card, '
                              '.sec-mnemonic, .mbox'):
        el.decompose()
    # <br> inside these compact key facts wraps one value; it isn't a
    # sentence/field break. Keep the leading label as its own DOM node.
    for box in fragment.select('.kf, .info-pill:has(> .ip-label)'):
        for br in box.find_all('br'):
            br.replace_with(' ')
        box.smooth()
    bounded = scoped_fields(fragment)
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
    # paragraphs when the source offers both a brief and a detailed block.
    for key, groups in segments.items():
        groups = [unique(g) for g in groups if g]
        if not groups:
            continue
        raw[key] = max(groups, key=lambda g: len(' '.join(g)))
    # Identity and names come from explicit header elements / labeled language lines.
    identity = fragment.select_one('.drug-name-bn,.latin-name,.drug-latin,.drug-scientific,.sci-name,.botanical,.latin,.en,.herb-name-en')
    if identity and re.match(LANG + r'\s*:', value_text(identity)):
        # Some hero layouts use drug-name-bn for translations, not identity.
        identity = fragment.select_one('.drug-name-en, .drug-en')
    if identity:
        raw['identity'] = [clean(identity.get_text(' ', strip=True))]
    if not raw['identity']:
        raw['identity'] = [line for line in lines[:12] if re.match(r'^(?:B\.N\.:?\s*)?[A-Z][a-z]+\s+[a-z][a-z-]+', line)][:1]
    if not raw['identity']:
        for el in fragment.select('.drug-family,.family-badge,.botanical-name,.drug-botanical'):
            val = clean(el.get_text(' ', strip=True))
            if re.search(r'[A-Z][a-z]+ [a-z]{3,}', val):
                raw['identity'] = [val]; break
    raw['synonyms'] = language_names(fragment, lines)
    raw.update(bounded)
    for key, note in notes.items():
        if note['kind'] == 'source-conflict':
            raw[key] = []  # The lesson disagrees with itself; do not publish either reading.
    fields = {}
    limits = {'mahiyat': (2, 300), 'mizaj': (2, 190), 'actions': (5, 300), 'uses': (3, 440),
              'harm': (3, 380), 'corrective': (3, 220), 'substitute': (2, 180), 'benefit': (1, 180)}
    for key, values in raw.items():
        values = unique(values)
        if key == 'harm' or (key == 'benefit' and key in bounded):
            fields[key] = values
        elif key in limits:
            fields[key] = first_sentences(values, *limits[key])
        elif key == 'compounds':
            items = []
            for value in values:
                items.extend(x.strip(' .،') for x in re.split(r'،|؛|\s+[—·]\s+', value) if x.strip(' .،'))
            fields[key] = unique(items)[:2]
        else:
            fields[key] = values
    # Dose is deliberately unabridged: numeric ranges, qualifiers, routes and parts
    # remain attached. If the source did not label a dose, do not invent one.
    fields['dose'] = raw['dose']
    return fields, raw, notes


def build_data():
    inventory = json.loads((OUT / 'medicine-inventory.json').read_text())
    by_id = {m['id']: m for m in inventory['medicines']}
    sections = []; records = []
    for folder, label in SECTIONS:
        files = sorted((ROOT / 'Pages/Mufradaat' / folder).glob('*.html'), key=natural)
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
                mid = f'{p.relative_to(ROOT / "Pages/Mufradaat")}#{index+1}'
                m = by_id[mid]
                fragment = BeautifulSoup(source[start:positions[index+1] if index+1 < len(positions) else len(source)], 'html.parser')
                fields, evidence, notes = extract(fragment)
                record = {'id': mid, 'anchor': f'medicine-{len(records)+1:03}', 'section': folder,
                          'name': m['alt'], 'source': str(p.relative_to(ROOT)), 'heading_index': index+1,
                          'image': m['image'], 'fields': fields, 'source_blocks': evidence,
                          'missing_fields': [key for key, values in fields.items() if not values
                                             and notes.get(key, {}).get('kind') != 'source-conflict']}
                if notes:
                    record['field_notes'] = notes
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

#!/usr/bin/env python3
"""Build the exam-format modern chapter pages.

For every chapter of a subject this script combines

  * the topic notes written in Markdown   Notes/<subject>/term-N/<page>.md
  * the earlier chapter page, kept as is  Archive/<subject>-old/term-N/<page>.html
    (syllabus objectives and priorities, marks, title and every figure)
  * the shared design                     scripts/modern_exam/exam_template.html

into   Pages/<subject>/term-N/<page>.html

A chapter without a Markdown file yet keeps its earlier page (copied from the
archive), so the subject stays complete while it is being converted.

Usage (from the repository root or this folder; needs beautifulsoup4 + markdown):
    python3 scripts/modern_exam/build.py modern-pharmacology
    python3 scripts/modern_exam/build.py modern-pathology
    python3 scripts/modern_exam/build.py microbiology      # flat folder: Pages/microbiology/<page>.html
    python3 scripts/modern_exam/build.py modern-pharmacology --check   # exit 1 if a page is out of date

Markdown conventions (see Notes/<subject>/README.md for the full list):
    # Learn / # Answer / # Cases / # Revise / # Practice   the five tabs, in this order
    [[fig:<id>]]                                           place a figure from the earlier page
    ## Heading {#old-id}                                   keep every old section id (links point at them)
    ==text==                                               highlighter
    ::: note Title | ::: warn Title | ::: steps | ::: laq | ::: sn Title
    ::: case Title (answer after a line '???') | ::: mn Label | ::: nums
    ::: mcq  (? stem / - wrong / + right / = why)   ::: viva (Q: / A:)
    ::: end every container with a line ':::'
"""
import datetime
import html
import json
import re
import shutil
import sys
from pathlib import Path

import markdown
from bs4 import BeautifulSoup, NavigableString

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / 'exam_template.html'

SUBJECTS = {
    'modern-pharmacology': {'name': 'Modern Pharmacology', 'paper': 'Paper I'},
    # meta: rebuilt per page because the old pages counted chapters per term
    'modern-pathology': {'name': 'Modern Pathology', 'paper': 'Paper II', 'meta': 'UNIUG-MA · II BUMS · Paper II'},
    # theory (T) lessons and practical (P) stations; practical pages have viva but no MCQs
    'modern-bedside': {'name': 'Bedside Clinic', 'paper': 'Paper I'},
    # one shared topic (5a-5e) in a flat folder, no term-N subfolders
    'microbiology': {'name': 'Microbiology', 'paper': 'Paper I', 'flat': True},
}
# Microbiology: the six Topic 5 objectives of the study map, placed on the chapter that teaches them
# (row, rank, anchor, text). The practical slide-reading skill is listed with 5c.
MICRO_OBJECTIVES = {
    '5a': [('5.1', 'MK', '#classification', 'Classify microorganisms: bacteria, viruses, fungi and parasites.')],
    '5b': [('5.2', 'MK', '#toxins', 'Differentiate exotoxins and endotoxin.')],
    '5c': [('5.3', 'MK', '#gram-comparison', 'Explain Gram-positive and Gram-negative features with examples.'),
           ('5.4', 'DK', '#staphylococcus', 'Profiles: Staphylococcus, Streptococcus, Pneumococcus and M. tuberculosis.'),
           ('practical', 'MK', '#practical', 'Read a prepared Gram or acid-fast stained slide (practical).')],
    '5d': [('5.3', 'MK', '#gram-negative', 'Explain Gram-positive and Gram-negative features with examples.'),
           ('5.4', 'DK', '#ecoli', 'Profiles: E. coli, Salmonella, Shigella and N. meningitidis.')],
    '5e': [('5.5', 'MK', '#viruses', 'Explain virus morphology and general properties.'),
           ('5.6', 'NK', '#viral-replication', 'Describe viral replication and laboratory diagnosis.')],
}
SKIP_IDS = {'notes', 'worked-case', 'recall', 'case-title', 'h-recall'}
TABS = [('learn', 'Learn'), ('answer', 'Answer'), ('cases', 'Cases'), ('revise', 'Revise'), ('practice', 'Practice')]
NEXT_LABEL = {'answer': 'Exam answers', 'cases': 'Clinical cases', 'revise': 'Revise', 'practice': 'Practice: MCQs and viva'}
RANK_NAME = {'MK': 'Must know', 'DK': 'Desirable to know', 'NK': 'Nice to know'}
TERM_NAME = {'1': 'Term I', '2': 'Term II', '3': 'Term III'}
MIN = {'mcq': 10, 'viva': 10, 'case': 3}


class BuildError(Exception):
    pass


# --------------------------------------------------------------------------- legacy page
def legacy_info(path):
    s = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
    main = s.main
    if main.get('data-track'):
        return bedside_info(path, s)
    if main.select_one('.micro-weight'):
        return micro_info(path, s)
    weight = main.select_one('[data-shared-marks]')
    objectives = []
    rowed = main.select('section[data-row][id]')
    if rowed:
        # one section per syllabus objective; list them in the order of the "In this chapter" list
        texts = {a['href'][1:]: a.get_text(' ', strip=True) for a in s.select('details.local li a[href^="#"]')}
        order = list(texts)
        rowed = sorted(rowed, key=lambda sec: order.index(sec['id']) if sec['id'] in order else len(order))
        for sec in rowed:
            r = {'row': sec['data-row'], 'rank': sec['data-priority']}
            objectives.append({**r, 'ranks': [r], 'href': '#' + sec['id'],
                               'text': texts.get(sec['id']) or sec.find(['h2', 'h3']).get_text(' ', strip=True)})
    for li in ([] if rowed else s.select('details.local li')):
        abs_ = li.select('abbr.rank')
        if not abs_:            # heading without its own syllabus row
            continue
        a = li.select_one('a')
        text = (a or li).get_text(' ', strip=True)
        if a is None:
            for ab in abs_:
                text = text.replace(ab.get_text(strip=True), '', 1)
        # one list item can carry several syllabus rows (e.g. 32.1 and 33.1)
        ranks = [{'row': ab['data-row'], 'rank': ab.get_text(strip=True)} for ab in abs_]
        objectives.append({'row': ranks[0]['row'], 'rank': ranks[0]['rank'],
                           'ranks': ranks, 'text': text.strip()})
    figures = {}
    n = 0
    for f in main.select('figure'):
        if not f.get('id'):     # unnamed figure (sequence list, drawn schematic): give it a stable id
            n += 1
            f['id'] = f'figure-{n}'
        figures[f['id']] = str(f)
    eyebrow = main.select_one('.eyebrow').get_text(' ', strip=True)
    if weight is not None:
        w = {'kind': 'shared', 'group': weight['data-mark-group'], 'marks': weight['data-shared-marks'],
             'strong': weight.strong.get_text(' ', strip=True), 'span': weight.span.get_text(' ', strip=True)}
    else:
        tw = s.select_one('[data-topic-marks]')
        w = {'kind': 'topic', 'group': main['data-topic'], 'marks': tw['data-topic-marks'],
             'strong': tw.strong.get_text(' ', strip=True), 'span': tw.span.get_text(' ', strip=True)}
    # ids that must survive: every unit plus named sub-headings that other pages may link to
    units = [u['id'] for u in main.select('section.unit[id]')]
    units += [h['id'] for h in main.select('section.unit h3[id], section.unit h4[id]')
              if not h['id'].startswith('h-') and h['id'] not in SKIP_IDS and h['id'] not in units]
    return {
        'chapter': main['data-chapter'], 'topic': main['data-topic'],
        'term': main.get('data-term') or path.parent.name.split('-')[-1],
        'title': s.h1.get_text(' ', strip=True),
        'display': eyebrow.split('/')[-1].strip(),
        'meta': main.select_one('.meta').get_text(' ', strip=True),
        'weight': w,
        'objectives': objectives,
        'units': units,
        'figures': figures,
    }


def figures_of(main):
    figures, n = {}, 0
    for f in main.select('figure'):
        if not f.get('id'):
            n += 1
            f['id'] = f'figure-{n}'
        figures[f['id']] = str(f)
    return figures


def bedside_info(path, s):
    """Bedside clinic: one unit per learning point; a unit may carry several syllabus rows
    (data-rows) under one rank badge, or none (a listed skill without its own priority)."""
    main = s.main
    objectives = []
    for sec in main.select('section.unit[id]'):
        rows = sec.get('data-rows', '').split()
        ab = sec.select_one('.flag abbr.rank')
        ranks = [{'row': ' '.join(rows), 'rank': ab.get_text(strip=True)}] if ab else []
        objectives.append({'row': ' '.join(rows), 'rank': ranks[0]['rank'] if ranks else None, 'ranks': ranks,
                           'href': '#' + sec['id'], 'text': sec.h2.get_text(' ', strip=True)})
    wp = main.select_one('header.intro .weight')
    w = {'kind': 'bedside', 'group': wp['data-mark-group'], 'marks': wp['data-marks'],
         'strong': wp.strong.get_text(' ', strip=True), 'span': wp.span.get_text(' ', strip=True)}
    units = [u['id'] for u in main.select('section.unit[id]')]
    units += [h['id'] for h in main.select('section.unit h3[id], section.unit h4[id]')
              if not h['id'].startswith('h-') and h['id'] not in SKIP_IDS and h['id'] not in units]
    eyebrow = main.select_one('.eyebrow').get_text(' ', strip=True)
    return {
        'chapter': main['data-chapter'], 'topic': main['data-chapter'], 'term': main['data-term'],
        'track': main['data-track'],
        'title': s.h1.get_text(' ', strip=True),
        'display': eyebrow.split('/')[-1].strip(),
        'meta': main.select_one('.meta').get_text(' ', strip=True),
        'weight': w, 'objectives': objectives, 'units': units, 'figures': figures_of(main),
    }


def micro_info(path, s):
    """Microbiology: chapters 5a-5e share Topic 5 (15 marks); the study map lives on 5a (#coverage)."""
    main = s.main
    chapter = path.stem.split('-')[0]
    objectives = [{'row': row, 'rank': rank, 'ranks': [{'row': row, 'rank': rank}], 'href': href, 'text': text}
                  for row, rank, href, text in MICRO_OBJECTIVES[chapter]]
    units = [sec['id'] for sec in main.select('section.chapter[id]') if sec['id'] not in SKIP_IDS]
    units += [h['id'] for h in main.select('section.chapter [id]')
              if (h.name in ('h2', 'h3', 'h4') or 'profile' in (h.get('class') or [])) and not h['id'].startswith('h-')
              and h['id'] not in SKIP_IDS and h['id'] not in units]
    coverage = s.select_one('#coverage')
    return {
        'chapter': chapter, 'topic': '5', 'term': '2', 'micro': True,
        'title': s.h1.get_text(' ', strip=True), 'display': chapter,
        'meta': ' · '.join(x.get_text(' ', strip=True) for x in main.select('header.intro .meta > span')),
        'weight': {'kind': 'shared', 'group': '5a–5e', 'marks': '15', 'strong': 'Topic 5: 15 marks',
                   'span': 'shared across 5a–5e · MCQ and SAQ'},
        'objectives': objectives, 'units': units, 'figures': figures_of(main),
        'coverage': str(coverage) if coverage else None,
    }


# --------------------------------------------------------------------------- markdown source
CONTAINER = re.compile(r'^:::\s*(\w+)\s*(.*?)\s*$')


def split_tabs(text):
    parts, cur = {}, None
    for line in text.splitlines():
        m = re.match(r'^#\s+(Learn|Answer|Cases|Revise|Practice)\s*$', line)
        if m:
            cur = m.group(1).lower()
            if cur in parts:
                raise BuildError(f'tab "{m.group(1)}" appears twice')
            parts[cur] = []
            continue
        if cur is None:
            if line.strip():
                raise BuildError(f'text before the first tab heading: {line[:60]!r}')
            continue
        parts[cur].append(line)
    missing = [t for t, _ in TABS if t not in parts]
    if missing:
        raise BuildError('missing tabs: ' + ', '.join(missing))
    order = [t for t in parts]
    if order != [t for t, _ in TABS]:
        raise BuildError('tabs must be in the order Learn, Answer, Cases, Revise, Practice')
    return {k: '\n'.join(v) for k, v in parts.items()}


def md(text):
    text = re.sub(r'==(.+?)==', r'<mark>\1</mark>', text)
    return markdown.markdown(text, extensions=['tables', 'def_list', 'attr_list', 'sane_lists', 'md_in_html'],
                             output_format='html')


def inline(text):
    """Markdown for a single line, without the wrapping <p>."""
    out = md(text).strip()
    if out.startswith('<p>') and out.endswith('</p>'):
        out = out[3:-4]
    return out


class Ctx:
    def __init__(self, info):
        self.info = info
        self.mcq = []
        self.viva = []
        self.cases = 0
        self.figs_used = []


def render_container(kind, title, body, ctx):
    t = inline(title) if title else ''
    if kind in ('note', 'warn'):
        cls = 'note warn' if kind == 'warn' else 'note'
        k = f'<span class="k">{t}</span>' if t else ''
        return f'<div class="{cls}">{k}{md(body)}</div>'
    if kind == 'steps':
        items = []
        for line in body.splitlines():
            line = line.strip()
            if not line:
                continue
            if not line.startswith('- '):
                raise BuildError(f'steps: every line must start with "- ": {line[:50]!r}')
            head, _, via = line[2:].partition(' | ')
            v = f'<span class="via">{inline(via)}</span>' if via else ''
            items.append(f'<li><strong>{inline(head)}</strong>{v}</li>')
        return '<ol class="steps">' + ''.join(items) + '</ol>'
    if kind == 'laq':
        lines = body.strip().splitlines()
        marks = [l for l in lines if l.lower().startswith('marks:')]
        q = '\n'.join(l for l in lines if not l.lower().startswith('marks:')).strip()
        label = t or 'Long answer question'
        mk = ''
        if marks:
            cells = []
            for part in marks[0].split(':', 1)[1].split('|'):
                part = part.strip()
                m = re.match(r'(.*?)\s+(\d+(?:\.\d+)?)$', part)
                cells.append(f'<li>{html.escape(m.group(1))} <b>{m.group(2)}</b></li>' if m else f'<li>{html.escape(part)}</li>')
            mk = '<ul class="marks" aria-label="Suggested mark split">' + ''.join(cells) + '</ul>'
        return f'<div class="q-exam"><span class="k">{label}</span><p>{inline(q)}</p>{mk}</div>'
    if kind == 'sn':
        return f'<div class="sn"><h3>{t}</h3>{md(body)}</div>'
    if kind == 'case':
        ctx.cases += 1
        story, sep, answer = body.partition('\n???')
        if not sep:
            raise BuildError(f'case "{title}" has no ??? line before its answer')
        story_html = md(story).replace('<ol>', '<ol class="ask">', 1)
        return (f'<article class="case"><h3><span class="no">Case {ctx.cases}</span> {t}</h3>{story_html}'
                f'<details class="reveal"><summary>Show answer</summary><div class="ans">{md(answer)}</div></details></article>')
    if kind == 'mn':
        lines = body.strip().splitlines()
        hook = lines[0].strip()
        rest = '\n'.join(lines[1:]).strip()
        return (f'<div class="mn"><span class="k">{t}</span><p class="hook">{inline(hook)}</p>'
                f'{md(rest) if rest else ""}</div>')
    if kind == 'nums':
        cells = []
        for line in body.splitlines():
            line = line.strip()
            if not line:
                continue
            m = re.match(r'^-\s+\*\*(.+?)\*\*\s*(.*)$', line)
            if not m:
                raise BuildError(f'nums: use "- **value** meaning": {line[:50]!r}')
            cells.append(f'<div><b>{inline(m.group(1))}</b><span>{inline(m.group(2))}</span></div>')
        return '<div class="nums">' + ''.join(cells) + '</div>'
    if kind == 'mcq':
        cur = None
        for raw in body.splitlines():
            line = raw.strip()
            if not line:
                continue
            tag, rest = line[0], line[1:].strip()
            if tag == '?':
                cur = {'q': rest, 'o': [], 'a': None, 'w': ''}
                ctx.mcq.append(cur)
            elif cur is None:
                raise BuildError(f'mcq: option before a "?" stem: {line[:50]!r}')
            elif tag in '-+':
                if tag == '+':
                    if cur['a'] is not None:
                        raise BuildError(f'mcq: two right answers in {cur["q"][:50]!r}')
                    cur['a'] = len(cur['o'])
                cur['o'].append(rest)
            elif tag == '=':
                cur['w'] = rest
            else:
                raise BuildError(f'mcq: unknown line {line[:50]!r}')
        for q in ctx.mcq:
            if q['a'] is None or len(q['o']) < 3:
                raise BuildError(f'mcq: needs 3+ options and one "+": {q["q"][:60]!r}')
        return ''
    if kind == 'viva':
        cur = None
        for raw in body.splitlines():
            line = raw.strip()
            if not line:
                continue
            if line.startswith('Q:'):
                cur = [line[2:].strip(), '']
                ctx.viva.append(cur)
            elif line.startswith('A:') and cur is not None:
                cur[1] = line[2:].strip()
            elif cur is not None and cur[1]:
                cur[1] += ' ' + line
            else:
                raise BuildError(f'viva: unexpected line {line[:50]!r}')
        for q, a in ctx.viva:
            if not a:
                raise BuildError(f'viva: no answer for {q[:60]!r}')
        return ''
    raise BuildError(f'unknown container ::: {kind}')


def render_tab(text, ctx):
    out, buf, lines, i = [], [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        m = CONTAINER.match(line)
        fig = re.match(r'^\[\[fig:([\w-]+)\]\]\s*$', line.strip())
        if m and m.group(1):
            kind, title = m.group(1), m.group(2)
            body = []
            i += 1
            while i < len(lines) and lines[i].strip() != ':::':
                if CONTAINER.match(lines[i]) and CONTAINER.match(lines[i]).group(1):
                    raise BuildError(f'container ::: {kind} is not closed before ::: {CONTAINER.match(lines[i]).group(1)}')
                body.append(lines[i])
                i += 1
            if i == len(lines):
                raise BuildError(f'container ::: {kind} {title} is not closed')
            out.append(md('\n'.join(buf)))
            buf = []
            out.append(render_container(kind, title, '\n'.join(body), ctx))
        elif fig:
            fid = fig.group(1)
            if fid not in ctx.info['figures']:
                raise BuildError(f'[[fig:{fid}]] is not a figure of the earlier page (have: {", ".join(ctx.info["figures"])})')
            out.append(md('\n'.join(buf)))
            buf = []
            out.append(ctx.info['figures'][fid])
            ctx.figs_used.append(fid)
        else:
            buf.append(line)
        i += 1
    out.append(md('\n'.join(buf)))
    return '\n'.join(x for x in out if x.strip())


ARROW = re.compile('([↑↓])')


def polish(panel_html, tab):
    s = BeautifulSoup(panel_html, 'html.parser')
    # tables: wrapper, labels for the phone layout, stack wide ones
    for tb in s.find_all('table'):
        prev = tb.find_previous_sibling()
        if prev is not None and prev.name == 'p' and prev.get_text().startswith('Table:'):
            cap = s.new_tag('caption')
            for x in list(prev.contents):
                cap.append(x.extract())
            cap.contents[0].replace_with(cap.contents[0].replace('Table:', '', 1).lstrip())
            prev.decompose()
            tb.insert(0, cap)
        if tb.caption is None:
            raise BuildError('every table needs a "Table: caption" line (and a blank line) right before it: '
                             + tb.get_text(' ', strip=True)[:60])
        heads = [' '.join(th.get_text().split()) for th in tb.select('thead th')]
        rows = tb.select('tbody tr')
        longest = max((len(td.get_text(strip=True)) for tr in rows for td in tr.find_all('td')), default=0)
        # a table that cannot fit a 320 px phone (its longest words cannot wrap) is stacked as cards
        cols = [[c.get_text(' ', strip=True) for c in tr.find_all(['td', 'th'])] for tr in tb.find_all('tr')]
        widest = [max((len(w) for row in cols if k < len(row) for w in row[k].split()), default=0)
                  for k in range(len(heads))]
        min_px = sum(w * 8.5 + 18 for w in widest)
        if len(heads) >= 3 and (longest > 40 or min_px > 290):
            tb['class'] = tb.get('class', []) + ['st']
        for tr in rows:
            for k, td in enumerate(tr.find_all('td')):
                if k < len(heads):
                    td['data-label'] = heads[k]
        for cell in tb.find_all(['td', 'th']):
            if cell.get('style'):
                del cell['style']
        if not (tb.parent and tb.parent.name == 'div' and 'tw' in tb.parent.get('class', [])):
            tb.wrap(s.new_tag('div', attrs={'class': 'tw'}))
    # numbered h3 in Learn / Answer (not inside short notes, cases or figures)
    if tab in ('learn', 'answer'):
        n = 0
        for h in s.find_all('h3'):
            if h.find_parent(class_=['sn', 'case', 'atlas']):
                continue
            if h.find_previous('h2') is not None and h.find_previous('h2').get_text(strip=True).lower().startswith('short notes'):
                continue
            n += 1
            no = s.new_tag('span', attrs={'class': 'no'})
            no.string = str(n)
            h.insert(0, no)
    for dl in s.find_all('dl'):
        if not dl.find_parent('figure'):
            dl['class'] = dl.get('class', []) + ['defs']
            pairs = []
            dts = dl.find_all('dt', recursive=False)
            for dt in dts:
                dd = dt.find_next_sibling('dd')
                pairs.append((dt.extract(), dd.extract() if dd else None))
            for dt, dd in pairs:
                div = s.new_tag('div')
                div.append(dt)
                if dd:
                    div.append(dd)
                dl.append(div)
    # colour arrows (outside figures)
    for node in list(s.find_all(string=ARROW)):
        if node.find_parent(['figure', 'script', 'style', 'svg']) or node.parent.get('class') in (['up'], ['down']):
            continue
        parts = ARROW.split(str(node))
        new = []
        for p in parts:
            if p == '↑' or p == '↓':
                sp = s.new_tag('span', attrs={'class': 'up' if p == '↑' else 'down'})
                sp.string = p
                new.append(sp)
            elif p:
                new.append(NavigableString(p))
        for x in new:
            node.insert_before(x)
        node.extract()
    return str(s)


# --------------------------------------------------------------------------- page assembly
def lede(info):
    ranks = [r['rank'] for o in info['objectives'] for r in o['ranks']]
    pri = next((r for r in ('MK', 'DK', 'NK') if r in ranks), None)
    span = info['weight']['span']
    fmt = (span.split('eligible:')[-1] if 'eligible:' in span else span.split('·')[-1]).strip()
    fmt = fmt.replace(' and ', ' + ')
    bits = [f'<span><em>Topic</em>{html.escape(info["display"])}</span>']
    if pri:
        bits.append(f'<span><em>Priority</em>{RANK_NAME[pri]}</span>')
    if info['weight']['kind'] == 'bedside':
        w = info['weight']
        if info['track'] == 'practical':
            bits.append('<span><em>Asked as</em>Practical + viva</span>')
            extra = f' · {html.escape(w["group"])}' if w['marks'] else ''
        else:
            bits.append(f'<span><em>Asked as</em>{html.escape(fmt)}</span>')
            extra = f' · Topics {html.escape(w["group"])}'
        bits.append(f'<span><em>Marks</em>{html.escape(w["strong"])}{extra}</span>')
        return ''.join(bits)
    bits.append(f'<span><em>Asked as</em>{html.escape(fmt)}</span>')
    if info['weight']['kind'] == 'shared':
        bits.append(f'<span><em>Marks</em>{info["weight"]["marks"]} shared · Topics {html.escape(info["weight"]["group"])}</span>')
    else:
        bits.append(f'<span><em>Marks</em>{info["weight"]["marks"]} for Topic {html.escape(info["weight"]["group"])}</span>')
    return ''.join(bits)


def rank_badge(r):
    return f'<abbr class="rank {r["rank"].lower()}" data-row="{r["row"]}" title="{RANK_NAME[r["rank"]]}">{r["rank"]}</abbr>'


NO_RANK = '<span class="rank none" title="No separate priority">—</span>'


def bedside_syllabus(info, map_href):
    w = info['weight']
    items = ''.join(
        '<li>' + (''.join(rank_badge(r) for r in o['ranks']) or NO_RANK)
        + f'<a href="{o["href"]}">{html.escape(o["text"])}</a></li>' for o in info['objectives'])
    return (f'<div class="syl" id="syllabus"><span class="k">In the syllabus</span><ul>{items}</ul>'
            f'<p class="marks-line weight" data-mark-group="{html.escape(w["group"])}" data-marks="{w["marks"]}">'
            f'<strong>{html.escape(w["strong"])}</strong> · <span>{html.escape(w["span"])}</span></p>'
            f'<p class="meta">{html.escape(info["meta"])} · <a class="map-link" href="{map_href}">Study map &amp; marks →</a></p></div>')


def syllabus_box(info, map_href=None):
    w = info['weight']
    map_link = f' · <a class="map-link" href="{map_href}">Topic 5 study map →</a>' if map_href else ''
    items = ''.join(
        '<li>' + ' '.join(
            f'<abbr class="rank {r["rank"].lower()}" data-row="{r["row"]}" title="{RANK_NAME[r["rank"]]}">{r["rank"]}</abbr>'
            for r in o['ranks']) +
        (f'<a href="{o["href"]}">{html.escape(o["text"])}</a></li>' if o.get('href') else
         f'<span>{html.escape(o["text"])}</span></li>') for o in info['objectives'])
    ul = f'<ul>{items}</ul>' if items else '<p class="small" style="margin:0">Covered within the shared topic; no separate objective row in the syllabus table.</p>'
    return (f'<div class="syl" id="syllabus"><span class="k">In the syllabus</span>{ul}'
            + (f'<p class="marks-line" data-mark-group="{w["group"]}" data-shared-marks="{w["marks"]}">' if w['kind'] == 'shared'
               else f'<p class="marks-line" data-topic-marks="{w["marks"]}">') +
            f'<strong>{html.escape(w["strong"])}</strong> · <span>{html.escape(w["span"])}</span></p>'
            f'<p class="meta">{html.escape(info["meta"])}{map_link}</p></div>')


def jumps(info):
    links = []
    for fid, fhtml in info['figures'].items():
        f = BeautifulSoup(fhtml, 'html.parser').figure
        cap = f.figcaption
        label = cap.select_one('strong') or cap
        name = label.get_text(' ', strip=True)
        if cap.select_one('.atlas-label') and label is cap:
            name = name.replace(cap.select_one('.atlas-label').get_text(' ', strip=True), '', 1).strip()
        links.append(f'<a href="#{fid}">{html.escape(name)}</a>')
    return ('<nav class="study-jumps" aria-label="Diagrams in this topic"><span class="k">Diagrams</span>'
            + ''.join(links) + '</nav>') if links else ''


def practice_extras(ctx):
    viva = ''.join(
        f'<details class="viva"><summary><span class="n">{i}</span>{inline(q)}</summary><div class="a">{inline(a)}</div></details>'
        for i, (q, a) in enumerate(ctx.viva, 1))
    printlist = ''.join(
        '<li>' + html.escape(q['q']) + ' ' + '   '.join(f'{chr(65 + k)}) {html.escape(o)}' for k, o in enumerate(q['o']))
        + f'  — Answer {chr(65 + q["a"])}. {html.escape(q["w"])}</li>' for q in ctx.mcq)
    if not ctx.mcq:
        quiz = ''
    else:
        quiz = (f'<h2>MCQs</h2><div class="quiz" id="quiz"><div class="qhead"><span id="qcount">Question 1 of {len(ctx.mcq)}</span>'
            '<span id="qscore">0 correct</span></div><div class="qbar"><i id="qfill"></i></div><div id="qstage"></div>'
            '<div class="qnav" id="qnav"><button class="btn" type="button" id="qprev">Back</button>'
            '<button class="btn pri" type="button" id="qnext">Skip</button></div>'
            '<div class="result" id="qresult" hidden></div><div class="review" id="qreview" hidden></div></div>'
            f'<ol class="printlist" id="printlist">{printlist}</ol>')
    vivablock = (('<hr>' if ctx.mcq else '') + '<div class="vhead"><h2 style="margin:0">Viva</h2>'
                 '<button class="btn link" type="button" id="vivaToggle">Show all answers</button></div>'
                 '<p class="small">Say the answer aloud before you open it.</p>'
                 f'<div id="vivalist">{viva}</div>')
    return quiz, vivablock


def build_page(subject, info, src_text, chapters, idx):
    conf = SUBJECTS[subject]
    if 'meta' in conf:
        info = {**info, 'meta': f'{conf["meta"]} · {TERM_NAME[info["term"]]} · Chapter {idx + 1} of {len(chapters)}'}
    ctx = Ctx(info)
    tabs = split_tabs(src_text)
    panels = []
    practical = info.get('track') == 'practical'
    tab_names = dict(TABS, answer='Station') if practical else dict(TABS)
    next_label = dict(NEXT_LABEL, answer='Station guide', practice='Practice: viva') if practical else NEXT_LABEL
    me = chapters[idx]
    first = chapters[0]
    map_href = '#term-map' if me is first else rel(me['out'], first['out']) + '#term-map'
    if info.get('micro'):
        map_href = '#coverage' if me is first else rel(me['out'], first['out']) + '#coverage'
    for n, (tid, _) in enumerate(TABS):
        body = render_tab(tabs[tid], ctx)
        if tid == 'practice':
            quiz, vivablock = practice_extras(ctx)
            body = quiz + '\n' + body + '\n' + vivablock
        body = polish(body, tid)
        if tid == 'learn':
            box = (bedside_syllabus(info, map_href) if info['weight']['kind'] == 'bedside'
                   else syllabus_box(info, map_href if info.get('micro') else None))
            body = box + '\n' + jumps(info) + '\n' + body
        if n + 1 < len(TABS):
            nxt = TABS[n + 1][0]
            body += (f'\n<div class="next"><button type="button" data-go="{nxt}"><small>Next</small>'
                     f'{next_label[nxt]} →</button></div>')
        hidden = '' if n == 0 else ' hidden'
        panels.append(f'<section class="panel" id="panel-{tid}" role="tabpanel" aria-labelledby="t-{tid}"{hidden}>\n{body}\n</section>')
    # checks
    ids = set(re.findall(r'\sid="([^"]+)"', '\n'.join(panels)))
    lost = [u for u in info['units'] if u not in ids]
    if lost:
        raise BuildError('keep the old section ids so links still work; add {#id} to a heading for: ' + ', '.join(lost))
    unused = [f for f in info['figures'] if f not in ctx.figs_used]
    dup = sorted({f for f in ctx.figs_used if ctx.figs_used.count(f) > 1})
    if unused:
        raise BuildError('figures from the earlier page not placed: ' + ', '.join(f'[[fig:{f}]]' for f in unused))
    if dup:
        raise BuildError('figures placed twice: ' + ', '.join(dup))
    if practical and ctx.mcq:
        raise BuildError('practical stations have viva questions only; remove the ::: mcq block')
    if len(ctx.mcq) < (0 if practical else MIN['mcq']) or len(ctx.viva) < MIN['viva'] or ctx.cases < MIN['case']:
        raise BuildError(f'needs at least {MIN["mcq"]} MCQs, {MIN["viva"]} viva and {MIN["case"]} cases '
                         f'(has {len(ctx.mcq)}, {len(ctx.viva)}, {ctx.cases})')

    tabs_html = '\n'.join(
        f'  <button role="tab" id="t-{tid}" aria-controls="panel-{tid}" aria-selected="{"true" if n == 0 else "false"}"'
        f'{"" if n == 0 else " tabindex=" + chr(34) + "-1" + chr(34)}>{tab_names[tid]}</button>'
        for n, (tid, _) in enumerate(TABS))
    pager = []
    if idx > 0:
        p = chapters[idx - 1]
        pager.append(f'<a rel="prev" href="{rel(me["out"], p["out"])}"><small>← Previous · {html.escape(p["display"])}</small>{html.escape(p["title"])}</a>')
    if idx + 1 < len(chapters):
        q = chapters[idx + 1]
        pager.append(f'<a rel="next" href="{rel(me["out"], q["out"])}"><small>Next · {html.escape(q["display"])} →</small>{html.escape(q["title"])}</a>')
    pager_html = '<nav class="pager" aria-label="Previous and next chapters">' + ''.join(pager) + '</nav>'
    terms = {}
    for c in chapters:
        terms.setdefault((c['term'], c.get('track')), []).append(c)
    groups = []
    for (term, track), cs in terms.items():
        lis = ''.join(
            f'<li><a class="chapter-entry" href="{rel(me["out"], c["out"])}"{" aria-current=" + chr(34) + "page" + chr(34) if c is me else ""}>'
            f'<span class="c">{html.escape(c["display"])}</span>{html.escape(c["title"])}</a></li>' for c in cs)
        name = TERM_NAME[term] + (f' · {track.capitalize()}' if track else '')
        groups.append(f'<div class="term"><h4>{name}</h4><ol>{lis}</ol></div>')
    topics = (f'<details class="topics" id="term-map"><summary>All {len(chapters)} topics</summary>' + ''.join(groups) + '</details>')
    if info['weight']['kind'] == 'bedside' and me is first:
        topics = study_map(me, terms, len(chapters))
    if info.get('micro') and me is first:
        topics = micro_map(info, groups, len(chapters))

    conf = SUBJECTS[subject]
    title = info['title']
    h1 = html.escape(title)
    page = TEMPLATE.read_text(encoding='utf-8')
    mcq_json = json.dumps(ctx.mcq, ensure_ascii=False).replace('</', '<\\/')
    rep = {
        '@@TITLE@@': html.escape(title), '@@CODE@@': html.escape(info['display']), '@@SUBJECT@@': conf['name'],
        '@@PAPER@@': conf['paper'], '@@TERMNAME@@': TERM_NAME[info['term']], '@@H1@@': h1, '@@LEDE@@': lede(info),
        '@@TABS@@': tabs_html, '@@CHAPTER@@': info['chapter'], '@@TOPIC@@': info['topic'], '@@TERM@@': info['term'],
        '@@MAINATTR@@': f' data-track="{info["track"]}"' if info.get('track') else '',
        '@@PANELS@@': '\n\n'.join(panels), '@@PAGER@@': pager_html, '@@TOPICS@@': topics,
        '@@MCQ@@': mcq_json,
    }
    for k, v in rep.items():
        page = page.replace(k, v)
    if '@@' in page:
        raise BuildError('unfilled placeholder: ' + re.search(r'@@\w+@@', page).group(0))
    return page


STUDY_MAP_INTRO = (
    '<p><strong>II BUMS · UNIUG-SUI.</strong> Sareeriyat wa Usoole Ilaj (Bed Side Clinic and Principles of Management) '
    'has one written Paper I. This map covers its modern bedside material, not a separate modern paper. Read a '
    '<strong>T</strong> lesson for the reasoning, then use its <strong>P</strong> pages to practise the examination. '
    'The practical numbering restarts at 1: T2 is the history lesson and P1A–H are its activities.</p>'
    '<p><strong>MK</strong> = Must know; <strong>DK</strong> = Desirable to know; <strong>NK</strong> = Nice to know. '
    'Read the badge beside the specific learning point. For example, the role of an ECG is DK in theory, but '
    'interpreting a tracing is MK in practice. A dash means no separate priority, not “optional”.</p>')


def study_map(me, terms, total):
    """Bedside: the first page carries the whole map of chapters, learning points, ranks and marks."""
    groups = []
    for (term, track), cs in terms.items():
        chs = []
        for c in cs:
            base = '' if c is me else rel(me['out'], c['out'])
            lis = ''.join('<li>' + (''.join(rank_badge(r) for r in o['ranks']) or NO_RANK)
                          + f'<a href="{base}{o["href"]}">{html.escape(o["text"])}</a></li>' for o in c['objectives'])
            w = c['weight']
            chs.append(f'<div class="map-ch"><a class="chapter-entry" href="{rel(me["out"], c["out"])}"'
                       f'{" aria-current=" + chr(34) + "page" + chr(34) if c is me else ""}>'
                       f'<span class="c">{html.escape(c["display"])}</span>{html.escape(c["title"])}</a>'
                       f'<p class="map-weights">{html.escape(w["strong"])} · {html.escape(w["span"])}</p><ul>{lis}</ul></div>')
        groups.append(f'<div class="map-group"><h4>{TERM_NAME[term]} · {"Written theory" if track == "theory" else "Practical"}'
                      f' <span class="count">· {len(cs)} chapters</span></h4>{"".join(chs)}</div>')
    return (f'<details class="topics study-map" id="term-map"><summary>Study map &amp; exam weights · {total} chapters</summary>'
            f'<div class="map-intro">{STUDY_MAP_INTRO}</div>' + ''.join(groups) + '</details>')


def micro_map(info, groups, total):
    """Microbiology: Topic 5 objectives (kept from the earlier study map) above the chapter list."""
    cov = BeautifulSoup(info['coverage'], 'html.parser').details
    cov.summary.decompose()
    body = ''.join(str(x) for x in cov.contents if not isinstance(x, NavigableString) or x.strip())
    return (f'<details class="topics study-map" id="term-map"><summary>Topic 5 study map &amp; exam weight · {total} chapters</summary>'
            f'<div class="map-intro micro-map" id="coverage">{body}</div>' + ''.join(groups) + '</details>')


def rel(a, b):
    import os
    return os.path.relpath(b, a.parent).replace(os.sep, '/')


def chapters_of(subject):
    legacy_root = ROOT / 'Archive' / f'{subject}-old'
    flat = SUBJECTS[subject].get('flat')
    pages = sorted(legacy_root.glob('*.html' if flat else 'term-*/*.html'))
    if not pages:
        raise BuildError(f'no earlier pages in {legacy_root}')
    chapters = []
    for p in pages:
        info = legacy_info(p)
        sub = () if flat else (p.parent.name,)
        out = ROOT.joinpath('Pages', subject, *sub, p.name)
        src = ROOT.joinpath('Notes', subject, *sub, p.stem + '.md')
        chapters.append({**info, 'legacy': p, 'out': out, 'src': src})
    # pathology/pharmacology: 9a, 26b; bedside: theory t1-t11 before the practical stations p1a-p9d of each term
    key = lambda c: (int(c['term']), c['chapter'][0] == 'p', int(re.search(r'\d+', c['chapter']).group(0)), c['chapter'])
    chapters.sort(key=key)
    return chapters


def main(argv):
    if len(argv) < 2 or argv[1] not in SUBJECTS:
        print(__doc__)
        return 2
    subject, check = argv[1], '--check' in argv
    chapters = chapters_of(subject)
    built, kept, stale, errors = 0, 0, [], []
    for i, c in enumerate(chapters):
        try:
            if c['src'].exists():
                page = build_page(subject, c, c['src'].read_text(encoding='utf-8'), chapters, i)
                built += 1
            else:
                page = c['legacy'].read_text(encoding='utf-8')
                kept += 1
        except BuildError as e:
            errors.append(f'{c["src"].relative_to(ROOT)}: {e}')
            continue
        if check:
            if not c['out'].exists() or c['out'].read_text(encoding='utf-8') != page:
                stale.append(str(c['out'].relative_to(ROOT)))
        else:
            c['out'].parent.mkdir(parents=True, exist_ok=True)
            if not c['out'].exists() or c['out'].read_text(encoding='utf-8') != page:
                c['out'].write_text(page, encoding='utf-8')
    for e in errors:
        print('ERROR', e)
    if check and stale:
        print('out of date (run build.py):', *stale, sep='\n  ')
    print(f'{subject}: {built} exam-format pages, {kept} earlier pages kept, {len(errors)} errors')
    return 1 if errors or (check and stale) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))

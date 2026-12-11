"""Offline audit of II BUMS UNIUG-SUI (Sareeriyat), modern bedside only.

Table 2 numbers the theory topics; 4a letters the activities within a *different*
practical topic list. In Tn.j / Pn.j, j is a local ordinal in Table 3 / 4,
not an official competency ID. Some rows include classical material: a retained
row means that its modern clinical aspect is taught, not that the whole row is
modern. Weights come from the merged cells in 6F and separate heads in 6H.
"""
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'Pages' / 'modern-bedside'
THEORY = {
    'T1': 'M' * 11, 'T2': 'M' * 9, 'T3': 'MMD' + 'M' * 21,
    'T4': 'M' * 34 + 'DDDN', 'T5': 'M' * 28 + 'DMDDN', 'T6': 'M' * 21 + 'DDN',
    'T7': 'MMMMMMMMMMMMMMMMMMDDDMMDDNNMNDDMNDMNDNDMDMMNMMMNDMM',
    'T8': 'MMMMMMMMDMMNDDMMNND', 'T9': 'M' * 35,
    'T10': 'MMMMMMMMMMDMDDMDNDMMDDNDMD', 'T11': 'MMMDNMMMDND',
    'T12': 'MMMMMMMMMMMMMMMMMMDMDDMMMMMMMMMMMMMMMMMMMMMNN',
    'T13': 'MMMDMMDMMMMDMMMMMMMMMMMMMDMMMMMDDDMMMMMMMMMMM',
}
PRACTICAL = {
    'P1': 'M' * 9, 'P2': 'M' * 16, 'P3': 'MMMMDMMMMMMMMMMMMMMDM', 'P4': 'M' * 14,
    'P5': 'M' * 9, 'P6': 'M' * 24 + 'DDDMNNDM', 'P7': 'MMMM',
    'P8': 'DDMMDDMMMN', 'P9': 'MMMMMDMMMM',
}
# Only the following rows have no in-scope target. Classical temperament and
# humoral diagnosis (1,4–7,9), compound / named organ-specific pulse classes
# and organ-specific urine signatures (7,9), and natural faculties (10.9) do
# not become contemporary disease tests. 12–13 teach Unani treatment, not exam.
OUTSIDE = {
    'T1': '5,7-11', 'T4': '4-8,10-14', 'T5': '3-7', 'T6': '3-8',
    'T7': '8,19,22-27,30,44,47,48,50,51', 'T9': '8,9,23,25,26,29',
    'T10': '9', 'T12': '1-45', 'T13': '1-45', 'P6': '27',
}
# Independently check where the practical rows land, including investigations
# that have no separately lettered station (e.g. X-ray, ECG and joint tests).
STATIONS = {
    'p1a': '1-2', 'p1b': '3', 'p1c': '4', 'p1d': '5', 'p1e': '6', 'p1f': '7', 'p1g': '8', 'p1h': '9',
    'p2a': '1', 'p2b': '', 'p2c': '1', 'p2d': '2', 'p2e': '3-6', 'p2f': '7', 'p2g': '8',
    'p2h': '9', 'p2i': '10', 'p2j': '11-12', 'p2k': '13-16',
    'p3a': '1-5,14', 'p3b': '6-10,12-13,15-16,21', 'p3c': '17-20', 'p3d': '11',
    'p4a': '1-6', 'p4b': '5-9', 'p4c': '13-14', 'p4d': '9-12',
    'p5a': '1-3', 'p5b': '4', 'p5c': '', 'p5d': '5-9',
    'p6a': '1-26', 'p6c': '28-32', 'p7a': '1', 'p7b': '2', 'p7c': '3', 'p7d': '4',
    **{f'p8{letter}': str(i) for i, letter in enumerate('abcdefghij', 1)},
    'p9a': '1-2', 'p9b': '5-7', 'p9c': '4,8', 'p9d': '3,4,9,10',
}
TERMS = (
    ['t1', 't2', 't3', 't4'] + [k for k in STATIONS if k[1] in '123'],
    ['t5', 't6', 't7', 't8', 't9'] + [k for k in STATIONS if k[1] in '4567'],
    ['t10', 't11'] + [k for k in STATIONS if k[1] in '89'],
)
NO_SEPARATE_RANK = {('t3', 'ent'), ('t5', 'tap'), ('t6', 'inspect'), ('p2b', 'facies'),
                    ('p2j', 'ear-nose'), ('p5c', 'border'), ('p5d', 'recording'), ('p9d', 'leg-raise')}


def expand(prefix, spec):
    out = set()
    for item in filter(None, spec.split(',')):
        lo, _, hi = item.partition('-')
        out.update(f'{prefix}.{i}' for i in range(int(lo), int(hi or lo) + 1))
    return out


def resolve(path, href):
    url = urlsplit(href)
    return ((path.parent / url.path).resolve() if url.path else path, url.fragment)


def label(node):
    badge = node.select_one('abbr.rank')
    return badge.get_text(strip=True) if badge else None


def exam(doc):
    return doc.main.get('data-format') == 'exam'


def units(doc):
    """(id, rows, rank) for each learning point. Earlier pages: one section.unit each;
    exam-format pages: one line of the syllabus box each, linking to its kept id."""
    if exam(doc):
        out = []
        for li in doc.select('#syllabus li'):
            badge = li.select_one('abbr.rank')
            uid = li.a['href'][1:]
            assert doc.find(id=uid) is not None, uid
            out.append((uid, badge['data-row'].split() if badge else [], label(li)))
        return out
    return [(sec['id'], sec['data-rows'].split(), label(sec.select_one('.flag'))) for sec in doc.select('.unit')]


class ModernBedside(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {p: BeautifulSoup(p.read_text(encoding='utf-8'), 'html.parser') for p in FOLDER.rglob('*.html')}
        cls.paths = {doc.main['data-chapter']: p for p, doc in cls.docs.items()}
        cls.order = sum(TERMS, [])

    def test_official_term_track_and_chapter_boundaries(self):
        self.assertEqual(len(self.docs), 62)
        self.assertCountEqual(self.paths, self.order)
        home = ROOT / 'index.html'
        block = BeautifulSoup(home.read_text(encoding='utf-8'), 'html.parser').select_one('#modern-bedside')
        self.assertEqual(resolve(home, block.select_one('.term-intro a')['href']), (self.paths['t1'], 'term-map'))
        self.assertEqual([resolve(home, a['href'])[0] for a in block.select('a.card')],
                         [self.paths[k] for k in self.order])
        for term, codes in enumerate(TERMS, 1):
            for k in codes:
                with self.subTest(k=k):
                    path = self.paths[k]
                    doc = self.docs[path]
                    self.assertEqual(path.parent, FOLDER / f'term-{term}')
                    self.assertEqual(doc.main['data-term'], str(term))
                    self.assertEqual(doc.main['data-track'], 'theory' if k.startswith('t') else 'practical')
                    self.assertIn('II BUMS · UNIUG-SUI', doc.select_one('.meta').text)
                    i = self.order.index(k)
                    for rel, start, stop in [('prev', max(0, i-1), i), ('next', i+1, i+2)]:
                        self.assertEqual([resolve(path, a['href'])[0] for a in doc.select(f'.pager [rel={rel}]')],
                                         [self.paths[x] for x in self.order[start:stop]])

    def test_all_retained_rows_and_only_their_assigned_ranks(self):
        self.assertEqual(sum(map(len, THEORY.values())), 371)
        self.assertEqual(sum(map(len, PRACTICAL.values())), 125)
        expected = {f'{prefix}.{i}': char + 'K' for prefix, codes in {**THEORY, **PRACTICAL}.items()
                    for i, char in enumerate(codes, 1) if f'{prefix}.{i}' not in expand(prefix, OUTSIDE.get(prefix, ''))}
        seen, unranked = {}, set()
        for k, path in self.paths.items():
            prefix = re.match(r'[tp]\d+', k)[0].upper()
            on_page = set()
            for uid, rows, rank in units(self.docs[path]):
                with self.subTest(chapter=k, section=uid):
                    if not rows:
                        self.assertIsNone(rank)
                        unranked.add((k, uid))
                    for row in rows:
                        self.assertTrue(row.startswith(prefix + '.'))
                        self.assertEqual(rank, expected[row], row)
                        seen[row] = rank
                        on_page.add(row)
            if k in STATIONS:
                self.assertEqual(on_page, expand(prefix, STATIONS[k]), k)
        self.assertEqual(unranked, NO_SEPARATE_RANK)
        self.assertEqual(seen, expected)
        self.assertEqual([sum(key.startswith(t) for key in seen) for t in 'TP'], [233, 124])

    def test_separate_shared_weights_and_question_eligibility(self):
        practical = {'1': ('History taking', '5'), '2': ('General examination', '15'),
                     '3': ('Digestive examination', '12'), '4': ('Respiratory examination', '12'),
                     '5': ('Cardiovascular examination', '12'), '6': ('Pulse', ''),
                     '7': ('Genitourinary examination', '8'), '8': ('Nervous system examination', '12'),
                     '9': ('Musculoskeletal examination', '4')}
        for k, path in self.paths.items():
            with self.subTest(k=k):
                w, = self.docs[path].select('header.intro .weight, #syllabus .weight')
                if k.startswith('t'):
                    n = int(k[1:])
                    group = next((g, m) for a, b, g, m in [(1, 2, '1–2', '8'), (3, 4, '3–4', '22'),
                                 (5, 6, '5–6', '22'), (7, 9, '7–9', '18'), (10, 11, '10–11', '13')] if a <= n <= b)
                    formats = 'MCQ, SAQ and LAQ' if n in (3, 4, 5, 6, 10) else 'MCQ and SAQ'
                    self.assertTrue(w.text.endswith(f'Topic {n} eligible: {formats}'))
                else:
                    group = ('Vitals', '10') if k == 'p2k' else practical[k[1]]
                    self.assertNotIn('MCQ', w.text)
                self.assertEqual((w['data-mark-group'], w['data-marks']), group)

    def test_map_objective_links_recall_targets_and_mobile_tables(self):
        first = self.paths['t1']
        study_map, = self.docs[first].select('#term-map')
        self.assertEqual([resolve(first, a['href'])[0] for a in study_map.select('a.chapter-entry')],
                         [self.paths[k] for k in self.order])
        entries = []
        for k in self.order:
            path = self.paths[k]
            doc = self.docs[path]
            self.assertEqual(resolve(path, doc.select_one('.map-link')['href']), (first, 'term-map'))
            if exam(doc):   # every exam page lists all topics; only the first carries the ranked map
                self.assertEqual(bool(doc.select('#term-map .map-group')), first == path)
            else:
                self.assertEqual(bool(doc.select('#term-map')), first == path)
            entries.extend(((path, uid), rank) for uid, _, rank in units(doc))
            quizzes = doc.select('#recall .quiz')
            self.assertGreaterEqual(len(quizzes), 0 if exam(doc) else 2)
            for quiz in quizzes:
                self.assertTrue(quiz.select_one('.answer > p').get_text(strip=True))
                self.assertIn(resolve(path, quiz.select_one('.answer-link a')['href'])[1],
                              {sec['id'] for sec in doc.select('.unit')})
            for table in doc.select('table'):
                self.assertTrue(table.caption.get_text(strip=True))
                headings = [th.text for th in table.select('thead th')][0 if exam(doc) else 1:]
                if exam(doc):
                    headings = [' '.join(h.split()) for h in headings]
                for row in table.select('tbody tr'):
                    self.assertEqual([c['data-label'] for c in row.select('td')], headings)
        self.assertEqual([(resolve(first, li.a['href']), label(li)) for li in study_map.select('.map-group li')], entries)


if __name__ == '__main__':
    unittest.main()

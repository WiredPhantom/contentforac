"""Offline audit of the NCISM II BUMS UNIUG-MA, Paper II modern pathology readers.

Term I: Table 2 (printed p. 11) gives lettered subtopics; Table 3 (pp. 25–29)
priorities in source order; Table 6F (p. 49) *whole-topic* marks.
Term II: Table 2 (p. 12), Table 3 (pp. 29–33), blueprint pp. 49–54. Rows are
ordinal positions in the *whole* topic (including classical rows). 16a's
Zayābīṭus row is classical despite a CO5 tag; Topic 17 repeats 16b's stone
objective. Neither creates another modern chapter or objective.
Term III: Table 2 (pp. 12–13), Table 3 (pp. 33–36), only the modern CO5 rows.
Tables 6F/6G give marks for the *parent topics*, not for 18b, 18c and 19b.

Row numbers are local checklist positions, not official competency codes.
Pages may be in the earlier format or the tabbed exam format
(scripts/modern_exam/build.py); both must carry the same objectives and marks.
"""
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'Pages' / 'modern-pathology'

# Term I: (subtopic letter, objective anchor, priority) within each parent topic, in source order.
TERM1 = {
    9: [('a', 'foundations', 'MK'), ('a', 'responses', 'MK'), ('a', 'causes', 'MK'),
        ('a', 'mechanisms', 'MK'), ('a', 'morphology', 'MK'), ('a', 'swelling-fat', 'MK'),
        ('a', 'necrosis', 'MK'), ('a', 'gangrene', 'MK'), ('a', 'apoptosis', 'MK'),
        ('b', 'adaptations', 'MK'), ('a', 'free-radicals', 'DK')],
    10: [('a', 'signs', 'MK'), ('a', 'events', 'MK'), ('b', 'regulation', 'DK'),
         ('a', 'patterns', 'MK'), ('b', 'mediators', 'NK'), ('c', 'chronic', 'MK'),
         ('c', 'tuberculosis', 'MK'), ('d', 'healing', 'DK')],
    11: [('a', 'blood-flow', 'MK'), ('b', 'categories', 'MK'), ('b', 'fluid-shifts', 'MK'),
         ('b', 'fluids', 'MK'), ('b', 'cirrhosis', 'NK'), ('b', 'cardiac', 'DK'),
         ('b', 'renal', 'DK'), ('c', 'thrombus', 'MK'), ('c', 'arterial-venous', 'MK'),
         ('c', 'fate', 'MK'), ('c', 'emboli', 'MK'), ('c', 'pulmonary', 'MK'),
         ('d', 'shock-types', 'MK'), ('d', 'shock-organs', 'DK')],
    12: [('a', 'hypersensitivity', 'MK'), ('b', 'tolerance', 'MK'), ('b', 'lupus', 'NK'),
         ('b', 'rheumatoid', 'DK'), ('c', 'immune-defects', 'NK')],
    13: [('a', 'naming', 'MK'), ('b', 'features', 'MK'), ('c', 'behaviour', 'MK'),
         ('d', 'grade-stage', 'DK'), ('e', 'cancer-causes', 'NK')],
}
TERM1_MARKS = {9: 10, 10: 5, 11: 5, 12: 5, 13: 5}

# Terms II and III: chapter -> (row position in the whole topic, anchor, priority)
LATER = {
    '14b': [(1, 'dysentery', 'MK'), (2, 'ibd', 'MK'), (3, 'crohn-colitis', 'DK'),
            (18, 'gastritis', 'MK'), (19, 'stress-mucosal-disease', 'MK'),
            (20, 'chronic-gastritis', 'MK'), (21, 'gastritis-patterns', 'DK'),
            (22, 'peptic-ulcer', 'MK'), (23, 'gastric-duodenal', 'MK'), (24, 'enteric-fever', 'MK')],
    '15b': [(10, 'viral-hepatitis', 'MK'), (11, 'hepatitis-syndromes', 'MK'),
            (12, 'cirrhosis', 'MK'), (13, 'alcohol-cirrhosis', 'MK'),
            (14, 'jaundice', 'MK'), (15, 'jaundice-patterns', 'MK'),
            (16, 'cholecystitis', 'MK'), (17, 'pancreatitis', 'MK'), (18, 'diabetes', 'MK')],
    '16b': [(12, 'glomerulonephritis', 'MK'), (13, 'renal-failure', 'MK'), (14, 'urolithiasis', 'MK')],
    '18b': [(6, 'ischaemic-heart-disease', 'MK'), (7, 'angina', 'MK'),
            (8, 'infarct-morphology', 'MK'), (9, 'infarct-diagnosis', 'MK'),
            (10, 'endocarditis', 'MK'), (11, 'rheumatic-heart-disease', 'DK'),
            (12, 'valve-disease', 'MK'), (13, 'heart-failure', 'MK'), (14, 'pericarditis', 'MK')],
    '18c': [(15, 'hypertension', 'MK'), (16, 'arteriosclerosis', 'MK'),
            (17, 'aneurysm-dissection', 'MK')],
    '19b': [(11, 'chronic-bronchitis', 'MK'), (12, 'emphysema', 'MK'), (13, 'asthma', 'MK'),
            (14, 'bronchiectasis', 'MK'), (15, 'pneumonia', 'MK')],
}
# chapter -> (marks, phrases the marks note must contain)
LATER_MARKS = {
    '14b': (10, ['Shared across 14a and 14b', 'MCQ and LAQ']),
    '15b': (15, ['Shared across 15a and 15b', 'MCQ and LAQ']),
    '16b': (10, ['Shared across 16a and 16b', 'MCQ and SAQ']),
    '18b': (15, ['18a, 18b and 18c', 'full paper', 'MCQ, SAQ and LAQ']),
    '18c': (15, ['18a, 18b and 18c', 'full paper', 'MCQ, SAQ and LAQ']),
    '19b': (15, ['19a and 19b', 'full paper', 'MCQ, SAQ and LAQ']),
}
TERMS = (
    '9a 9b 10a 10b 10c 10d 11a 11b 11c 11d 12a 12b 12c 13a 13b 13c 13d 13e'.split(),
    '14b 15b 16b'.split(),
    '18b 18c 19b'.split(),
)
# Conditions nested under one shared objective must keep their own anchors.
NESTED = [('16b', 'renal-failure', ('nephritic', 'nephrotic')),
          ('18b', 'valve-disease', ('mitral-stenosis', 'mitral-regurgitation', 'aortic-stenosis', 'aortic-regurgitation')),
          ('18c', 'arteriosclerosis', ('atherosclerosis',)),
          ('18c', 'aneurysm-dissection', ('dissection',)),
          ('19b', 'pneumonia', ('bacterial-pneumonia', 'viral-pneumonia'))]
ROMAN = {1: 'I', 2: 'II', 3: 'III'}


def expected_rows(code):
    if code in LATER:
        return [(f'{code[:-1]}.{i}', anchor, rank) for i, anchor, rank in LATER[code]]
    n = int(code[:-1])
    return [(f'{n}.{i}', anchor, rank) for i, (letter, anchor, rank) in enumerate(TERM1[n], 1)
            if code == f'{n}{letter}']


def is_exam(page):
    return page.main.get('data-format') == 'exam'


def rows_of(page):
    if is_exam(page):
        return [(li.abbr['data-row'], li.a['href'][1:], li.abbr.get_text(strip=True))
                for li in page.select('#syllabus li')]
    return [(s['data-row'], s['id'], s['data-priority']) for s in page.select('section[data-row]')]


def resolve(path, href):
    url = urlsplit(href)
    return ((path.parent / unquote(url.path)).resolve() if url.path else path, unquote(url.fragment))


class Pathology(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p: BeautifulSoup(p.read_text(encoding='utf-8'), 'html.parser') for p in FOLDER.rglob('*.html')}
        cls.files = {page.main['data-chapter']: path for path, page in cls.pages.items()}
        cls.order = [code for term in TERMS for code in term]

    def test_chapters_live_in_their_terms(self):
        self.assertEqual(len(self.pages), 24)
        self.assertCountEqual(self.files, self.order)
        for t, codes in enumerate(TERMS, 1):
            for code in codes:
                with self.subTest(code=code):
                    page = self.pages[self.files[code]]
                    self.assertEqual(self.files[code].parent, FOLDER / f'term-{t}')
                    self.assertEqual(page.main['data-topic'], code[:-1])
                    self.assertIn(f'UNIUG-MA · II BUMS · Paper II · Term {ROMAN[t]}', page.select_one('.meta').text)

    def test_every_objective_with_its_priority(self):
        for code, path in self.files.items():
            with self.subTest(code=code):
                page = self.pages[path]
                rows = rows_of(page)
                self.assertCountEqual(rows, expected_rows(code))
                for _, anchor, _ in rows:
                    self.assertIsNotNone(page.find(id=anchor), anchor)
                if not is_exam(page):
                    for section in page.select('section[data-row]'):
                        self.assertEqual(section.select_one('.flag abbr').text, section['data-priority'])
        # Infarction is separately required by Table 2, not an extra rated Table 3 row.
        self.assertIsNotNone(self.pages[self.files['9a']].find(id='infarction'))

    def test_topic_marks(self):
        for code, path in self.files.items():
            with self.subTest(code=code):
                badge, = self.pages[path].select('[data-topic-marks]')
                if code in LATER_MARKS:
                    marks, phrases = LATER_MARKS[code]
                else:
                    marks, phrases = TERM1_MARKS[int(code[:-1])], []
                self.assertEqual(int(badge['data-topic-marks']), marks)
                self.assertEqual(badge.strong.text, f'Topic {code[:-1]}: {marks} marks')
                for text in phrases:
                    self.assertIn(text, badge.get_text())

    def test_nested_conditions_keep_their_anchors(self):
        for code, unit, anchors in NESTED:
            page = self.pages[self.files[code]]
            self.assertIsNotNone(page.find(id=unit))
            for anchor in anchors:
                with self.subTest(condition=anchor):
                    self.assertIsNotNone(page.find(id=anchor))

    def test_exam_pages_map_pager_and_tables(self):
        for code in self.order:
            path = self.files[code]
            page = self.pages[path]
            if not is_exam(page):
                continue
            with self.subTest(code=code):
                own, = page.select('#term-map')
                self.assertEqual([resolve(path, a['href'])[0] for a in own.select('a.chapter-entry')],
                                 [self.files[k] for k in self.order])
                self.assertEqual(page.select_one('header a.tm')['href'], '#term-map')
                i = self.order.index(code)
                for rel, targets in [('prev', self.order[max(0, i - 1):i]), ('next', self.order[i + 1:i + 2])]:
                    self.assertEqual([resolve(path, a['href'])[0] for a in page.select(f'.pager a[rel={rel}]')],
                                     [self.files[k] for k in targets])
                for table in page.select('main table'):
                    self.assertTrue(table.caption.get_text(strip=True))
                    labels = [th.text for th in table.select('thead th')]
                    for tr in table.select('tbody tr'):
                        self.assertEqual([td['data-label'] for td in tr.select('td')], labels)

    def test_links_ids_and_home(self):
        for path, page in self.pages.items():
            with self.subTest(page=path.name):
                ids = [n['id'] for n in page.select('[id]')]
                self.assertEqual(len(set(ids)), len(ids))
                for node in page.select('[aria-labelledby]'):
                    for ref in node['aria-labelledby'].split():
                        self.assertIn(ref, ids)
                for a in page.select('a[href], use[href]'):
                    href = a['href']
                    if href.startswith(('http:', 'https:', 'mailto:', 'data:')):
                        continue
                    dest, anchor = resolve(path, href)
                    self.assertTrue(dest.exists(), href)
                    if anchor and dest in self.pages:
                        self.assertIsNotNone(self.pages[dest].find(id=anchor), href)
        home_path = ROOT / 'index.html'
        home = BeautifulSoup(home_path.read_text(encoding='utf-8'), 'html.parser')
        linked = set()
        for a in home.select('a[href^="Pages/modern-pathology/"]'):
            dest, anchor = resolve(home_path, a['href'])
            self.assertIn(dest, self.pages, a['href'])
            if anchor:
                self.assertIsNotNone(self.pages[dest].find(id=anchor), a['href'])
            linked.add(dest)
        self.assertEqual(linked, set(self.pages))
        for sid, codes in [('modern-pathology', TERMS[0]), ('modern-pathology-term-2', TERMS[1]),
                           ('modern-pathology-term-3', TERMS[2])]:
            section = home.select_one(f'#{sid}[lang=en][dir=ltr]')
            cards = [resolve(home_path, a['href'])[0] for a in section.select('a.card')]
            self.assertEqual(cards, [self.files[c] for c in codes])
            self.assertEqual(resolve(home_path, section.select_one('.term-intro a')['href']),
                             (self.files[codes[0]], 'term-map'))


if __name__ == '__main__':
    unittest.main()

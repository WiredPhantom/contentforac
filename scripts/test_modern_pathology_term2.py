"""Scope audit for UNIUG-MA Paper II, Term II, modern sections only.

The rows below are ordinal positions in the *whole* topic (including its
classical rows), not official competency codes. Checked against Table 2 on
printed p. 12, Table 3 on pp. 29–33 and the paper blueprint on pp. 49–54.
16a's Zayābīṭus row is classical despite a CO5 tag; Topic 17 repeats 16b's
stone objective. Neither creates another modern chapter or objective.
"""
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'Notes' / 'modern-pathology' / 'term-2'
ROWS = {
    '14b': [(1, 'dysentery', 'MK'), (2, 'ibd', 'MK'), (3, 'crohn-colitis', 'DK'),
            (18, 'gastritis', 'MK'), (19, 'stress-mucosal-disease', 'MK'),
            (20, 'chronic-gastritis', 'MK'), (21, 'gastritis-patterns', 'DK'),
            (22, 'peptic-ulcer', 'MK'), (23, 'gastric-duodenal', 'MK'), (24, 'enteric-fever', 'MK')],
    '15b': [(10, 'viral-hepatitis', 'MK'), (11, 'hepatitis-syndromes', 'MK'),
            (12, 'cirrhosis', 'MK'), (13, 'alcohol-cirrhosis', 'MK'),
            (14, 'jaundice', 'MK'), (15, 'jaundice-patterns', 'MK'),
            (16, 'cholecystitis', 'MK'), (17, 'pancreatitis', 'MK'), (18, 'diabetes', 'MK')],
    '16b': [(12, 'glomerulonephritis', 'MK'), (13, 'renal-failure', 'MK'), (14, 'urolithiasis', 'MK')],
}
WEIGHTS = {'14b': (10, 'MCQ and LAQ'), '15b': (15, 'MCQ and LAQ'), '16b': (10, 'MCQ and SAQ')}


class ModernTermTwo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p.name: BeautifulSoup(p.read_text(encoding='utf8'), 'html.parser')
                     for p in FOLDER.glob('*.html')}
        cls.names = {page.main['data-chapter']: name for name, page in cls.pages.items()}

    def test_sections_priorities_and_marks(self):
        self.assertEqual(set(self.names), set(ROWS))
        self.assertEqual(len(self.pages), 3)
        for code, expected in ROWS.items():
            with self.subTest(chapter=code):
                page = self.pages[self.names[code]]
                topic = code[:-1]
                sections = page.select('section[data-row]')
                self.assertCountEqual([(s['data-row'], s['id'], s['data-priority']) for s in sections],
                                      [(f'{topic}.{i}', anchor, rank) for i, anchor, rank in expected])
                for section in sections:
                    self.assertEqual(section.select_one('.flag abbr').text, section['data-priority'])
                weight, formats = WEIGHTS[code]
                badge, = page.select('[data-topic-marks]')
                self.assertEqual(int(badge['data-topic-marks']), weight)
                self.assertIn(f'Shared across {topic}a and {code}', badge.get_text())
                self.assertIn(formats, badge.get_text())
        # A single MK objective includes both syndromes and renal failure.
        renal = self.pages[self.names['16b']].select_one('#renal-failure')
        for syndrome in ('nephritic', 'nephrotic'):
            self.assertIsNotNone(renal.find(id=syndrome))

    def test_map_is_complete_and_specific(self):
        first = self.names['14b']
        study_map, = self.pages[first].select('#term-map')
        actual = []
        for entry in study_map.select('.map-group li'):
            link = urlsplit(entry.a['href'])
            actual.append((link.path or first, link.fragment, entry.abbr.text))
        self.assertEqual(actual, [(self.names[c], anchor, priority) for c, rows in ROWS.items()
                                  for _, anchor, priority in rows])
        for code in ('15b', '16b'):
            self.assertFalse(self.pages[self.names[code]].select('#term-map'))
        for name, page in self.pages.items():
            link = urlsplit(page.select_one('.map-link')['href'])
            self.assertEqual((link.path or name, link.fragment), (first, 'term-map'))

    def test_reading_order_and_section_destinations(self):
        order = [self.names[c] for c in ROWS]
        for i, name in enumerate(order):
            page = self.pages[name]
            with self.subTest(name=name):
                self.assertEqual([a['href'] for a in page.select('.pager [rel=prev]')], order[max(0, i-1):i])
                self.assertEqual([a['href'] for a in page.select('.pager [rel=next]')], order[i+1:i+2])
                self.assertEqual(len(page.select('.rail [aria-current=page]')), 1)
                for node in page.select('[aria-labelledby]'):
                    for target in node['aria-labelledby'].split():
                        self.assertIsNotNone(page.find(id=target))
                for table in page.select('main table'):
                    headers = [h.get_text(strip=True) for h in table.select('thead th')][1:]
                    self.assertIsNotNone(table.caption)
                    for row in table.select('tbody tr'):
                        self.assertEqual([td['data-label'] for td in row.select('td')], headers)


if __name__ == '__main__':
    unittest.main()

"""Offline audit of the UNIUG-IA Paper I modern theory readers.

Table 2 (printed pp. 39–40) sets the chapter boundaries. Table 3 (pp. 64–70)
sets priorities by objective, not by drug or entire chapter. The suffix of a
row key is its position in that topic, not an official competency number.
Table 6F (p. 98) contains *merged* marks cells; the named Q1–Q3 alternatives
in 6G (pp. 101–105) do not create additional weights.
"""
from collections import Counter
from pathlib import Path
import unittest
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'Pages' / 'modern-pharmacology'
TERMS = (
    '22 23 24 25 26a 26b 26c 26d 27 28a 28b'.split(),
    '29a 29b 29c 29d 29e 29f 29g 29h'.split(),
    '30a 30b 30c 30d 31a 31b 31c 32a 32b 33 34a 34b 34c 34d 34e 34f 34g 34h 34i 34j 34k'.split(),
)
# Ordered, independently transcribed ranks for each full topic.
RANKS = {
    22: 'MK MK MK MK', 23: 'MK MK DK NK', 24: 'MK MK NK', 25: 'MK DK',
    26: 'MK MK', 27: 'MK DK DK', 28: 'MK MK MK',
    29: 'MK MK NK MK MK NK MK NK MK MK MK MK MK MK',
    30: 'DK MK MK MK', 31: 'MK MK', 32: 'MK MK NK', 33: 'MK MK DK', 34: 'MK MK MK MK',
}
# Some rows cover several drug classes; some headings have no matching row.
ROWS = {
    '28a': '28.1 28.2', '28b': '28.3', '29a': '29.1 29.2 29.3', '29b': '',
    '29c': '29.4 29.5 29.6', '29d': '29.7 29.8', '29e': '29.12', '29f': '29.13 29.14',
    '29g': '29.9 29.10', '29h': '29.11', '30a': '30.1', '30b': '30.2', '30c': '30.3',
    '30d': '30.4', '32a': '', '32b': '', '33': '32.1 33.1 32.2 33.2 32.3 33.3',
    '34a': '34.1', '34b': '34.2', **{f'34{k}': '34.3 34.4' for k in 'cdefghijk'},
}


def resolve(page, href):
    dest = urlsplit(href)
    return ((page.parent / dest.path).resolve() if dest.path else page, dest.fragment)


def is_exam(page):
    """Pages rebuilt in the tabbed exam format (scripts/modern_exam/build.py)."""
    return page.main.get('data-format') == 'exam'


def ranks(node):
    return [(a['data-row'], a.get_text(strip=True)) for a in node.select('abbr.rank')]


class Pharmacology(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {path: BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
                     for path in FOLDER.rglob('*.html')}
        cls.files = {page.main['data-chapter']: path for path, page in cls.pages.items()}
        cls.order = [code for term in TERMS for code in term]

    def test_terms_boundaries_home_and_pager(self):
        self.assertEqual(len(self.pages), 40)
        self.assertCountEqual(self.files, self.order)
        home = ROOT / 'index.html'
        section = BeautifulSoup(home.read_text(encoding='utf-8'), 'html.parser').select_one('#modern-pharmacology')
        self.assertEqual(resolve(home, section.select_one('.term-intro a')['href']), (self.files['22'], 'term-map'))
        self.assertEqual([resolve(home, a['href'])[0] for a in section.select('.card')],
                         [self.files[code] for code in self.order])
        for t, codes in enumerate(TERMS, 1):
            for code in codes:
                with self.subTest(code=code):
                    path = self.files[code]
                    page = self.pages[path]
                    self.assertEqual(path.parent, FOLDER / f'term-{t}')
                    self.assertEqual(page.main['data-term'], str(t))
                    self.assertIn('II BUMS · UNIUG-IA · Paper I', page.select_one('.meta').text)
                    i = self.order.index(code)
                    for rel, targets in [('prev', self.order[max(0, i-1):i]), ('next', self.order[i+1:i+2])]:
                        self.assertEqual([resolve(path, a['href'])[0] for a in page.select(f'.pager a[rel={rel}]')],
                                         [self.files[k] for k in targets])

    def test_every_objective_in_its_actual_chapter(self):
        official = {f'{topic}.{i}': rank for topic, ranks_in_topic in RANKS.items()
                    for i, rank in enumerate(ranks_in_topic.split(), 1)}
        seen = {}
        for code, path in self.files.items():
            with self.subTest(code=code):
                topic = int(code[:2])
                expected = (ROWS[code].split() if code in ROWS else
                            [key for key in official if key.startswith(f'{topic}.')])
                page = self.pages[path]
                flags = page.select('#syllabus li') if is_exam(page) else page.select('.unit > .flag')
                body = [pair for flag in flags for pair in ranks(flag)]
                self.assertEqual(body, [(key, official[key]) for key in expected])
                seen.update(body)
        self.assertEqual(seen, official)
        self.assertEqual(Counter(seen.values()), {'MK': 39, 'DK': 6, 'NK': 6})

    def test_marks_are_shared_and_formats_are_specific(self):
        for code, path in self.files.items():
            with self.subTest(code=code):
                topic = int(code[:2])
                group, marks = ('22–25', '10') if topic <= 25 else ('26–33', '10') if topic <= 33 else ('34', '6')
                formats = {22: 'MCQ', 23: 'MCQ and SAQ', 24: 'MCQ and SAQ', 25: 'MCQ, SAQ and LAQ',
                           34: 'MCQ and SAQ'}.get(topic, 'MCQ and LAQ')
                weight, = self.pages[path].select('[data-shared-marks]')
                self.assertEqual((weight['data-mark-group'], weight['data-shared-marks']), (group, marks))
                self.assertEqual(weight.strong.text, f'{marks} marks shared')
                self.assertTrue(weight.span.text.endswith(f'in the full paper · Topic {topic} eligible: {formats}'))

    def test_first_map_links_to_specific_material_with_matching_labels(self):
        first = self.files['22']
        study_map, = self.pages[first].select('#term-map')
        self.assertEqual(len(study_map.select('a.chapter-entry')), 40)
        expected = []  # legacy pages only: units listed on the first page's map
        for code in self.order:
            path = self.files[code]
            page = self.pages[path]
            if is_exam(page):
                # Every exam page carries the full topic list (footer) and links to it from the header.
                own, = page.select('#term-map')
                self.assertEqual([resolve(path, a['href'])[0] for a in own.select('a.chapter-entry')],
                                 [self.files[k] for k in self.order])
                self.assertEqual(page.select_one('header a.tm')['href'], '#term-map')
                for table in page.select('main table'):
                    self.assertTrue(table.caption.get_text(strip=True))
                    labels = [th.text for th in table.select('thead th')]
                    for tr in table.select('tbody tr'):
                        self.assertEqual([td['data-label'] for td in tr.select('td')], labels)
                continue
            self.assertEqual(resolve(path, page.select_one('.map-link')['href']), (first, 'term-map'))
            self.assertEqual(bool(page.select('#term-map')), path == first)
            expected.extend(((path, unit['id']), ranks(unit.select_one('.flag'))) for unit in page.select('section.unit'))
            for table in page.select('main table'):
                self.assertIsNotNone(table.caption)
                labels = [th.text for th in table.select('thead th')][1:]
                for tr in table.select('tbody tr'):
                    self.assertEqual([td['data-label'] for td in tr.select('td')], labels)
        if not is_exam(self.pages[first]):
            listed = [(resolve(first, li.a['href']), ranks(li)) for li in study_map.select('.map-group li')]
            # while a subject is being converted, exam-format pages are checked by their own syllabus box
            listed = [x for x in listed if not is_exam(self.pages[x[0][0]])]
            self.assertEqual(listed, expected)


if __name__ == '__main__':
    unittest.main()

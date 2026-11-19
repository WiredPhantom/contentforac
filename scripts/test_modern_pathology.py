"""Audit the published notes against NCISM UNIUG-MA, Paper II, Term I.

Table 2 (printed p. 11): lettered subtopics. Table 3 (pp. 25–29): priorities,
listed here in source order. Table 6F (p. 49): *whole-topic* marks. Row numbers
are local checklist positions, not official competency codes. No PDF or web
access is required to check the published set.
"""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'Notes' / 'modern-pathology' / 'term-1'
# (subtopic letter, objective anchor, priority) within each parent topic.
OBJECTIVES = {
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
MARKS = {9: 10, 10: 5, 11: 5, 12: 5, 13: 5}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.ids, self.links, self.refs, self.rows, self.map_links = [], [], [], [], []
        self.chapter, self.marks, self.map_depth = None, [], 0
        self.feed(path.read_text(encoding='utf8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        if 'data-chapter' in a:
            self.chapter = a['data-chapter']
        if 'data-topic-marks' in a:
            self.marks.append(int(a['data-topic-marks']))
        if 'data-row' in a:
            self.rows.append((a['data-row'], a['id'], a['data-priority']))
        self.refs.extend(a.get('aria-labelledby', '').split())
        if tag == 'details' and (a.get('id') == 'term-map' or self.map_depth):
            self.map_depth += 1
        if tag in ('a', 'use') and 'href' in a:
            self.links.append(a['href'])
            if self.map_depth and tag == 'a':
                self.map_links.append(a['href'])

    def handle_endtag(self, tag):
        if tag == 'details' and self.map_depth:
            self.map_depth -= 1


def target(path, href):
    url = urlsplit(href)
    return ((path.parent / unquote(url.path)).resolve() if url.path else path, unquote(url.fragment))


class TermOneNotes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p: Page(p) for p in FOLDER.glob('*.html')}
        cls.by_code = {doc.chapter: doc for doc in cls.pages.values()}

    def test_contents_and_weights(self):
        expected = {f'{n}{letter}' for n, rows in OBJECTIVES.items() for letter, _, _ in rows}
        self.assertEqual(set(self.by_code), expected)
        self.assertEqual(len(self.pages), 18)
        for code, page in self.by_code.items():
            with self.subTest(code=code):
                self.assertEqual(page.marks, [MARKS[int(code[:-1])]])

    def test_priority_and_coverage_map(self):
        expected_map = []
        for code, doc in self.by_code.items():
            n = int(code[:-1])
            rows = [(f'{n}.{i}', anchor, rank)
                    for i, (letter, anchor, rank) in enumerate(OBJECTIVES[n], 1)
                    if code == f'{n}{letter}']
            self.assertCountEqual(doc.rows, rows, code)
            expected_map.extend((doc.path, anchor) for _, anchor, _ in rows)
        first = self.by_code['9a']
        # Infarction is separately required by Table 2, not an extra rated Table 3 row.
        expected_map.append((first.path, 'infarction'))
        self.assertCountEqual([target(first.path, h) for h in first.map_links], expected_map)

    def test_navigation(self):
        for path, page in self.pages.items():
            with self.subTest(page=path.name):
                self.assertEqual(len(set(page.ids)), len(page.ids))
                self.assertFalse(set(page.refs) - set(page.ids))
                for href in page.links:
                    dest, anchor = target(path, href)
                    self.assertIn(dest, self.pages, href)
                    if anchor:
                        self.assertIn(anchor, self.pages[dest].ids, href)
        home = Page(ROOT / 'index.html')
        entries = [target(home.path, h)[0] for h in home.links if h.startswith('Notes/modern-pathology/term-1/')]
        # The extra map link legitimately points at the first chapter a second time.
        self.assertEqual(set(entries), set(self.pages))


if __name__ == '__main__':
    unittest.main()

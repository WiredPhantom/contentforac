"""The optional visual index must lead into portable, accessible teaching material."""
import base64
from pathlib import Path
import unittest
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
SUBJECTS = ('modern-bedside', 'modern-pathology', 'modern-pharmacology')
CREDITS = ROOT / 'Pages/modern-visual-credits.html'


def read(path):
    return BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')


def target(origin, link):
    url = urlsplit(link['href'])
    return ((origin.parent / url.path).resolve(), url.fragment)


class ModernVisuals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = read(ROOT / 'index.html')
        cls.figures = {}
        for subject in SUBJECTS:
            for path in (ROOT / 'Pages' / subject).glob('term-*/*.html'):
                page = read(path)
                for figure in page.select('figure.study-plate, figure.study-map'):
                    cls.figures[path, figure['id']] = (page, figure)

    def test_index_and_in_chapter_shortcuts(self):
        links = self.home.select('.visual-index a')
        self.assertCountEqual([target(ROOT / 'index.html', a) for a in links], self.figures.keys())
        for (path, anchor), (page, figure) in self.figures.items():
            with self.subTest(chapter=path.name):
                self.assertIsNotNone(page.select_one(f'.study-jumps a[href="#{anchor}"]'))
                self.assertTrue(figure.find_parent('section', class_='unit') or figure.find_parent('section', class_='panel'))
                self.assertEqual(figure.get('aria-labelledby'), figure.figcaption['id'])
                self.assertTrue(figure.select_one('.atlas-note').get_text(strip=True))
        for subject in SUBJECTS:
            terms = {p.parent.name for p, _ in self.figures if p.parent.parent.name == subject}
            self.assertEqual(terms, {'term-1', 'term-2', 'term-3'})

    def test_plates_have_reading_keys_and_text_equivalents(self):
        photo_targets = set()
        for (path, anchor), (_, figure) in self.figures.items():
            if 'study-plate' not in figure['class']:
                continue
            with self.subTest(chapter=path.name):
                self.assertGreaterEqual(len(figure.select('.plate-key dt')), 2)
                self.assertEqual(len(figure.select('.plate-key dt')), len(figure.select('.plate-key dd')))
                art, = figure.select('.plate-frame > svg, .plate-frame > img')
                if art.name == 'svg':
                    self.assertEqual(art.get('role'), 'img')
                    for tag in ('title', 'desc'):
                        self.assertIn(art.find(tag)['id'], art['aria-labelledby'].split())
                        self.assertTrue(art.find(tag).get_text(strip=True))
                else:
                    photo_targets.add((path, anchor))
                    self.assertTrue(art.get('alt', '').strip())
                    mime, data = art['src'].split(',', 1)
                    signatures = {'data:image/jpeg;base64': b'\xff\xd8\xff',
                                  'data:image/png;base64': b'\x89PNG\r\n\x1a\n'}
                    self.assertIn(mime, signatures)
                    self.assertTrue(base64.b64decode(data, validate=True).startswith(signatures[mime]))
                    self.assertTrue(figure.select_one('.plate-credit').get_text(strip=True))
        self.assertTrue(photo_targets)
        self.assertIsNotNone(self.home.find('a', href=str(CREDITS.relative_to(ROOT))))
        self.assertCountEqual([target(CREDITS, a) for a in read(CREDITS).select('article h2 a')],
                              photo_targets)

    def test_maps_have_a_question_and_distinct_text_branches(self):
        subjects = set()
        for (path, _), (_, figure) in self.figures.items():
            if 'study-map' not in figure['class']:
                continue
            with self.subTest(chapter=path.name):
                subjects.add(path.parent.parent.name)
                self.assertTrue(figure.select_one('.fork-root').get_text(strip=True))
                branches = figure.select('ul.fork-arms > li')
                headings = [b.strong.get_text(strip=True) for b in branches]
                self.assertGreaterEqual(len(branches), 2)
                self.assertEqual(len(set(headings)), len(branches))
                self.assertTrue(all(b.get_text(strip=True) != h for b, h in zip(branches, headings)))
        self.assertEqual(subjects, set(SUBJECTS))


if __name__ == '__main__':
    unittest.main()

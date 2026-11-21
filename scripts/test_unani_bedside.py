"""Offline checks for the Urdu UNIUG-SUI books; these do not replace the English readers."""
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
BOOKS = ROOT / 'Notes' / 'unani-bedside'
DIAGNOSIS, MANAGEMENT = 'sareeriyat', 'usool-e-ilaj'
TERMS = {1: ('T1 T2 T3 T4', 'P1 P2 P3'),
         2: ('T5 T6 T7 T8 T9', 'P4 P5 P6 P7'),
         3: ('T10 T11', 'P8 P9')}


def parse(path):
    return BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')


def target(page, href):
    url = urlsplit(href)
    return (page.parent / unquote(url.path)).resolve() if url.path else page


class UnaniBedside(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p: parse(p) for p in BOOKS.rglob('*.html')}
        cls.lessons = {p: doc for p, doc in cls.pages.items() if p.name != 'index.html'}
        cls.home = ROOT / 'index.html'
        cls.catalogues = {k: BOOKS / k / 'index.html' for k in (DIAGNOSIS, MANAGEMENT)}

    def test_entry_points_and_catalogues(self):
        block = parse(self.home).select_one('#unani-bedside')
        self.assertEqual({target(self.home, a['href']) for a in block.select('a')},
                         {BOOKS / 'index.html', *self.catalogues.values()})
        hub = self.pages[BOOKS / 'index.html']
        self.assertEqual({target(BOOKS / 'index.html', a['href']) for a in hub.select('.volume a')},
                         set(self.catalogues.values()))
        for part, index in self.catalogues.items():
            paths = [target(index, a['href']) for a in self.pages[index].select('.catalog a')]
            self.assertCountEqual(paths, [p for p in self.lessons if p.parent.name == part])
            # A student can work linearly without crossing into the other book.
            for i, p in enumerate(paths):
                for rel, intended in [('prev', paths[max(0, i-1):i]), ('next', paths[i+1:i+2])]:
                    self.assertEqual([target(p, a['href']) for a in self.pages[p].select(f'a[rel={rel}]')],
                                     intended, p.name)

    def test_curriculum_terms_and_separate_treatment_topics(self):
        for term, (theory, practical) in TERMS.items():
            index = self.catalogues[DIAGNOSIS]
            lists = self.pages[index].select(f'#term-{term} .catalog')
            self.assertEqual(len(lists), 2)
            for ul, expected in zip(lists, [theory, practical]):
                mains = [self.pages[target(index, a['href'])].main for a in ul.select('a')]
                self.assertEqual({m['data-term'] for m in mains}, {str(term)})
                self.assertEqual({m['data-topic'] for m in mains}, set(expected.split()))
        index = self.catalogues[MANAGEMENT]
        for section, topic in [('umumi', 'T12'), ('nizami', 'T13')]:
            rows = set()
            for a in self.pages[index].select(f'#{section} .catalog a'):
                main = self.pages[target(index, a['href'])].main
                self.assertEqual((main['data-topic'], main['data-term']), (topic, '3'))
                for unit in main.select('section[data-objectives]'):
                    rows.update(unit['data-objectives'].split())
            # Local ordinals of the 45 Table 3 objectives under each topic, not NCISM codes.
            self.assertEqual(rows, {f'{topic}.{n}' for n in range(1, 46)})

    def test_rtl_offline_readers_and_links(self):
        other_docs = {}
        for p, doc in self.pages.items():
            with self.subTest(p=p.name):
                self.assertEqual((doc.html['lang'], doc.html['dir']), ('ur', 'rtl'))
                self.assertEqual(len(doc.select('h1')), 1)
                self.assertTrue(doc.select_one('meta[name=viewport]'))
                self.assertFalse(doc.select('script[src], iframe, style, base'))
                css, = doc.select('link[rel=stylesheet]')
                self.assertEqual(target(p, css['href']), BOOKS / 'daftar.css')
                ids = [n['id'] for n in doc.select('[id]')]
                self.assertEqual(len(ids), len(set(ids)))
                for a in doc.select('a[href]'):
                    url = urlsplit(a['href'])
                    if url.scheme:
                        self.assertEqual(url.scheme, 'https')  # citations only, no remote dependencies
                        continue
                    dest = target(p, a['href'])
                    self.assertTrue(dest.is_file(), (p, dest))
                    if url.fragment:
                        if dest not in self.pages and dest not in other_docs:
                            other_docs[dest] = parse(dest)
                        self.assertIsNotNone((self.pages.get(dest) or other_docs[dest]).find(id=unquote(url.fragment)),
                                             (p.name, a['href']))
        css_path = BOOKS / 'daftar.css'
        urls = re.findall(r'url\([\'\"]?([^\'\")]+)', css_path.read_text(encoding='utf-8'))
        self.assertTrue(urls)
        for url in urls:
            self.assertFalse(urlsplit(url).scheme or urlsplit(url).netloc)
            self.assertTrue(target(css_path, url).is_file())

    def test_actual_lessons_and_compound_pulse_practice(self):
        for p, doc in self.lessons.items():
            with self.subTest(p=p.name):
                self.assertTrue(doc.select_one('.lead p').get_text(strip=True))
                self.assertTrue(doc.select_one('.case-q').get_text(strip=True))
                self.assertTrue(doc.select_one('details.qa > p').get_text(strip=True))
                self.assertTrue(doc.select_one('.source a[href*="UNIUG-SUI.pdf#page="]'))
                if doc.main['data-topic'].startswith('P'):
                    self.assertTrue(doc.select_one('.record'))
        p6 = [(p, doc) for p, doc in self.lessons.items() if doc.main['data-topic'] == 'P6']
        self.assertTrue(any(doc.select_one('#maqamat') for _, doc in p6))
        compound, = [doc.select_one('#compound') for _, doc in p6 if doc.select_one('#compound')]
        for term in ('ذوالفترہ', 'واقع فی الوسط', 'موجی', 'منشاری'):
            self.assertIn(term, compound.get_text(' ', strip=True))


if __name__ == '__main__':
    unittest.main()

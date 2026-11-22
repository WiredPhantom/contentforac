"""Offline checks for the uploadable Urdu UNIUG-SUI lessons and their optional site indexes."""
from base64 import b64decode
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
        self.assertEqual(len(self.lessons), 42)
        for part, index in self.catalogues.items():
            paths = []
            for row in self.pages[index].select('.catalog li'):
                read, = row.select('a:not([download])')
                save, = row.select('a[download]')
                path = target(index, read['href'])
                paths.append(path)
                self.assertEqual(target(index, save['href']), path)
                self.assertEqual(save['download'], path.name)
            self.assertCountEqual(paths, [p for p in self.lessons if p.parent.name == part])

    def test_curriculum_terms_and_separate_treatment_topics(self):
        for term, (theory, practical) in TERMS.items():
            index = self.catalogues[DIAGNOSIS]
            lists = self.pages[index].select(f'#term-{term} .catalog')
            self.assertEqual(len(lists), 2)
            for ul, expected in zip(lists, [theory, practical]):
                mains = [self.pages[target(index, a['href'])].main for a in ul.select('a:not([download])')]
                self.assertEqual({m['data-term'] for m in mains}, {str(term)})
                self.assertEqual({m['data-topic'] for m in mains}, set(expected.split()))
        index = self.catalogues[MANAGEMENT]
        for section, topic in [('umumi', 'T12'), ('nizami', 'T13')]:
            rows = set()
            for a in self.pages[index].select(f'#{section} .catalog a:not([download])'):
                main = self.pages[target(index, a['href'])].main
                self.assertEqual((main['data-topic'], main['data-term']), (topic, '3'))
                for unit in main.select('section[data-objectives]'):
                    rows.update(unit['data-objectives'].split())
            # Local ordinals of the 45 Table 3 objectives under each topic, not NCISM codes.
            self.assertEqual(rows, {f'{topic}.{n}' for n in range(1, 46)})

    def test_embedded_css_font_and_no_asset_dependencies(self):
        fonts = ROOT / 'Notes' / 'Mahiyatulamraaz-corrected' / 'fonts'
        font = (fonts / 'nastaliq-urdu.woff2').read_bytes()
        license_text = (fonts / 'OFL-Nastaliq.txt').read_text(encoding='utf-8').strip()
        for p, doc in self.pages.items():
            with self.subTest(p=p.name):
                self.assertEqual((doc.html['lang'], doc.html['dir']), ('ur', 'rtl'))
                self.assertEqual(len(doc.select('h1')), 1)
                self.assertTrue(doc.select_one('meta[name=viewport]'))
                self.assertFalse(doc.select('link, script, iframe, object, embed, base, [srcset], [poster], meta[http-equiv]'))
                for tag in doc.select('[src]'):
                    self.assertTrue(tag['src'].startswith('data:'), tag.name)
                style, = doc.select('style')
                css = style.string
                self.assertTrue(license_text in css)
                self.assertFalse('@import' in css.lower())
                urls = re.findall(r'url\(\s*[\'\"]?([^\'\"\s)]+)', css, re.I)
                self.assertEqual(len(urls), 1)
                marker = 'data:font/woff2;base64,'
                self.assertTrue(urls[0].startswith(marker))
                self.assertTrue(b64decode(urls[0][len(marker):], validate=True) == font)

    def test_lessons_link_only_within_the_same_file(self):
        other_docs = {}
        for p, doc in self.pages.items():
            with self.subTest(p=p.name):
                ids = [n['id'] for n in doc.select('[id]')]
                self.assertEqual(len(ids), len(set(ids)))
                for element in doc.select('[href]'):
                    href = element['href']
                    url = urlsplit(href)
                    self.assertFalse(url.scheme or url.netloc, href)
                    if p in self.lessons:
                        self.assertTrue(href.startswith('#') and url.fragment, href)
                    dest = target(p, href)
                    self.assertTrue(dest.is_file(), (p, dest))
                    if url.fragment:
                        if dest not in self.pages and dest not in other_docs:
                            other_docs[dest] = parse(dest)
                        self.assertIsNotNone((self.pages.get(dest) or other_docs[dest]).find(id=unquote(url.fragment)),
                                             (p.name, href))

    def test_actual_lessons_and_compound_pulse_practice(self):
        for p, doc in self.lessons.items():
            with self.subTest(p=p.name):
                self.assertTrue(doc.select_one('.lead p').get_text(strip=True))
                self.assertTrue(doc.select_one('.case-q').get_text(strip=True))
                self.assertTrue(doc.select_one('details.qa > p').get_text(strip=True))
                self.assertIn('دستاویز کا صفحہ', doc.select_one('.source li').get_text())
                if doc.main['data-topic'].startswith('P'):
                    self.assertTrue(doc.select_one('.record'))
        p6 = [(p, doc) for p, doc in self.lessons.items() if doc.main['data-topic'] == 'P6']
        self.assertTrue(any(doc.select_one('#maqamat') for _, doc in p6))
        compound, = [doc.select_one('#compound') for _, doc in p6 if doc.select_one('#compound')]
        for term in ('ذوالفترہ', 'واقع فی الوسط', 'موجی', 'منشاری'):
            self.assertIn(term, compound.get_text(' ', strip=True))


if __name__ == '__main__':
    unittest.main()

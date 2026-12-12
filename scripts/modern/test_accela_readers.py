"""Offline regression checks for the published English chapter readers."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import unittest

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
MICRO = ROOT / 'Pages' / 'microbiology'
PATHOLOGY = ROOT / 'Pages' / 'modern-pathology' / 'term-1'
TERM_TWO = PATHOLOGY.parent / 'term-2'
TERM_THREE = PATHOLOGY.parent / 'term-3'
PHARMA = ROOT / 'Pages' / 'modern-pharmacology'
PHARMA_TERMS = tuple(PHARMA / f'term-{n}' for n in (1, 2, 3))
BEDSIDE_TERMS = tuple(ROOT / 'Pages' / 'modern-bedside' / f'term-{n}' for n in (1, 2, 3))


def read(path):
    return BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')


class AccelaReaders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = read(ROOT / 'index.html')
        folders = (MICRO, PATHOLOGY, TERM_TWO, TERM_THREE, *PHARMA_TERMS, *BEDSIDE_TERMS)
        cls.pages = {p: read(p) for folder in folders for p in folder.glob('*.html')}

    def test_chapter_entries(self):
        self.assertEqual(sum(p.parent == MICRO for p in self.pages), 5)
        self.assertEqual(sum(p.parent == PATHOLOGY for p in self.pages), 18)
        self.assertEqual(sum(p.parent == TERM_TWO for p in self.pages), 3)
        self.assertEqual(sum(p.parent == TERM_THREE for p in self.pages), 3)
        self.assertEqual([sum(p.parent == term for p in self.pages) for term in PHARMA_TERMS], [11, 8, 21])
        self.assertEqual([sum(p.parent == term for p in self.pages) for term in BEDSIDE_TERMS], [27, 19, 16])
        links = self.home.select('#microbiology a, #modern-pathology a, #modern-pathology-term-2 a, '
                                 '#modern-pathology-term-3 a, #modern-pharmacology a, #modern-bedside a')
        self.assertEqual({ROOT / urlsplit(a['href']).path for a in links}, set(self.pages))

    def test_standalone_navigation(self):
        for path, page in self.pages.items():
            with self.subTest(chapter=path.name):
                self.assertFalse(page.select('script[src], link[rel=stylesheet], img[src^=http], iframe'))
                ids = [tag['id'] for tag in page.select('[id]')]
                self.assertEqual(len(ids), len(set(ids)))
                for a in page.select('a[href], use[href]'):
                    link = urlsplit(a['href'])
                    self.assertFalse(link.scheme or link.netloc, a['href'])
                    dest = (path.parent / unquote(link.path)).resolve() if link.path else path
                    self.assertIn(dest, self.pages, a['href'])
                    if link.fragment:
                        self.assertIsNotNone(self.pages[dest].find(id=unquote(link.fragment)), a['href'])

    def test_brand_and_footer(self):
        for path, page in {ROOT / 'index.html': self.home, **self.pages}.items():
            with self.subTest(page=path.name):
                self.assertEqual(page.select_one('header .brand, header .home-wordmark').get_text(strip=True), 'accela')
                self.assertEqual(len(page.select('footer [data-current-year]')), 1)
                self.assertIn('©', page.footer.get_text())
                self.assertIn('accela', page.footer.get_text())
                self.assertNotIn('syllabus reference', page.get_text(' ', strip=True).lower())

    def test_lesson_features(self):
        case_titles = set()
        for path, page in self.pages.items():
            with self.subTest(chapter=path.name):
                figure = page.select_one('figure#visual-guide')
                self.assertTrue(figure.figcaption.get_text(strip=True))
                # The illustrated panels and the mind maps also describe the lesson in text.
                self.assertTrue(figure.select('.sketches small, .branches li, .flow-list li, svg[role="img"] desc'))
                if page.main.get('data-format') == 'exam':
                    self.check_exam_practice(page)
                    continue
                case = page.select_one('section#worked-case')
                self.assertTrue(case.select_one('.case-stem').get_text(strip=True))
                self.assertGreaterEqual(len(case.select('.case-reasoning li')), 2)
                case_titles.add(case.h2.get_text(strip=True))
                self.assertTrue(page.select_one('#recall details .answer').get_text(strip=True))
        legacy = [p for p in self.pages.values() if p.main.get('data-format') != 'exam']
        self.assertEqual(len(case_titles), len(legacy))

    def check_exam_practice(self, page):
        """Tabbed exam pages: four panels, model answers and cases with hidden answers. No MCQs or viva:
        those live as flashcards in Jsons/ (see test_flashcards)."""
        tabs = [b['aria-controls'] for b in page.select('[role=tab]')]
        self.assertEqual(tabs, ['panel-learn', 'panel-answer', 'panel-cases', 'panel-revise'])
        self.assertTrue(all(page.find(id=t) for t in tabs))
        self.assertTrue(page.select('#panel-answer .q-exam'))
        cases = page.select('#panel-cases article.case')
        self.assertGreaterEqual(len(cases), 3)
        for case in cases:
            self.assertTrue(case.select_one('details.reveal .ans').get_text(strip=True))
        self.assertFalse(page.select('#panel-practice, #quiz, #printlist, #vivalist, #mcq-data, details.viva'))

    def test_flashcards(self):
        """Every exam page has its flashcards: Jsons/<subject>/[term-N/]<page>.json, a list of question/answer."""
        import json
        for path, page in self.pages.items():
            if page.main.get('data-format') != 'exam':
                continue
            rel = path.relative_to(ROOT / 'Pages').with_suffix('.json')
            with self.subTest(flashcards=str(rel)):
                cards = json.loads((ROOT / 'Jsons' / rel).read_text(encoding='utf-8'))
                self.assertIsInstance(cards, list)
                self.assertGreaterEqual(len(cards), 20)
                for card in cards:
                    self.assertEqual(set(card), {'question', 'answer'})
                    self.assertTrue(card['question'].strip() and card['answer'].strip())
                questions = [c['question'] for c in cards]
                self.assertEqual(len(questions), len(set(questions)), 'duplicate question')

    def test_microbiology_priorities_and_profiles(self):
        first = self.pages[MICRO / '5a-classification.html']
        ranks = first.select('#coverage .objective-list > li > abbr')
        self.assertEqual([a.get_text(strip=True) for a in ranks], ['MK', 'MK', 'MK', 'DK', 'MK', 'NK'])
        profiles = first.select('#coverage .organism-links a')
        self.assertEqual(len({a['href'] for a in profiles}), 8)
        for a in profiles:
            link = urlsplit(a['href'])
            page = self.pages[MICRO / link.path]
            profile = page.find(id=link.fragment)
            # exam pages: the profile is a heading followed by its seven-point definition list,
            # and the chapter's syllabus box carries the DK rank of the profile objective
            self.assertEqual(profile.name, 'h3')
            self.assertIn('DK', [r.get_text(strip=True) for r in page.select('#syllabus abbr.rank')])
            self.assertEqual([term.get_text(strip=True) for term in profile.find_next('dl').select('dt')], [
                'Morphology', 'Sensitivity', 'Antigenic structure', 'Enzymes / toxins',
                'Pathogenesis', 'Clinical presentation', 'Laboratory diagnosis',
            ])
        # all five chapters use the exam format; the Topic 5 study map is only on 5a
        micro = {p: page for p, page in self.pages.items() if p.parent == MICRO}
        self.assertTrue(all(page.main.get('data-format') == 'exam' for page in micro.values()))
        self.assertEqual([p.name for p, page in sorted(micro.items()) if page.select('#coverage')], ['5a-classification.html'])
        for path, page in micro.items():
            with self.subTest(chapter=path.name):
                self.assertIn('Topic 5: 15 marks', page.select_one('#syllabus .marks-line').get_text(' ', strip=True))
                self.assertTrue(page.select('#syllabus a.map-link[href$="#coverage"]'))


if __name__ == '__main__':
    unittest.main()

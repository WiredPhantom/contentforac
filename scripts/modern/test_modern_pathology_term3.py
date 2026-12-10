"""Offline scope audit: NCISM II BUMS UNIUG-MA, Paper II, Term III theory.

The three modern subdivisions come from Table 2 (printed pp. 12–13).
Row numbers below are ordinal positions within each complete parent topic in
Table 3 (pp. 33–36), not official competency codes. Only the modern CO5 rows
are included. Tables 6F/6G give assessment information for the *parent topics*,
not three independent weights for 18b, 18c and 19b.
"""
from pathlib import Path
import unittest
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'Pages' / 'modern-pathology' / 'term-3'
FILES = {
    '18b': '18b-heart-disease.html',
    '18c': '18c-vascular-disease.html',
    '19b': '19b-respiratory-disease.html',
}
# Source order (the vascular reader teaches arterial structure first).
ROWS = {
    '18b': [(6, 'ischaemic-heart-disease', 'MK'), (7, 'angina', 'MK'),
            (8, 'infarct-morphology', 'MK'), (9, 'infarct-diagnosis', 'MK'),
            (10, 'endocarditis', 'MK'), (11, 'rheumatic-heart-disease', 'DK'),
            (12, 'valve-disease', 'MK'), (13, 'heart-failure', 'MK'), (14, 'pericarditis', 'MK')],
    '18c': [(15, 'hypertension', 'MK'), (16, 'arteriosclerosis', 'MK'),
            (17, 'aneurysm-dissection', 'MK')],
    '19b': [(11, 'chronic-bronchitis', 'MK'), (12, 'emphysema', 'MK'), (13, 'asthma', 'MK'),
            (14, 'bronchiectasis', 'MK'), (15, 'pneumonia', 'MK')],
}
SHARED = {'18': '18a, 18b and 18c', '19': '19a and 19b'}


def destination(current, link):
    href = urlsplit(link['href'])
    return href.path or current, href.fragment


class ModernTermThree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {path.name: BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
                     for path in FOLDER.glob('*.html')}

    def test_sections_and_objective_specific_priorities(self):
        self.assertEqual(set(self.pages), set(FILES.values()))
        for code, rows in ROWS.items():
            with self.subTest(chapter=code):
                page = self.pages[FILES[code]]
                self.assertEqual((page.main['data-chapter'], page.main['data-topic']), (code, code[:-1]))
                self.assertIn('UNIUG-MA · II BUMS · Paper II · Term III', page.select_one('.meta').text)
                self.assertCountEqual([(s['data-row'], s['id'], s['data-priority'], s.select_one('.flag abbr').text)
                                       for s in page.select('section[data-row]')],
                                      [(f'{code[:-1]}.{i}', anchor, rank, rank) for i, anchor, rank in rows])
                priorities = {f'#{anchor}': rank for _, anchor, rank in rows}
                self.assertCountEqual([(li.a['href'], li.abbr.text) for li in page.select('.local li')],
                                      priorities.items())
                revisited = set()
                for quiz in page.select('#recall .quiz'):
                    link = quiz.select_one('.answer-link a')['href']
                    self.assertTrue(quiz.select_one('.answer > p:not(.answer-link)').get_text(strip=True))
                    self.assertTrue(quiz.select_one('.qtype').text.endswith(' · ' + priorities[link]))
                    revisited.add(link)
                self.assertEqual(revisited, set(priorities))

    def test_map_uses_two_parent_weights_and_all_objectives(self):
        first = FILES['18b']
        study_map, = self.pages[first].select('#term-map')
        self.assertEqual(len(study_map.select('.map-group')), 2)
        self.assertIn('not internal term-test weights', study_map.get_text())
        self.assertEqual([(*destination(first, item.a), item.abbr.text) for item in study_map.select('.map-group li')],
                         [(FILES[code], anchor, rank) for code, rows in ROWS.items() for _, anchor, rank in rows])
        for code, name in FILES.items():
            with self.subTest(chapter=code):
                page, topic = self.pages[name], code[:-1]
                self.assertEqual(len(page.select('#term-map')), int(name == first))
                self.assertEqual(destination(name, page.select_one('.map-link')), (first, 'term-map'))
                badge, = page.select('[data-topic-marks]')
                self.assertEqual(badge['data-topic-marks'], '15')
                self.assertEqual(badge.strong.text, f'Topic {topic}: 15 marks')
                for text in (SHARED[topic], 'full paper', 'MCQ, SAQ and LAQ'):
                    self.assertIn(text, badge.get_text())

    def test_conditions_nested_under_shared_objectives_remain_linked(self):
        groups = [('18b', 'valve-disease', ('mitral-stenosis', 'mitral-regurgitation',
                                            'aortic-stenosis', 'aortic-regurgitation')),
                  ('18c', 'arteriosclerosis', ('atherosclerosis',)),
                  ('18c', 'aneurysm-dissection', ('dissection',)),
                  ('19b', 'pneumonia', ('bacterial-pneumonia', 'viral-pneumonia'))]
        for code, unit, anchors in groups:
            page = self.pages[FILES[code]]
            for anchor in anchors:
                with self.subTest(condition=anchor):
                    self.assertIsNotNone(page.select_one(f'#{unit} h3#{anchor}'))
                    self.assertIsNotNone(page.find('a', href=f'#{anchor}'))

    def test_home_map_and_reader_order(self):
        names = list(FILES.values())
        base = FOLDER.relative_to(ROOT).as_posix() + '/'
        home = BeautifulSoup((ROOT / 'index.html').read_text(encoding='utf-8'), 'html.parser')
        section = home.select_one('#modern-pathology-term-3[lang=en][dir=ltr]')
        self.assertEqual([a['href'] for a in section.select('.grid a')], [base + name for name in names])
        self.assertEqual(section.select_one('.term-intro a')['href'], base + names[0] + '#term-map')
        for index, name in enumerate(names):
            with self.subTest(chapter=name):
                page = self.pages[name]
                self.assertEqual([a['href'] for a in page.select('.pager [rel=prev]')], names[max(0, index-1):index])
                self.assertEqual([a['href'] for a in page.select('.pager [rel=next]')], names[index+1:index+2])
                self.assertEqual(page.select_one('.rail [aria-current=page]')['href'], '#notes')
                for node in page.select('[aria-labelledby]'):
                    for ref in node['aria-labelledby'].split():
                        self.assertIsNotNone(page.find(id=ref), ref)
                for table in page.select('main table'):
                    self.assertIsNotNone(table.caption)
                    headers = [th.get_text(strip=True) for th in table.select('thead th')][1:]
                    for row in table.select('tbody tr'):
                        self.assertEqual([td['data-label'] for td in row.select('td')], headers)


if __name__ == '__main__':
    unittest.main()

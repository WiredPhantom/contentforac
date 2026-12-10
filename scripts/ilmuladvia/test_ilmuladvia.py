"""Offline checks for the Urdu Kulliyat readers (not validation of clinical advice)."""
from base64 import b64decode
from functools import lru_cache
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import unittest

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[2]
READERS = ROOT / 'Pages' / 'Ilmuladvia'
HOME = ROOT / 'index.html'
REPORTS = ROOT / 'Reports' / 'Ilmuladvia'


@lru_cache(None)
def read(path):
    return BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')


def reader(stem):
    return read(READERS / (stem + '.html'))


def destination(path, url):
    parts = urlsplit(url)
    target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
    return target, unquote(parts.fragment)


class KulliyatReaders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = sorted(READERS.glob('*.html'))

    def test_grid_reaches_each_reader_once(self):
        cards = read(HOME).select('#ilmuladvia a.card[href]')
        self.assertCountEqual([destination(HOME, a['href'])[0] for a in cards], self.files)
        self.assertIsNotNone(read(HOME).select_one('a[href="#ilmuladvia"]'))
        for path in self.files:
            with self.subTest(reader=path.name):
                soup = read(path)
                self.assertEqual((soup.html.get('lang'), soup.html.get('dir')), ('ur', 'rtl'))
                self.assertIsNone(soup.select_one('a[href="../index.html#ilmuladvia"]'))

    def test_readers_embed_the_licensed_nastaliq_face(self):
        fonts = ROOT / 'Pages' / 'Mahiyatulamraaz' / 'fonts'
        font = (fonts / 'nastaliq-urdu.woff2').read_bytes()
        license_text = (fonts / 'OFL-Nastaliq.txt').read_text(encoding='utf-8').strip()
        for path in self.files:
            with self.subTest(reader=path.name):
                soup = read(path)
                self.assertIsNone(soup.select_one('link[rel~=stylesheet], script[src]'))
                style, = soup.select('head > style#ia-style')
                self.assertTrue(license_text in style.string, 'missing embedded font license')
                styles = '\n'.join(s.string or '' for s in soup.select('style'))
                self.assertIsNone(re.search(r'''@import\b|url\(\s*['"]?(?:https?:|//)''', styles, re.I))
                faces = re.findall(r'@font-face\s*\{([^}]+)\}', styles, re.I)
                self.assertEqual(len(faces), 1)
                face, = faces
                self.assertTrue("font-family: 'Noto Nastaliq Urdu'" in face and 'font-weight: 400 700;' in face)
                # The first source must be the actual font, not local() or a relative URL.
                src = re.search(r"src:\s*url\('data:font/woff2;base64,([^']+)'\)\s*format\('woff2'\)", face)
                self.assertIsNotNone(src, 'missing embedded primary source')
                self.assertTrue(b64decode(src[1], validate=True) == font, 'wrong embedded font')

    def test_local_destinations_and_ids(self):
        for path in [*self.files, *REPORTS.glob('*.html')]:
            soup = read(path)
            ids = [tag['id'] for tag in soup.select('[id]')]
            self.assertEqual(len(ids), len(set(ids)), path.name)
            urls = (tag[attr] for attr in ('href', 'src') for tag in soup.select(f'[{attr}]'))
            for href in urls:
                parts = urlsplit(href)
                # Only the separate audit reports link out to archived evidence.
                if path.parent == REPORTS and parts.scheme in {'http', 'https'}:
                    continue
                with self.subTest(source=path.name, href=href):
                    self.assertFalse(parts.scheme or parts.netloc, 'Expected a local reference')
                    target, fragment = destination(path, href)
                    self.assertTrue(target.is_file(), target)
                    if target.suffix == '.html' and fragment:
                        self.assertIsNotNone(read(target).find(id=fragment))

    def test_actions_and_tabs(self):
        actions = reader('afaal-kaifiyat')
        counts = {p['id']: len(p.select('.drug-card')) for p in actions.select('[role=tabpanel]')}
        self.assertEqual(counts, {'tab-haar': 29, 'tab-barid': 10, 'tab-ratab': 9,
                                  'tab-yabis': 14, 'tab-surat': 40})
        controls = (ROOT / 'assets' / 'ilmuladvia-tabs.js').read_text(encoding='utf-8').strip()
        for stem in ('afaal-kaifiyat', 'jild-istihala-1', 'amraz-parasites-hararat'):
            soup = reader(stem)
            self.assertEqual(soup.body.select_one('script#ia-tabs').string.strip(), controls)
            tabs = soup.select('[role=tablist] button[role=tab]')
            self.assertEqual(sum(b.get('aria-selected') == 'true' for b in tabs), 1)
            self.assertCountEqual([b['aria-controls'] for b in tabs],
                                  [p['id'] for p in soup.select('[role=tabpanel]')])
            for tab in tabs:
                self.assertEqual(soup.find(id=tab['aria-controls'])['aria-labelledby'], tab['id'])

    def test_systems_map(self):
        links = reader('nizam-asab').select('#systems-map .index-grid a')
        self.assertEqual([a.bdi.get_text(strip=True) for a in links], list('ABCDEFGHIJKLM'))
        self.assertEqual(links[7]['href'], 'ghudud-izam-adalat.html#glands')
        self.assertEqual(links[11]['href'], 'ghudud-izam-adalat.html#bones-muscles')
        self.assertEqual(links[12]['href'], 'jild-istihala-1.html#moderators')
        self.assertEqual(reader('jild-istihala-1').find(id='moderators').find_parent(role='tabpanel')['id'], 'metabolism')

    def test_current_sections_are_separate_from_archived_evidence(self):
        coverage = read(REPORTS / 'syllabus-coverage.html')
        # The audit is pinned to the original 28 readers. Its update box points to actual lessons.
        self.assertIn('f20c95d', coverage.select_one('header').get_text())
        updates = coverage.select_one('#updates')
        required = {
            'taaruf-ilmul-advia', 'abdal-advia', 'makhaz-advia-1', 'تریاقات-سموم-2',
            'tasiraat-advia-1', 'ajza-tarkibi-1', 'PlantSecondaryMetabolites',
            'nizam-asab', 'ghudud-izam-adalat', 'bawl-tanasul-1', 'naak-halq-tanaffus',
            'jild-istihala-1', 'ashkal-advia-1', 'masalik-advia-1',
        }
        self.assertLessEqual(required, {Path(urlsplit(a['href']).path).stem for a in updates.select('a')})
        for stem, ids in [('taaruf-ilmul-advia', ('scope', 'why', 'history')),
                          ('abdal-advia', ('meaning', 'types', 'principles', 'distinctions'))]:
            for section in ids:
                self.assertIsNotNone(reader(stem).select_one(f'main section#{section} h2'))

    def test_each_audit_record_has_evidence_and_a_live_resolution(self):
        path = REPORTS / 'error-review.html'
        records = read(path).select('article.card[id]')
        expected = {f'{prefix}{n:02d}' for prefix, count in
                    [('S', 15), ('F', 30), ('R', 12), ('L', 7), ('H', 4)]
                    for n in range(1, count + 1)}
        self.assertEqual({card['id'] for card in records}, expected)
        for card in records:
            with self.subTest(finding=card['id']):
                status = card.select_one('p.resolution')
                self.assertIsNotNone(status)
                self.assertEqual('pending' in status['class'], card['id'].startswith('H'))
                self.assertTrue(card.select('.evidence a[href*="/blob/f20c95d"]'))
                links = status.select('a[href]')
                self.assertTrue(links)
                for link in links:
                    target, fragment = destination(path, link['href'])
                    self.assertIn(target, self.files)
                    self.assertTrue(fragment)
                    self.assertIsNotNone(read(target).find(id=fragment))

    def test_recall_lists_agree_with_corrected_sections(self):
        stomach = reader('nizam-hazm (1)')
        recap = stomach.find(id='gastric-recap').find_next_sibling('div')
        self.assertEqual(len(recap.select('span')), 8)
        self.assertIn('ہاضم', list(recap.stripped_strings))
        self.assertNotIn('معدلِ صفراء', recap.get_text())
        nervous = reader('nizam-asab')
        self.assertIn('Deliriants', nervous.select_one('tbody').get_text())
        self.assertNotIn('Euphoriants', nervous.body.get_text())
        self.assertNotIn('لفاح، 🌺 افیون', nervous.select_one('tbody').get_text())
        urinary = reader('bawl-tanasul-1')
        self.assertNotIn('Sedatives', urinary.select_one('.quick-table').get_text())
        for block in [urinary.select_one('#reproductive-actions'), urinary.select('.tree')[-1]]:
            self.assertIn('مخرجِ جنین و مشیمہ', block.get_text())
        self.assertIn('Retentive of semen', urinary.select_one('#semen-actions').get_text())
        # A pending source check is not a verified example in a revision chip.
        for stem, names in [('afaal-kaifiyat', ['عتیق']),
                            ('jild-istihala-1', ['گوند مصلح', 'راشنہ'])]:
            chips = [chip.get_text(strip=True) for chip in reader(stem).select('.drug-chip, .tag')]
            self.assertTrue(all(name not in chips for name in names))

    def test_confusable_classifications(self):
        effects = reader('tasiraat-advia-1')
        self.assertIn('متشابہ الاولیٰ', effects.select_one('#t2').get_text())
        self.assertIn('ثالثہ', effects.select_one('#kayfiyat tbody').get_text())
        self.assertEqual(len(reader('ajza-tarkibi-1').select('#primary tbody tr')), 6)
        forms = reader('ashkal-advia-1')
        solid = forms.select_one('.chart-cat.cat-solid').get_text()
        semi = forms.select_one('.chart-cat.cat-semi').get_text()
        liquid = forms.select_one('.chart-cat.cat-liquid').get_text()
        for term in ('مربہ', 'گلقند', 'حلوہ'):
            self.assertIn(term, semi)
            self.assertNotIn(term, solid)
        for term in ('کماد', 'نشوق'):
            self.assertIn(term, solid)
            self.assertNotIn(term, liquid)
        self.assertEqual(len(forms.select('#powder-grades tbody tr')), 5)
        route = reader('masalik-advia-1').find(id='ocular-route').find_parent(class_='route-card')
        self.assertIn('topical ophthalmic', route.get_text())
        self.assertIn('Intraocular', route.get_text())

    def test_poisoning_advice_and_repeated_recaps(self):
        tox = reader('تریاقات-سموم-2')
        self.assertIn('1800 116 117', tox.select_one('#emergency').get_text())
        self.assertIn('قے نہ کرائیں', tox.select_one('#emergency').get_text())
        sources = tox.select_one('#antidotes .ia-source').get_text(' ', strip=True)
        self.assertIn('DailyMed: NARCAN Nasal Spray, §2', sources)
        self.assertIn('FDA: DigiFab, §2.1', sources)
        for stem, obsolete in [('nizam-hazm (1)', 'گرم پانی + نمک طعام'),
                               ('tarkeeb-advia', 'زہریلی دواء کو چکنائی روک لیتی ہے'),
                               ('mizaj-advia-1', 'نتیجہ ہمیشہ موت'),
                               ('nizam-asab', 'فالج میں ڈھیلے عضلات کو کسنے'),
                               ('miqdarekhuraak', 'ہمیشہ جوانوں سے کم')]:
            self.assertNotIn(obsolete, reader(stem).body.get_text(' ', strip=True), stem)


if __name__ == '__main__':
    unittest.main()

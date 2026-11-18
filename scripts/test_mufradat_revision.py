#!/usr/bin/env python3
import json
import unittest
from urllib.parse import unquote
from bs4 import BeautifulSoup
from build_mufradat_revision import ROOT, build_data, SECTIONS, LABELS

class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT/'docs/mufradat/revision-data.json').read_text())
        cls.page = BeautifulSoup((ROOT/'mufradat-revision.html').read_text(), 'html.parser')

    def test_deterministic(self):
        self.assertEqual(self.data, build_data())

    def test_coverage_and_order(self):
        inventory = json.loads((ROOT/'docs/mufradat/medicine-inventory.json').read_text())
        self.assertEqual({m['id'] for m in inventory['medicines']}, {m['id'] for m in self.data['medicines']})
        self.assertEqual(self.data['section_order'], [s[0] for s in SECTIONS])
        self.assertEqual(len(self.data['medicines']), 234)
        self.assertEqual(len(self.page.select('article')), 234)
        flattened = [mid for s in self.data['sections'] for mid in s['medicines']]
        self.assertEqual(flattened, [m['id'] for m in self.data['medicines']])
        self.assertEqual(len(self.data['sections'][0]['introductions']), 3)

    def test_schema_and_source_links(self):
        for m in self.data['medicines']:
            self.assertEqual(set(m['fields']), set(LABELS))
            self.assertTrue((ROOT/m['source']).is_file())
            self.assertLessEqual(len(m['fields']['synonyms']), 3)
            self.assertLessEqual(len(m['fields']['compounds']), 2)
            self.assertEqual(m['fields']['dose'], m['source_blocks']['dose'])
        for a in self.page.select('a[href]'):
            href = unquote(a['href'])
            if not href.startswith('#'):
                self.assertTrue((ROOT/href).exists(), href)

    def test_sensitive_dose_context(self):
        lookup = {m['id']: m for m in self.data['medicines']}
        dose = ' '.join(lookup['First/1۔aakh.html#1']['fields']['dose'])
        self.assertIn('جڑ کی چھال', dose)
        self.assertIn('طبیب کی نگرانی', dose)
        self.assertIn('مصلح کے ساتھ', dose)
        dose = ' '.join(lookup['First/14.biskhapra.html#1']['fields']['dose'])
        for part in ['آب برگ','جڑ','تخم']:
            self.assertIn(part, dose)

    def test_standalone(self):
        self.assertEqual(self.page.html['dir'], 'rtl')
        self.assertFalse(self.page.select('script[src],link[rel=stylesheet]'))
        self.assertEqual(len({a['id'] for a in self.page.select('article')}), 234)

    def test_responsive_study_layout(self):
        self.assertEqual(len(self.page.select('.study-main article')), 234)
        self.assertEqual(len(self.page.select('.workspace > .sidebar')), 1)
        toggle = self.page.select_one('#index-toggle')
        self.assertEqual(toggle['aria-controls'], 'medicine-nav')
        self.assertEqual(toggle['aria-expanded'], 'false')
        self.assertEqual(self.page.select_one('#medicine-nav')['tabindex'], '0')
        self.assertIsNotNone(self.page.select_one('.reading-progress #reading-fill'))
        self.assertIsNotNone(self.page.select_one('#to-top[aria-label]'))
        css = self.page.style.string
        for rule in ['max-width:1150px', 'max-width:850px', 'max-width:600px',
                     'prefers-reduced-motion', 'overflow-y:scroll', 'scrollbar-color']:
            self.assertIn(rule, css)

    def test_field_visual_semantics(self):
        for article in self.page.select('article'):
            self.assertIsNotNone(article.select_one('.field.dose'))
            self.assertIsNotNone(article.select_one('.field.harm'))
        self.assertIsNotNone(self.page.select_one('details.notice > summary'))

    def test_local_nastaliq_font(self):
        font = ROOT/'assets/fonts/NotoNastaliqUrdu-Variable.ttf'
        self.assertEqual(font.read_bytes()[:4], b'\x00\x01\x00\x00')
        self.assertGreater(font.stat().st_size, 600000)
        self.assertTrue((ROOT/'assets/fonts/OFL-NotoNastaliqUrdu.txt').is_file())
        self.assertIn("@font-face", self.page.style.string)
        self.assertIn("assets/fonts/NotoNastaliqUrdu-Variable.ttf", self.page.style.string)
        self.assertIsNotNone(self.page.select_one('link[rel=preload][as=font]'))

    def test_medicine_images(self):
        cards = self.page.select('article')
        self.assertEqual(len(self.page.select('article img')), 234)
        mapping = {m['filename']: m for m in json.loads((ROOT/'docs/mufradat/image-mapping.json').read_text())}
        for card, medicine in zip(cards, self.data['medicines']):
            image = card.select_one('figure.medicine-visual img')
            self.assertEqual(image['src'], '/images/mufradat/' + medicine['image'])
            self.assertEqual(image['loading'], 'lazy')
            self.assertEqual(image['alt'], medicine['name'])
            self.assertTrue((ROOT/image['data-fallback']).is_file())
            self.assertIn('object-fit:contain', self.page.style.string)
            caption = mapping[medicine['image']].get('caption', '')
            if caption:
                self.assertEqual(card.figcaption.get_text(), caption)

    def test_read_only_cards_without_answer_or_detail_buttons(self):
        self.assertFalse(self.page.select('#recall,.reveal,article a,article footer'))
        self.assertNotIn("function reveal", self.page.script.string)
        self.assertNotIn("toggle('recall'", self.page.script.string)
        self.assertEqual(len(self.page.select('article .notes-body')), 234)

if __name__ == '__main__': unittest.main()

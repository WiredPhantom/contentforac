#!/usr/bin/env python3
import json
import unittest
from urllib.parse import unquote
from bs4 import BeautifulSoup
from build_mufradat_revision import ROOT, build_data, SECTIONS, LABELS

REV = ROOT/'Pages/Mufradaat/revision'  # the three revision editions

class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT/'Reports/Mufradaat/revision-data.json').read_text())
        cls.page = BeautifulSoup((REV/'mufradat-revision.html').read_text(), 'html.parser')

    def test_deterministic(self):
        self.assertEqual(self.data, build_data())

    def test_coverage_and_order(self):
        inventory = json.loads((ROOT/'Reports/Mufradaat/medicine-inventory.json').read_text())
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
                self.assertTrue((REV/href).exists(), href)

    def test_sensitive_dose_context(self):
        lookup = {m['id']: m for m in self.data['medicines']}
        dose = ' '.join(lookup['First/1۔aakh.html#1']['fields']['dose'])
        self.assertIn('جڑ کی چھال', dose)
        self.assertIn('طبیب کی نگرانی', dose)
        self.assertIn('مصلح کے ساتھ', dose)
        dose = ' '.join(lookup['First/14.biskhapra.html#1']['fields']['dose'])
        for part in ['آب برگ','جڑ','تخم']:
            self.assertIn(part, dose)

    def medicine(self, number):
        record = self.data['medicines'][number - 1]
        self.assertEqual(record['anchor'], f'medicine-{number:03}')
        return record

    def test_four_columns_are_not_four_doses_for_each_medicine(self):
        # Compare to each INDIVIDUAL lesson panel, not the extraction evidence
        # or a second copy of the four-column table.
        page = BeautifulSoup((ROOT/self.medicine(51)['source']).read_text(), 'html.parser')
        panels = {p.select_one('.drug-name-urdu').get_text(strip=True): p
                  for p in page.select('.drug-section')}
        doses = []
        for n in range(51, 55):
            m = self.medicine(n)
            panel = panels[m['name']]
            summary = {r.select_one('.s-label').get_text(strip=True): r.select_one('.s-val').get_text(strip=True)
                       for r in panel.select('.quick-summary .summary-row')}
            for field, label in [('dose', 'مقدار خوراک'), ('benefit', 'نفع خاص')]:
                self.assertEqual(m['fields'][field], [summary[label]], m['id'])
                self.assertEqual(m['source_blocks'][field], [summary[label]], m['id'])
                visible = self.page.select_one(f'#{m["anchor"]} .{field} dd').get_text()
                self.assertIn(summary[label], visible)
            doses.extend(m['fields']['dose'])
        self.assertEqual(len(set(doses)), 4)
        for n, mizaj in [(52, 'سرد درجہ دوم — خشک درجہ دوم'), (53, 'گرم درجہ دوم — خشک درجہ دوم'),
                         (54, 'سرد درجہ دوم — خشک درجہ سوم')]:
            self.assertEqual(self.medicine(n)['fields']['mizaj'], [mizaj])
        harm = ' '.join(self.medicine(52)['fields']['harm'])
        for qualifier in ('زیادہ مقدار', 'قبض', 'سرد مزاج'):
            self.assertIn(qualifier, harm)
        self.assertIn('زہریلے', self.page.select_one('#medicine-053 .dose .field-note').get_text())

    def test_ranges_forms_and_warnings(self):
        fields = self.medicine(100)['fields']
        self.assertEqual(fields['dose'], ['5–7 ماشہ (سفوف یا جوشاندہ)'])
        self.assertEqual(self.page.select_one('#medicine-100 .dose bdi[dir=ltr]').get_text(), '5–7')
        self.assertIn('ہندی: چھوٹی دودھی', fields['synonyms'])
        self.assertEqual(fields['harm'], ['مفرط مقدار میں: پھیپھڑے، معدہ'])
        self.assertEqual(self.medicine(192)['fields']['dose'], ['۵ سے ۷ ماشہ تک — مربہ ایک عدد'])
        self.assertIn('اندرونی', ' '.join(self.medicine(209)['fields']['dose']))
        self.assertIn('حاملہ', ' '.join(self.medicine(177)['fields']['harm']))
        self.assertIn('احتیاط لازم', ' '.join(self.medicine(226)['fields']['harm']))
        self.assertIn('زہر ہے', self.medicine(234)['fields']['harm'])
        self.assertIn('اس سے زیادہ زہرِ قاتل', self.medicine(205)['fields']['dose'])

    def test_white_sandalwood_conflict_is_not_a_missing_or_guessed_value(self):
        m = self.medicine(137)
        self.assertEqual(m['fields']['substitute'], [])
        self.assertEqual(m['source_blocks']['substitute'], [])
        self.assertNotIn('substitute', m['missing_fields'])
        self.assertEqual(m['field_notes']['substitute']['kind'], 'source-conflict')
        visible = self.page.select_one('#medicine-137 .substitute.held dd').get_text(strip=True)
        self.assertEqual(visible, m['field_notes']['substitute']['text'])
        self.assertIn('تضاد', visible)
        self.assertNotIn('کافور', visible)
        self.assertEqual(self.medicine(138)['fields']['substitute'], ['کافور اور اشنہ'])

    def test_wraps_emphasis_and_label_boundaries(self):
        benefits = {210: 'سرفہ و ضیق النفس', 213: 'مقوی جگر', 215: 'قروح چشم و آشوب چشم',
                    216: 'حابس الدم', 219: 'مدرِ بول', 224: 'حابسِ الدم',
                    225: 'مسکنِ حرارتِ جلد', 234: 'قاتلِ کرمِ شکم',
                    140: 'منقی فضلات دماغ اور قاطع بلغم',
                    141: 'امراض سوداویہ یعنی آتشک اور جذام کے لیے خاص طور پر مفید',
                    142: 'دافع خشونت حلق (گلے کی خرابی دور کرتی ہے) اور مصفی خون'}
        for n, expected in benefits.items():
            self.assertEqual(self.medicine(n)['fields']['benefit'], [expected], n)
        self.assertEqual(self.medicine(195)['fields']['benefit'],
                         ['حابس اسہال (دست روکے)', 'دافع غشیان (غشی دور کرے)'])
        self.assertIn('آنتوں', self.medicine(195)['fields']['harm'][0])
        for n, expected in [(89, 'انیسون · تخم سداب'), (90, 'کاہو'),
                            (176, 'ہلیلہ زرد'), (177, 'جنگلی لہسن / پیاز')]:
            self.assertEqual(self.medicine(n)['fields']['substitute'], [expected])
        for n, phrase in [(143, 'افریقہ کے ڈنڈا تھوہر کا منجمد شیر'), (183, 'ملکی بوٹی، سخت زمین پر اُگتی ہے'),
                          (193, 'یہ سب اقسام میں سب سے قوی اور بہترین ہے۔')]:
            self.assertIn(phrase, ' '.join(self.medicine(n)['fields']['mahiyat']))
        for n, name in [(212, "Jew's Stone"), (225, "Fuller's Earth")]:
            self.assertIn(name, self.medicine(n)['fields']['identity'][0])

    def test_language_labels_including_unchanged_mehndi_transcription(self):
        for n in (23, 25, 26, 29, 106):
            names = self.medicine(n)['fields']['synonyms']
            self.assertEqual(len(names), 3)
            self.assertTrue(all(len(v.split(': ')) == 2 and '|' not in v for v in names))
        self.assertEqual(self.medicine(81)['fields']['synonyms'], ['عربی: حب القلت', 'فارسی: سنگ شکن', 'ہندی: کُلتھی'])
        self.assertIn('ہندی / گجراتی: بڑی الائچی', self.medicine(195)['fields']['synonyms'])
        self.assertEqual(self.medicine(84)['fields']['synonyms'], ['عربی: فاغیہ', 'ہندی: مہندی', 'بنگالی: مہدی'])

    def test_no_footer_or_double_sentence_delimiters_in_cards(self):
        self.assertNotIn('All rights reserved', json.dumps(self.data['medicines'], ensure_ascii=False))
        for field in self.page.select('article .field dd'):
            self.assertNotRegex(field.get_text(), r'۔\s*؛|؛\s*۔|:\s*؛')
        self.assertIn('All rights reserved', (ROOT/self.medicine(209)['source']).read_text())

    def test_active_scientific_list_and_parallel_study_spellings(self):
        page = BeautifulSoup((ROOT/'Pages/Mufradaat/mufradat-scientific-names.html').read_text(), 'html.parser')
        rows = page.select('tr:has(td.sci)')
        self.assertEqual(len(rows), 178)
        text = ' '.join(r.get_text(' ', strip=True) for r in rows)
        for name in ['Ipomoea turpethum', 'Plumbago zeylanica', 'Nees', 'Sterculiaceae',
                     'C. tamala (Buch.-Ham.) T.Nees & C.H.Eberm.', 'Hibiscus rosa-sinensis', 'Ziziphus vulgaris Lam.']:
            self.assertIn(name, text)
        for name in ['Ipomea turpethum', 'Plumbago zeylanicum', 'Streculia', 'Ness & Ebern', 'sodum chloride']:
            self.assertNotIn(name, text)
        # The same epithet belongs to other genera; this was not a global replacement.
        self.assertIn('zeylanicum', self.medicine(96)['fields']['identity'][0])
        q = ROOT/'Jsons/Mufradaat'
        self.assertIn('Fumaric acid', (q/'Third/3f.json').read_text())
        self.assertIn('منضج سودا', (q/'First/1i.json').read_text())
        self.assertIn('تضاد', (q/'Third/3h.json').read_text())

    def test_alternate_editions_do_not_publish_stale_fields(self):
        for name, size in [('n.html', ('640', '400')), ('n2.html', ('1024', '1024'))]:
            variant = BeautifulSoup((REV/name).read_text(), 'html.parser')
            self.assertEqual(variant.select_one('#Initial'), self.page.select_one('#Initial'))
            self.assertEqual(variant.select('article .notes-body'), self.page.select('article .notes-body'))
            self.assertTrue(all((i['width'], i['height']) == size for i in variant.select('article img')))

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
        mapping = {m['filename']: m for m in json.loads((ROOT/'Reports/Mufradaat/image-mapping.json').read_text())}
        for card, medicine in zip(cards, self.data['medicines']):
            image = card.select_one('figure.medicine-visual img')
            self.assertEqual(image['src'], '/images/mufradat/' + medicine['image'])
            self.assertEqual(image['loading'], 'lazy')
            self.assertEqual(image['alt'], medicine['name'])
            self.assertTrue((REV/image['data-fallback']).is_file())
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

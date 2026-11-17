#!/usr/bin/env python3
"""Regression checks for the final-pass mapping, captions and generated reports."""
import json
import unittest
from collections import Counter
from pathlib import Path
from bs4 import BeautifulSoup
from mufradat_images import main as validate

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs/mufradat'


class MufradatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.images = json.loads((DOCS / 'image-mapping.json').read_text())
        cls.inventory = json.loads((DOCS / 'medicine-inventory.json').read_text())

    def test_manifest_and_caption_validation(self):
        validate()

    def test_decision_counts_and_consistency(self):
        self.assertEqual(len(self.images), 190)
        self.assertEqual(len(self.inventory['files']), 78)
        self.assertEqual(len(self.inventory['medicines']), 234)
        self.assertEqual(Counter(i['review_decision'] for i in self.images), {
            'approved_illustration': 120, 'usable_unassigned': 1, 'excluded_final': 69,
        })
        medicines = {m['id']: m for m in self.inventory['medicines']}
        for image in self.images:
            for target in image['candidates']:
                self.assertEqual(medicines[target]['status'], image['status'])
                self.assertEqual(medicines[target]['image'], image['filename'])
            if int(image['filename'][:3]) >= 172:
                self.assertEqual(image['status'], 'excluded')
            if image['review_decision'] == 'usable_unassigned':
                self.assertEqual(image['candidates'], [])

    def test_report_covers_every_asset(self):
        review = BeautifulSoup((DOCS / 'review.html').read_text(), 'html.parser')
        articles = review.select('article[data-decision]')
        self.assertEqual(len(articles), 190)
        self.assertEqual(Counter(a['data-decision'] for a in articles),
                         Counter(i['review_decision'] for i in self.images))
        for a in articles:
            self.assertTrue((DOCS / a.img['src']).is_file())

    def test_note_captions_follow_manifest_without_ai_labels(self):
        total = 0
        images = {i['filename']: i for i in self.images}
        for file in self.inventory['files']:
            soup = BeautifulSoup((ROOT / file['file']).read_text(), 'html.parser')
            expected_captions = 0
            for img in soup.select('img[src^="/images/mufradat/"]'):
                total += 1
                image = images[img['src'].rsplit('/', 1)[1]]
                self.assertEqual(image['status'], 'matched')
                caption = image.get('caption')
                following = img.find_next_sibling()
                managed = following is not None and following.get('data-mufradat-image-caption') == image['filename']
                if caption:
                    expected_captions += 1
                    self.assertTrue(managed)
                    self.assertEqual(following.get_text(), caption)
                    self.assertNotIn('AI', caption)
                else:
                    self.assertFalse(managed)
            self.assertEqual(len(soup.select('[data-mufradat-image-caption]')), expected_captions)
        self.assertEqual(total, 120)


if __name__ == '__main__':
    unittest.main()

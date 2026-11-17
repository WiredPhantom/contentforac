#!/usr/bin/env python3
"""Regression checks for the final-pass mapping, captions and generated reports."""
import json
import unittest
from collections import Counter
from pathlib import Path
from bs4 import BeautifulSoup
from mufradat_images import main as validate
from mufradat_coverage import build_coverage
from urllib.parse import unquote, urlsplit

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
        self.assertEqual(len(self.images), 237)
        self.assertEqual(len(self.inventory['files']), 78)
        self.assertEqual(len(self.inventory['medicines']), 234)
        self.assertEqual(Counter(i['review_decision'] for i in self.images), {
            'approved_illustration': 234, 'usable_unassigned': 3,
        })
        medicines = {m['id']: m for m in self.inventory['medicines']}
        for image in self.images:
            for target in image['candidates']:
                self.assertEqual(medicines[target]['status'], image['status'])
                self.assertEqual(medicines[target]['image'], image['filename'])
            if 172 <= int(image['filename'][:3]) <= 190:
                self.assertEqual(image['status'], 'matched')
                self.assertFalse(image['identity_verified'])
                self.assertTrue(image['acceptance_basis'])
            if image['review_decision'] == 'usable_unassigned':
                self.assertEqual(image['candidates'], [])

    def test_new_generated_batch_is_registered_and_assigned_once(self):
        new = [i for i in self.images if 191 <= int(i['filename'][:3]) <= 237]
        self.assertEqual({i['filename'] for i in new}, {f'{n}.jpg' for n in range(191, 238)})
        self.assertEqual(len({i['candidates'][0] for i in new}), 47)
        self.assertTrue(all(len(i['candidates']) == 1 and i['status'] == 'matched' for i in new))
        self.assertTrue(all(i['identity_verified'] is False and i['generation_subject'] for i in new))
        actual = {p.name for p in (ROOT / 'attached_assets/advia_images').glob('*.jpg')}
        self.assertEqual(actual, {i['filename'] for i in self.images})
        report = build_coverage(self.images, self.inventory)
        reserved = {g['solution']['proposed_filename'] for g in report['missing_medicines']}
        self.assertEqual(reserved, set())

    def test_all_medicine_files_have_images_and_report_shows_completion(self):
        medicine_files = [f for f in self.inventory['files'] if f['kind'] == 'medicine_notes']
        self.assertEqual(len(medicine_files), 75)
        for file in medicine_files:
            soup = BeautifulSoup((ROOT / file['file']).read_text(), 'html.parser')
            self.assertTrue(soup.select('img[src^="/images/mufradat/"]'), file['file'])
        self.assertTrue(all(m['image'] and m['status'] == 'matched' for m in self.inventory['medicines']))
        review = BeautifulSoup((DOCS / 'review.html').read_text(), 'html.parser')
        self.assertIn('All 234', review.select_one('#coverage-complete').get_text())
        self.assertIn('None', review.select_one('#missing-medicines').get_text())

    def test_user_acceptance_preserves_uncertainty_and_unassigned_assets(self):
        accepted = [i for i in self.images if i.get('acceptance_basis')]
        self.assertEqual(len(accepted), 69)
        self.assertEqual(sum(bool(i['candidates']) for i in accepted), 67)
        self.assertTrue(all(i['identity_verified'] is False and i['pre_acceptance_reason'] for i in accepted))
        unused = {i['filename'] for i in self.images if not i['candidates']}
        self.assertEqual(unused, {'142.jpg', '143.jpg', '144.jpg'})
        self.assertTrue(all(not i.get('caption') for i in accepted))

    def test_report_covers_every_asset(self):
        review = BeautifulSoup((DOCS / 'review.html').read_text(), 'html.parser')
        articles = review.select('article[data-decision]')
        self.assertEqual(len(articles), 237)
        self.assertEqual(Counter(a['data-decision'] for a in articles),
                         Counter(i['review_decision'] for i in self.images))
        for a in articles:
            self.assertTrue((DOCS / a.img['src']).is_file())

    def test_coverage_matches_actual_notes_and_complete_gap_lists(self):
        report = build_coverage(self.images, self.inventory)
        saved = json.loads((DOCS / 'coverage-plan.json').read_text())
        self.assertEqual(report, saved)
        self.assertEqual(report['validation_issues'], [])
        self.assertEqual(report['summary'], {
            'medicine_headings': 234, 'with_inserted_image': 234,
            'without_inserted_image': 0, 'missing_with_excluded_candidate': 0,
            'missing_without_candidate': 0, 'approved_but_missing': 0,
            'image_assets': 237, 'connected_assets': 234, 'unconnected_assets': 3,
        })
        all_ids = {m['id'] for m in self.inventory['medicines']}
        missing = {m['medicine_id'] for m in report['missing_medicines']}
        connected = {m['medicine_id'] for m in report['connected']}
        self.assertEqual(missing | connected, all_ids)
        self.assertFalse(missing & connected)
        for gap in report['missing_medicines']:
            self.assertTrue(gap['solution']['action'])
            self.assertTrue(gap['solution']['target_as_written'])
            self.assertTrue(gap['solution']['proposed_filename'].endswith('.jpg'))
        reserved = [g['solution']['proposed_filename'] for g in report['missing_medicines'] if not g['candidate']]
        self.assertEqual(len(set(reserved)), 0)
        self.assertFalse(set(reserved) & {i['filename'] for i in self.images})
        for row in report['unconnected_images']:
            self.assertTrue(row['solutions'])
        self.assertIn('143.jpg', {i['filename'] for i in report['unconnected_images']})

    def test_coverage_html_tables_links_and_solution_rows(self):
        soup = BeautifulSoup((DOCS / 'review.html').read_text(), 'html.parser')
        missing = soup.select('#missing-medicines tr[data-gap="medicine"]')
        unused = soup.select('#unconnected-images tr[data-gap="image"]')
        self.assertEqual(len(missing), 0)
        self.assertEqual(len(unused), 3)
        self.assertTrue(soup.select_one('#resolution-plan'))
        ids = [element['id'] for element in soup.select('[id]')]
        self.assertEqual(len(ids), len(set(ids)))
        for a in soup.select('a[href]'):
            href = a['href']
            if href.startswith('#'):
                self.assertIn(href[1:], ids)
            elif not urlsplit(href).scheme:
                self.assertTrue((DOCS / unquote(href)).is_file(), href)
        for row in missing + unused:
            self.assertTrue(row.select_one('td:last-child strong'))

    def test_coverage_detects_unapproved_actual_image_not_just_manifest(self):
        # Keep the HTML as-is but mark a currently inserted image excluded.
        # A manifest-only report would miss the inconsistent actual insertion.
        images = [dict(i) for i in self.images]
        image = next(i for i in images if i['filename'] == '001.jpg')
        image['status'] = 'excluded'
        report = build_coverage(images, self.inventory)
        self.assertTrue(any('Unapproved or mismatched' in issue for issue in report['validation_issues']))
        self.assertNotIn('001.jpg', {i['filename'] for i in report['unconnected_images']})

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
        self.assertEqual(total, 234)


if __name__ == '__main__':
    unittest.main()

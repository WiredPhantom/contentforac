#!/usr/bin/env python3
"""Apply or check reviewed image mappings without reserializing the note HTML.

Requires: pip install beautifulsoup4
Run from any directory. Default checks; --apply inserts only status=matched.
The mapping is a human/visual review artifact, not an inferred filename sequence.
"""
import argparse
import html
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup
from mufradat_headings import medicine_headings

ROOT = Path(__file__).resolve().parents[1]
STYLE = 'max-width:100%; border-radius:8px;'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    inventory = json.loads((ROOT / 'docs/mufradat/medicine-inventory.json').read_text())
    mapping = json.loads((ROOT / 'docs/mufradat/image-mapping.json').read_text())
    filenames = [x['filename'] for x in mapping]
    assert len(filenames) == len(set(filenames)), 'Duplicate image filenames in mapping'
    assert all(re.fullmatch(r'\d{3}\.jpg', name) for name in filenames)
    assets = {p.name for p in (ROOT / 'attached_assets/advia_images').glob('*.jpg')}
    assert set(filenames) == assets, 'Mapping and source JPG assets differ'
    by_id = {m['id']: m for m in inventory['medicines']}
    expected = {}
    for image in mapping:
        assert (ROOT / 'attached_assets/advia_images' / image['filename']).is_file()
        assert image['reason'], image
        assert image['status'] in ('matched', 'needs_confirmation', 'excluded')
        for medicine_id in image['candidates']:
            medicine = by_id[medicine_id]
            assert medicine['image'] == image['filename']
            if image['status'] == 'matched':
                expected.setdefault(medicine['file'], []).append((medicine, image))
    inserted = checked = captioned = 0
    for file in inventory['files']:
        path = ROOT / file['file']
        source = path.read_text()
        soup = BeautifulSoup(source, 'html.parser')
        heads = medicine_headings(soup, path) if file['kind'] == 'medicine_notes' else []
        additions = []
        for medicine, image in expected.get(file['file'], []):
            head = heads[medicine['heading_index'] - 1]
            assert head.get_text(' ', strip=True) == medicine['heading']
            src = '/images/mufradat/' + image['filename']
            caption = image.get('caption')
            caption_tag = (f'\n<p data-mufradat-image-caption="{image["filename"]}" '
                           f'style="font:0.8rem/1.5 sans-serif; color:#666;" dir="ltr">'
                           f'{html.escape(caption)}</p>') if caption else ''
            existing = soup.find_all('img', src=src)
            if existing:
                assert len(existing) == 1
                img = existing[0]
                assert head.find_next_sibling() is img, (path, medicine['heading'])
                assert img.get('alt') == medicine['alt'] and img.get('style') == STYLE
                following = img.find_next_sibling()
                managed = following is not None and following.get('data-mufradat-image-caption') == image['filename']
                if managed and (not caption or following.get_text() != caption):
                    assert args.apply, f'Stale caption for {src}'
                    start = sum(map(len, source.splitlines(keepends=True)[:following.sourceline-1])) + following.sourcepos
                    end = source.index('</p>', start) + 4
                    if start and source[start-1] == '\n':
                        start -= 1
                    additions.append((start, end, caption_tag))
                    captioned += 1
                elif caption and not managed:
                    assert args.apply, f'Missing caption for {src}'
                    start = sum(map(len, source.splitlines(keepends=True)[:img.sourceline-1])) + img.sourcepos
                    end = source.index('>', start) + 1
                    additions.append((end, end, caption_tag))
                    captioned += 1
                checked += 1
                continue
            assert args.apply, f'Missing {src} in {path}'
            start = sum(map(len, source.splitlines(keepends=True)[:head.sourceline-1])) + head.sourcepos
            # Detailed headings contain inline spans only, never nested same-name elements.
            close = re.search(r'</' + re.escape(head.name) + r'\s*>', source[start:], re.I)
            assert close
            end = start + close.end()
            tag = f'\n<img src="{src}" alt="{html.escape(medicine["alt"], quote=True)}" style="{STYLE}">'
            additions.append((end, end, tag + caption_tag))
            inserted += 1
        for start, end, tag in sorted(additions, reverse=True):
            source = source[:start] + tag + source[end:]
        if additions:
            path.write_text(source)
        # No unreviewed image may appear, including in otherwise unchanged files.
        allowed = {i['filename'] for _, i in expected.get(file['file'], [])}
        for img in BeautifulSoup(source, 'html.parser').select('img[src^="/images/mufradat/"]'):
            assert img['src'].rsplit('/', 1)[1] in allowed, (path, img)
    print(f'{len(inventory["files"])} files checked; {checked} existing images verified; {inserted} inserted; {captioned} existing images captioned.')

if __name__ == '__main__':
    main()

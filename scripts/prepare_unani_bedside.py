"""Refresh the inline styles in the Urdu bedside HTML; optionally zip just the lessons.

The checked-in HTML is the uploadable edition. This is an editor's tool, not a
runtime dependency. Edit the lessons' body markup directly and edit the shared
layout in unani_bedside.css. New pages should contain <style id="daftar-style"></style>.
"""
import argparse
from base64 import b64encode
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
BOOKS = ROOT / 'Notes' / 'unani-bedside'
FONTS = ROOT / 'Notes' / 'Mahiyatulamraaz-corrected' / 'fonts'
STYLE = '<style id="daftar-style">'


def stylesheet():
    layout = Path(__file__).with_name('unani_bedside.css').read_text(encoding='utf-8').rstrip()
    license_text = (FONTS / 'OFL-Nastaliq.txt').read_text(encoding='utf-8').rstrip()
    font = b64encode((FONTS / 'nastaliq-urdu.woff2').read_bytes()).decode('ascii')
    return f'''
{layout}

/* Embedded typeface (this license applies to the font, not the lesson):
{license_text}
*/
@font-face {{
  font-family: Daftar;
  font-weight: 400 700;
  font-display: swap;
  src: url('data:font/woff2;base64,{font}') format('woff2');
}}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true', help='report outdated styles without writing HTML')
    parser.add_argument('--zip', metavar='FILE.zip', type=Path, help='also package the standalone lessons (no website indexes)')
    args = parser.parse_args()
    if args.zip and args.zip.suffix.lower() != '.zip':
        parser.error('the archive name must end in .zip')
    css = stylesheet()
    pages = sorted(BOOKS.rglob('*.html'))
    for page in pages:
        text = page.read_text(encoding='utf-8')
        before, start, tail = text.partition(STYLE)
        current, end, after = tail.partition('</style>')
        if not start or not end or STYLE in after:
            parser.exit(1, f'Missing or ambiguous inline style block: {page}\n')
        if current != css:
            if args.check:
                parser.exit(1, f'Outdated inline style: {page}\n')
            page.write_text(before + start + css + end + after, encoding='utf-8')
    print(f'Inline styles up to date in {len(pages)} HTML files.')
    if args.zip:
        lessons = [p for p in pages if p.name != 'index.html']
        args.zip.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(args.zip, 'w', compression=ZIP_DEFLATED) as archive:
            for page in lessons:
                archive.write(page, page.relative_to(BOOKS))
        print(f'{len(lessons)} individual lesson files in {args.zip}')


if __name__ == '__main__':
    main()

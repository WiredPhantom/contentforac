"""Refresh the self-contained styles and tab controls in the Ilmul Advia readers."""
import argparse
from base64 import b64encode
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'assets'
FONTS = ROOT / 'Pages' / 'Mahiyatulamraaz' / 'fonts'
STYLE = '<style id="ia-style">'
TABS = '<script id="ia-tabs">'


def reader_css():
    css = (ASSETS / 'ilmuladvia.css').read_text(encoding='utf-8').rstrip()
    ttf = 'fonts/NotoNastaliqUrdu-Variable.ttf'
    url = f"url('{ttf}')"
    if css.count(url) != 1:
        raise ValueError('Expected one bundled font URL in assets/ilmuladvia.css')
    data = b64encode((FONTS / 'nastaliq-urdu.woff2').read_bytes()).decode('ascii')
    license_text = (FONTS / 'OFL-Nastaliq.txt').read_text(encoding='utf-8').rstrip()
    # Inline styles resolve relative URLs from the lesson, not from the CSS file.
    # Keep the site TTF second for hosts that allow same-origin but not data: fonts.
    sources = f"url('data:font/woff2;base64,{data}') format('woff2'),\n       url('../../assets/{ttf}')"
    return f'/* License for the embedded font:\n{license_text}\n*/\n' + css.replace(url, sources)


def fill(html, start, end, content):
    before, _, tail = html.partition(start)
    _, close, after = tail.partition(end)
    if html.count(start) != 1 or not close:
        raise ValueError(f'Missing or ambiguous {start} block')
    return f'{before}{start}\n{content}\n{end}{after}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='report stale blocks without writing files')
    args = parser.parse_args()
    css = reader_css()
    js = (ASSETS / 'ilmuladvia-tabs.js').read_text(encoding='utf-8').rstrip()
    pages = sorted((ROOT / 'Pages' / 'Ilmuladvia').glob('*.html'))
    for page in pages:
        original = page.read_text(encoding='utf-8')
        try:
            updated = fill(original, STYLE, '</style>', css)
            if TABS in original:
                updated = fill(updated, TABS, '</script>', js)
        except ValueError as error:
            parser.exit(1, f'{page.name}: {error}\n')
        if updated != original:
            if args.check:
                parser.exit(1, f'Outdated inline assets: {page.name}\n')
            page.write_text(updated, encoding='utf-8')
    print(f'Inline assets up to date in {len(pages)} Ilmul Advia readers.')


if __name__ == '__main__':
    main()

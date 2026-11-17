#!/usr/bin/env python3
"""Render review documents using mapping, inventory and actual HTML coverage."""
import html
import json
from collections import Counter
from pathlib import Path
from mufradat_coverage import build_coverage
from mufradat_coverage_view import coverage_html, coverage_markdown

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/mufradat'


def main():
    images = json.loads((OUT / 'image-mapping.json').read_text())
    inventory = json.loads((OUT / 'medicine-inventory.json').read_text())
    medicines = inventory['medicines']
    coverage = build_coverage(images, inventory)
    (OUT / 'coverage-plan.json').write_text(json.dumps(coverage, ensure_ascii=False, indent=2) + '\n')
    (OUT / 'COVERAGE.md').write_text(coverage_markdown(coverage))
    counts = Counter(i['review_decision'] for i in images)
    summary = (f"{counts['approved_illustration']} inserted images · "
               f"{counts['usable_unassigned']} accepted assets without matching notes · "
               f"{counts['excluded_final']} final exclusions · 0 pending decisions")
    lines = ['# Final image decisions', '', summary, '',
             'All assets have a final usage decision. An accepted educational depiction is not '
             'an authenticated specimen or verified chemical identity. Excluded images are NOT inserted. '
             'This filename is retained for compatibility with earlier review links.', '']
    labels = {'excluded_final': 'Final exclusions — not inserted',
              'usable_unassigned': 'Accepted asset, but no matching detailed note'}
    for decision, title in labels.items():
        lines += ['## ' + title, '', '| Image | Proposed medicine | Decision / reason |', '|---|---|---|']
        for im in images:
            if im['review_decision'] == decision:
                fn = im['filename']
                lines.append(f'| [{fn}](../../attached_assets/advia_images/{fn}) | {im.get("medicine", "Unassigned")} | {im["reason"]} |')
        lines.append('')
    lines += ['## Complete coverage and solutions', '', '[All missing medicines and unconnected images, with proposed solutions](COVERAGE.md).', '']
    (OUT / 'NEEDS_CONFIRMATION.md').write_text('\n'.join(lines).rstrip() + '\n')

    lines = ['# Extracted medicine inventory', '',
             f'{len(medicines)} detailed medicine headings across {len(inventory["files"])} HTML files '
             '(three are introductory theory). Scientific spellings are preserved, not authenticated taxonomy.', '',
             '| File / section | Medicine heading | Identity fields as written | Image status |', '|---|---|---|---|']
    for m in medicines:
        identity = '; '.join(m['identity_fields_as_written']) or 'No explicitly styled identity field found; see full-file extraction.'
        lines.append(f'| `{m["id"]}` | {m["heading"]} | {identity.replace("|", " / ")} | {m["image"] or "—"} — {m["status"]} |')
    (OUT / 'MEDICINES.md').write_text('\n'.join(lines) + '\n')

    esc = html.escape
    page = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Mufradat image review</title>
<style>body{font:16px system-ui;background:#f6f4ee;margin:24px;color:#222}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:20px}article{background:white;padding:16px;border-radius:12px;border-top:5px solid #ae7030}article[data-decision="approved_illustration"]{border-color:#348359}img{width:100%;height:270px;object-fit:contain}small{overflow-wrap:anywhere}select{padding:12px;margin:0 8px 20px 0}h2{font-size:18px}article[hidden]{display:none}</style>
<h1>Mufradat — final image review</h1>''', '<p>' + esc(summary) + '</p>',
            '<p>Usage decisions are final; species and chemical identities are not authenticated. '
            'Source-plant captions distinguish the plant from seeds, gum, or prepared medicinal material. '
            'The user has now accepted the previously excluded intended assignments. This is publishing acceptance, not independent identification. Earlier replacements: 014, 057, 070, 071, 099, 109, 133, 143, 149, 159 and 164. Provenance is retained in the audit; note pages have no AI labels.</p>',
            coverage_html(coverage),
            f'<section id="asset-review"><h2>All {len(images)} image cards</h2>',
            f'<label>Show <select id="asset-filter" onchange="document.querySelectorAll(\'#asset-review article\').forEach(e=>e.hidden=this.value!==\'all\' &amp;&amp; e.dataset.decision!==this.value)"><option value="all">All {len(images)} images</option>']
    for decision, label in {'approved_illustration': 'Inserted illustrations', **labels}.items():
        page.append(f'<option value="{decision}">{esc(label)}</option>')
    page.append('</select></label><main>')
    for im in images:
        fn = im['filename']; name = im.get('medicine', 'Unassigned')
        page.append(f'<article id="image-{fn}" data-decision="{im["review_decision"]}"><h2>{fn} — {esc(name)}</h2>'
                    f'<a href="../../attached_assets/advia_images/{fn}"><img loading="lazy" src="../../attached_assets/advia_images/{fn}" alt="{esc(name)}"></a>'
                    f'<p><b>{esc(im["review_decision"].replace("_", " "))}</b></p><p>{esc(im["reason"])}</p>'
                    f'<p><small>{esc(im["provenance"])}</small></p>')
        if im.get('acceptance_basis'):
            page.append('<p><b>Acceptance basis:</b> ' + esc(im['acceptance_basis']) + '</p>')
        if im.get('pre_acceptance_reason'):
            page.append('<details><summary>Identification concern before user acceptance</summary><p>' + esc(im['pre_acceptance_reason']) + '</p></details>')
        if im.get('caption'):
            page.append('<p><b>Note caption:</b> ' + esc(im['caption']) + '</p>')
        if im.get('previous_pass_reason') != im['reason']:
            page.append('<details><summary>Previous-pass reasoning</summary><p>' + esc(im.get('previous_pass_reason', '')) + '</p></details>')
        if im.get('first_pass_reason') != im['reason']:
            page.append('<details><summary>First-pass reasoning</summary><p>' + esc(im['first_pass_reason']) + '</p></details>')
        page.append('<small>' + esc(', '.join(im['candidates'])) + '</small></article>')
    page.append('''</main></section><script>
function revealLinkedAsset(){
 const target=document.getElementById(location.hash.slice(1));
 if(target && target.matches('#asset-review article')){
  document.getElementById('asset-filter').value='all';
  document.querySelectorAll('#asset-review article').forEach(e=>e.hidden=false);
  target.scrollIntoView();
 }
}
window.addEventListener('hashchange',revealLinkedAsset);
revealLinkedAsset();
</script></html>''')
    (OUT / 'review.html').write_text('\n'.join(page) + '\n')
    print(summary)


if __name__ == '__main__':
    main()

"""Accessible offline coverage tables and per-gap solution proposals."""
from html import escape as esc
from urllib.parse import quote


def note_link(row):
    href = '../../' + quote(row['file'], safe='/')
    return (f'<a href="{href}">{esc(row["file"])}</a>'
            f'<br><small>Detailed heading #{row["heading_index"]}</small>')


def plan_html(plan):
    return ('<strong>' + esc(plan['strategy'].replace('_', ' ')) + '</strong>'
            '<p><b>Target as written:</b> ' + esc(plan['target_as_written']) + '</p>'
            '<p>' + esc(plan['action']) + '</p>'
            '<p><b>Proposed slot:</b> <code>' + esc(plan['proposed_filename']) + '</code></p>'
            '<details><summary>Completion steps</summary>' + esc(plan['completion_steps']) + '</details>')


def coverage_html(report):
    s = report['summary']
    rows = ['''<style>
nav{display:flex;gap:18px;flex-wrap:wrap;margin:20px 0}.scroll-table{overflow-x:auto;margin:16px 0 30px}
table{border-collapse:collapse;width:100%;background:white}th,td{padding:12px;border:1px solid #ddd;text-align:left;vertical-align:top}th{background:#e9e6db}td{min-width:160px;overflow-wrap:anywhere}td:last-child{min-width:300px}code{overflow-wrap:anywhere}input{padding:12px;width:min(90%,650px)}:target{outline:3px solid #ad8331;outline-offset:3px}caption{text-align:left;padding:12px;font-weight:bold}
</style>
<nav aria-label="Review sections"><a href="#missing-medicines">Medicines without images</a><a href="#unconnected-images">Unconnected images</a><a href="#resolution-plan">Resolution plan</a><a href="#asset-review">All image cards</a></nav>''',
            '<section id="coverage-summary"><h2>Actual note coverage</h2>',
            f'<p><b>{s["medicine_headings"]}</b> medicine headings: <b>{s["with_inserted_image"]}</b> have an image; '
            f'<b>{s["without_inserted_image"]}</b> do not. Of those missing, '
            f'<b>{s["missing_with_excluded_candidate"]}</b> have an excluded candidate and '
            f'<b>{s["missing_without_candidate"]}</b> have no candidate.</p>',
            f'<p><b>{s["image_assets"]}</b> image files: <b>{s["connected_assets"]}</b> used in notes; '
            f'<b>{s["unconnected_assets"]}</b> unconnected. These are different counts: unused files are not the same as missing medicine headings.</p>',
            '<p>Coverage is checked against the actual image tag immediately under each detailed heading, '
            'not inferred from approval status. File links open the note; heading numbers identify its detailed entry. '
            'Deployment image URLs still need the /images/mufradat/ route.</p>',
            '<p><a href="coverage-plan.json">Download machine-readable coverage and proposals</a> · '
            '<a href="COVERAGE.md">Readable coverage report</a></p></section>',
            ('<section id="resolution-plan"><h2>Coverage complete</h2>'
             '<p id="coverage-complete">All ' + str(s['medicine_headings']) + ' detailed medicine headings '
             'have inserted images. There are no missing-medicine images or reserved generation slots.</p>'
             '<p>The three unused assets have no matching detailed note. Their alias/syllabus checks '
             'below are optional follow-up; do not attach them to unrelated medicine headings.</p>'
             '<p>Image coverage is complete, not independent verification of species, medicinal '
             'variety or chemical identity. Provenance and limitations remain in the audit.</p></section>')
            if not report['missing_medicines'] else (
            '<section id="resolution-plan"><h2>Solution plan — proposed, not applied</h2>'
            '<ol><li>Resolve note identity, synonyms and medicinal part first; do not guess from file order.</li>'
            '<li>Replace excluded assets only after reference review. Use verified material references for minerals, '
            'and show the specific medicinal part or variety where required.</li>'
            '<li>For no-candidate medicines, proposed numbers after the highest registered asset are reserved in this plan only. '
            'No files have been created. Possible source-plant reuse requires identity review and an accurate caption.</li>'
            '<li>After approval: update mapping and inventory, apply tags, rebuild reports and test actual coverage. '
            'The apply validator checks the manifest against all source JPGs; register each new file before applying. '
            'Do not rename unrelated images to fill a gap.</li></ol>'
            '<p>Proposals concern remaining coverage gaps only. User acceptance of an existing image '
            'does not authenticate its identity; the original concerns remain in the image audit.</p></section>'),
            '<label for="coverage-search">Search both gap tables by medicine, filename, note path or solution</label><br>'
            '<input id="coverage-search" type="search" placeholder="e.g. Minerals, انار, 172.jpg" '
            'oninput="filterCoverage(this.value)"><p id="coverage-search-count" aria-live="polite"></p>',
            '<section id="missing-medicines"><h2>Every medicine without an inserted image</h2>'
            '<div class="scroll-table"><table><caption>Missing medicine headings, with individual solutions</caption>'
            '<thead><tr><th scope="col">Medicine / note</th><th scope="col">Why missing / candidate</th>'
            '<th scope="col">Proposed solution</th></tr></thead><tbody>']
    if not report['missing_medicines']:
        rows.append('<tr><td colspan="3">None — every detailed medicine heading has an inserted image.</td></tr>')
    for index, row in enumerate(report['missing_medicines'], 1):
        name = row['candidate']
        candidate = f'<a href="#image-{name}">{name}</a>' if name else 'No candidate asset'
        rows.append(f'<tr data-gap="medicine" id="missing-{index}"><td><b>{esc(row["heading"])}</b><br>'
                    + note_link(row) + f'</td><td>{candidate}<p>{esc(row["reason"])}</p></td><td>'
                    + plan_html(row['solution']) + '</td></tr>')
    rows.append('</tbody></table></div></section><section id="unconnected-images"><h2>Every image not connected to a note</h2>'
                '<div class="scroll-table"><table><caption>Unused assets and their matching-note checks</caption>'
                '<thead><tr><th scope="col">Image / proposed medicine</th><th scope="col">Decision / reason</th>'
                '<th scope="col">Proposed solution</th></tr></thead><tbody>')
    for row in report['unconnected_images']:
        fn = row['filename']
        rows.append(f'<tr data-gap="image"><td><a href="#image-{fn}">{fn}</a><br><b>{esc(row["medicine"])}</b>'
                    f'<p><a href="../../attached_assets/advia_images/{fn}">Open full image</a></p></td>'
                    f'<td>{esc(row["decision"].replace("_", " "))}<p>{esc(row["reason"])}</p></td><td>'
                    + ''.join(plan_html(p) for p in row['solutions']) + '</td></tr>')
    rows.append('''</tbody></table></div></section>
<script>
function filterCoverage(value){
 const q=value.trim().toLocaleLowerCase();let medicines=0,images=0;
 document.querySelectorAll('tr[data-gap]').forEach(row=>{
  row.hidden=!row.textContent.toLocaleLowerCase().includes(q);
  if(!row.hidden){if(row.dataset.gap==='medicine')medicines++;else images++;}
 });
 document.getElementById('coverage-search-count').textContent=medicines+' missing medicines and '+images+' unconnected images shown';
}
filterCoverage('');
</script>''')
    if report['validation_issues']:
        rows.append('<h2>Coverage validation issues</h2><ul>' + ''.join('<li>' + esc(x) + '</li>' for x in report['validation_issues']) + '</ul>')
    return '\n'.join(rows)


def coverage_markdown(report):
    s = report['summary']
    lines = ['# Medicine/image coverage and proposed solutions', '',
             f'{s["with_inserted_image"]}/{s["medicine_headings"]} medicine headings have inserted images. '
             f'{s["without_inserted_image"]} are missing: {s["missing_with_excluded_candidate"]} excluded candidates, '
             f'{s["missing_without_candidate"]} without candidates. {s["unconnected_assets"]} image files are not used.', '',
             '**Proposals only:** this report does not create images, change approvals or insert tags. '
             'New proposed numbers are reserved, not existing files. Register each new asset in the mapping '
             'and inventory before applying. Identity and medicinal-part review come first.', '',
             '## All medicines without inserted images', '']
    if not report['missing_medicines']:
        lines += ['None — all detailed medicine headings have inserted images. No generation slots remain reserved.', '']
    for row in report['missing_medicines']:
        p = row['solution']
        lines += [f'### {row["heading"]}', '', f'- Note: [{row["medicine_id"]}](../../{quote(row["file"], safe="/")})',
                  f'- Candidate: {row["candidate"] or "None"}', f'- Reason: {row["reason"]}',
                  f'- Target as written: {p["target_as_written"]}', f'- Strategy: `{p["strategy"]}`',
                  f'- Proposed slot: `{p["proposed_filename"]}`', f'- Solution: {p["action"]}',
                  f'- Completion: {p["completion_steps"]}', '']
    lines += ['## All unconnected images', '']
    for row in report['unconnected_images']:
        lines += [f'### [{row["filename"]}](../../attached_assets/advia_images/{row["filename"]}) — {row["medicine"]}', '',
                  f'- Decision: {row["decision"]}', f'- Reason: {row["reason"]}']
        for p in row['solutions']:
            lines += [f'- Solution ({p["strategy"]}): {p["action"]}', f'- Target: {p["target_as_written"]}']
        lines.append('')
    return '\n'.join(lines) + '\n'

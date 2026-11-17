"""Read-only HTML coverage audit and actionable (not executed) gap-resolution plan."""
from collections import Counter
from pathlib import Path
from bs4 import BeautifulSoup
from mufradat_headings import medicine_headings

ROOT = Path(__file__).resolve().parents[1]
PREFIX = '/images/mufradat/'


def solution(medicine, image, reserved):
    """Proposals never authorize excluded assets or create images/notes implicitly."""
    key = medicine['id']
    identity = '; '.join(medicine.get('identity_fields_as_written', []))
    target = identity or medicine['heading']
    filename = image['filename'] if image else reserved
    if key.startswith('Minerals/'):
        strategy = 'verified_material_reference'
        action = ('Obtain a licensed reference photograph of the named, documented material, '
                  'or a clearly identified chemical/material diagram. Confirm the note’s chemical '
                  'identity and synonyms first; colour or crystal shape alone cannot identify it. '
                  'Do not generate another plausible crystal as a substitute for identification.')
    elif key.startswith('First/8.anar.html'):
        strategy = 'medicinal_part_or_variety'
        action = ('Create/source a separate pomegranate depiction for this exact heading: fruit '
                  'variety, dried seeds, fruit rind, root bark or flowers as specified. A generic '
                  'tree image must not be presented as the prepared part or a distinguishing '
                  'sweet/sour variety image. A source-plant image may be shared only with an '
                  'explicit part/variety limitation caption after review.')
    elif key.startswith('Fourth/11.halilajaat.html') or key.startswith('Third/5.singhara.html'):
        strategy = 'distinguish_drug_variety'
        action = ('Obtain a reference distinguishing the drug variety, maturity/stage and '
                  'medicinal material in this heading. Depict the actual corm/fruit as appropriate '
                  'rather than assigning a generic source plant to a variety by sequence.')
    elif key in ('First/6.astookhodus-1.html#4', 'Second/8.darchini-1.html#3'):
        strategy = 'review_possible_source_reuse'
        action = ('Compare the botanical identity and medicinal part with the related entry in '
                  'this same note. Reuse its source-plant image only if the notes support the same '
                  'source and a clear caption distinguishes the drug/part; otherwise make a '
                  'separate reference-guided depiction. Reuse has not been approved or applied.')
    elif any(word in medicine['heading'] for word in ('صمغ', 'رسوت', 'دار ہلد', 'کندر', 'کافور')):
        strategy = 'depict_prepared_material'
        action = ('Resolve the precise source and medicinal part from the note, then source or '
                  'create a depiction of the actual gum/resin/extract/wood or prepared material. '
                  'Do not substitute a flowering twig for the medicinal preparation. If only a '
                  'source plant is used, state which prepared material is not shown.')
    else:
        strategy = 'replace_excluded_candidate' if image else 'create_missing_asset'
        action = ('Confirm the scientific name and medicinal part in the note against a reliable '
                  'botanical/pharmacognosy reference. Obtain a licensed reference photo or make '
                  'a reference-guided depiction with diagnostic leaves, flowers, fruits and the '
                  'actual drug part where relevant; review it before insertion. Do not infer '
                  'species from the old filename or a similar-looking plant.')
    return {'strategy': strategy, 'target_as_written': target,
            'proposed_filename': filename, 'action': action,
            'completion_steps': ('After identity/part review, save the approved replacement at '
                                 f'attached_assets/advia_images/{filename}; update mapping and '
                                 'inventory, apply the image tag, regenerate reports and run tests. '
                                 'This is a proposal only; no replacement or reuse is applied here.')}


def build_coverage(images, inventory):
    by_filename = {image['filename']: image for image in images}
    assigned = {m['id']: m for m in inventory['medicines']}
    actual = {}
    usage = {name: [] for name in by_filename}
    issues = []
    for file in inventory['files']:
        p = ROOT / file['file']
        soup = BeautifulSoup(p.read_text(), 'html.parser')
        for img in soup.select('img[src^="/images/mufradat/"]'):
            name = img['src'][len(PREFIX):]
            if name not in usage:
                issues.append(f'Unknown image URL in {file["file"]}: {img["src"]}')
            else:
                usage[name].append(file['file'])
        if file['kind'] != 'medicine_notes':
            continue
        for index, head in enumerate(medicine_headings(soup, p), 1):
            key = f'{p.relative_to(ROOT / "Notes/Mufradaat")}#{index}'
            if key not in assigned or head.get_text(' ', strip=True) != assigned[key]['heading']:
                raise ValueError(f'Inventory/heading mismatch: {key}; refresh the inventory first.')
            following = head.find_next_sibling()
            src = following.get('src', '') if following and following.name == 'img' else ''
            actual[key] = src[len(PREFIX):] if src.startswith(PREFIX) else None
    if set(actual) != set(assigned):
        raise ValueError('Inventory does not cover every detailed HTML heading.')
    missing, connected = [], []
    next_number = max(int(Path(name).stem) for name in by_filename) + 1
    for medicine in inventory['medicines']:
        key = medicine['id']
        image = by_filename.get(medicine['image'])
        name = actual[key]
        if name:
            connected.append({'medicine_id': key, 'filename': name, 'file': medicine['file']})
            if not image or name != image['filename'] or image['status'] != 'matched':
                issues.append(f'Unapproved or mismatched image at {key}: {name}')
            continue
        if image and image['status'] == 'excluded':
            category = 'excluded_candidate'
            reason = image['reason']
        elif image:
            category = 'approved_but_missing'
            reason = 'Mapping has a candidate but the expected image is absent under the heading.'
            issues.append(f'Approved image absent: {key}')
        else:
            category = 'no_candidate'
            reason = 'No candidate asset is assigned to this medicine heading.'
        reserved = None
        if not image:
            reserved = f'{next_number:03}.jpg'
            next_number += 1
        missing.append({'medicine_id': key, 'heading': medicine['heading'], 'file': medicine['file'],
                        'heading_index': medicine['heading_index'], 'category': category,
                        'candidate': medicine['image'], 'reason': reason,
                        'solution': solution(medicine, image, reserved)})
    missing_by_id = {m['medicine_id']: m for m in missing}
    unconnected = []
    for image in images:
        if usage[image['filename']]:
            continue
        targets = [mid for mid in image['candidates'] if mid in missing_by_id]
        actions = [missing_by_id[mid]['solution'] for mid in targets]
        if not actions:
            actions = [{'strategy': 'check_missing_note', 'target_as_written': image.get('medicine', ''),
                        'proposed_filename': image['filename'],
                        'action': ('Check the syllabus and aliases for an existing detailed medicine note. '
                                   'If none exists, keep this asset unconnected; add a reviewed note only '
                                   'if it belongs in the curriculum. Do not attach it to an unrelated heading.'),
                        'completion_steps': 'No note is created and no image is inserted by this report.'}]
        unconnected.append({'filename': image['filename'], 'medicine': image.get('medicine', 'Unassigned'),
                            'decision': image['review_decision'], 'candidates': image['candidates'],
                            'reason': image['reason'], 'solutions': actions})
    counts = Counter(row['category'] for row in missing)
    return {'summary': {'medicine_headings': len(assigned), 'with_inserted_image': len(connected),
                        'without_inserted_image': len(missing),
                        'missing_with_excluded_candidate': counts['excluded_candidate'],
                        'missing_without_candidate': counts['no_candidate'],
                        'approved_but_missing': counts['approved_but_missing'],
                        'image_assets': len(images), 'connected_assets': sum(bool(v) for v in usage.values()),
                        'unconnected_assets': len(unconnected)},
            'validation_issues': issues, 'connected': connected,
            'missing_medicines': missing, 'unconnected_images': unconnected,
            'plan_status': 'Proposed remediation only; no images, mappings or notes changed.'}

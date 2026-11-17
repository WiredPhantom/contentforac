# Mufradat medicine/image audit — final usage decisions

## Current result

- **78 HTML files** scanned: 234 detailed medicine headings in 75 files, plus three introductory theory files.
- **120 image assignments inserted in 53 note files**, using `/images/mufradat/XXX.jpg` and the requested image styling.
- **69 assets finally excluded**, not awaiting confirmation. Their proposed precise identity is not supported well enough by the available picture, including all 19 mineral images. Exclusion is a final publishing decision, not a claim that the proposed identity has been disproved.
- **1 usable asset without a matching detailed note**: `143.jpg` (Helicteres), retained but not inserted.
- **0 pending review decisions.** Final means the keep/exclude decision is complete, NOT that uncertain taxonomy or mineral chemistry has been authenticated.

## Coverage and resolution dashboard

`review.html` now audits **actual HTML tags**, not just mapping approval status, and includes:

- **Every one of the 114 medicine headings without an inserted image**: 67 have an excluded candidate; 47 have no candidate asset.
- **All 70 unconnected image files**: 69 exclusions plus `143.jpg`, which has no matching detailed medicine note. Two of the excluded images also have no detailed-note target, which is why 69 exclusions correspond to only 67 missing headings.
- A per-row proposed solution, target identity as written, proposed filename slot, and completion steps.
- Searchable gap tables, links to original note files and image cards, and a concise remediation workflow. Unicode/spaced note filenames are URL-encoded so links work from an extracted checkout.

The new **[COVERAGE.md](COVERAGE.md)** and **[coverage-plan.json](coverage-plan.json)** contain the same complete gap lists and proposed resolutions. Proposed new slots `191.jpg`–`237.jpg` are reserved only in the plan: they are not generated files, and adding them requires extending the apply validator’s current 001–190 constraint and tests.

**This dashboard update does not change any medicine note, image asset, mapping or approval.** Proposals are not completed replacements or verified identifications. Minerals need documented material references, medicinal parts/varieties need appropriately distinguished depictions, possible image reuse needs source/part review, and assets without notes need a syllabus/alias check before creating any note. The HTML audit also reports mapping/actual-tag inconsistencies rather than disguising them as ordinary exclusions.

Run `scripts/render_mufradat_review.py` after editing notes/mappings to refresh actual coverage and all generated reports; its coverage check requires Beautiful Soup from the existing requirements file. The regression suite checks all 234 headings, all 190 assets, complete gap lists, nonempty solution plans, unique reserved slots, and local/fragment link integrity.

## Previous pass: final usage decisions

The user requested regeneration of the eight flagged images, final decisions for the remaining 72, and no visible AI-illustration labels on the notes.

### Eight regenerated replacements

| File | Intended depiction | Features checked in the generated result |
|---|---|---|
| `014.jpg` | Rauvolfia / snakeroot | Whorled leaves, small pale tubular flowers and paired red/black fruits |
| `057.jpg` | Citron | Elongated rough yellow fruit instead of a round lime-like fruit |
| `070.jpg` | Horse gram | Trifoliate leaves, small pale flowers and slender seed-bearing pods |
| `099.jpg` | Indian bay leaf | Three conspicuous longitudinal leaf veins and small flowers/fruits |
| `109.jpg` | Spikenard | Basal narrow leaves, small terminal flowers, shaggy fibrous rhizome |
| `133.jpg` | Dhawai | Small red tubular flowers along narrow-leaved woody stems |
| `159.jpg` | Red velvet mite | Red velvety arachnid body and eight legs, not an insect |
| `164.jpg` | Fish otolith | Chalky grooved ear stone rather than a seashell |

All eight were visually checked and inserted as educational depictions of the intended subject. They were generated using morphological constraints, **not authenticated external reference specimens**. No external botanical authentication was obtained or claimed. Original assets remain in Git history.

### Final decisions on the 72 previously pending assets

- Accepted **three** as generic source-plant depictions: `025.jpg`, `026.jpg` (almond), and `078.jpg` (mustard). Explicit captions state that the pictured plant does not distinguish the sweet/bitter varieties or black/white mustard species.
- Finally excluded the other **69**, rather than converting unresolved identity into a false confirmation. Full reasons and previous reasoning are retained per image.
- The eight replacements plus these three assignments bring the earlier 109 insertions to **120**.

### Visible captions

Removed the visible “AI-generated educational illustration” labels from all note pages. Most images now have no caption. Only meaningful source-plant/medicinal-part or variety limitations remain (for example, flowers are not the gum drug). The image pixels contain no added text labels. Provenance remains truthful in the audit JSON and review documents; the assets are not represented as authenticated photographs.

## Existing mapping search

The original audit found no explicit mapping of `001.jpg`–`190.jpg` to medicine names in the tracked repository's HTML, JSON, Markdown or filenames. Supporting identity sources were:

- `mufradat-scientific-names.html`: 178 numbered medicine/scientific-name rows, not an image manifest.
- Two archived scientific-name HTML copies in `attached_assets/`.
- `Jsons/Mufradaat/` medicine questions/answers and scientific names.
- The note headings and identity fields.

The images broadly resembled the scientific-name table order, but extras and shifts meant sequence alone could not establish a match. This manifest is the explicit image mapping; it must not be replaced by a positional assumption.

## Review and inventory files

- **[review.html](review.html)** — all 190 current assets, final outcomes, reasons and expandable earlier reasoning. Filter by inserted, excluded or unassigned. Extract the full repository ZIP before opening it; relative paths require `attached_assets/advia_images/` to remain in place.
- **[NEEDS_CONFIRMATION.md](NEEDS_CONFIRMATION.md)** — now the final exclusion/unassigned report; the old filename is retained for link compatibility. Nothing in it is a pending confirmation request.
- **[MEDICINES.md](MEDICINES.md)** — headings, identity fields and final image status.
- **[medicine-inventory.json](medicine-inventory.json)** — all h1–h6 headings and identity fields, detailed medicine targets, and assignments. Latin regex candidates can include English phrases and are not authoritative taxonomy.
- **[image-mapping.json](image-mapping.json)** — one decision per numbered JPG, with provenance, targets, captions, current and historical reasons.

`review_decision` is the publishing decision: `approved_illustration`, `excluded_final`, or `usable_unassigned`. `status` is `matched` or `excluded`. A usable unassigned asset is `matched` with no target IDs and is never inserted. Excluded candidate links retain the original proposed association for auditability but do not authorize insertion.

Forty-seven medicine headings have no candidate asset at all. Others have a candidate that was excluded. The report distinguishes these cases rather than silently reusing an unrelated plant image.

## Deployment

Upload the HTML and serve the JPGs at `/images/mufradat/`. Asset paths in this repository have not moved. Example:

```html
<img src="/images/mufradat/001.jpg" alt="آکھ (Aak)" style="max-width:100%; border-radius:8px;">
```

The absolute URLs need the deployment image route and will not work from a `file://` note without it. The review page uses relative original-asset paths and works from an extracted checkout. No changes were made to accelatest itself.

## Repeatable checks

```sh
python -m venv .venv
.venv/bin/pip install -r scripts/requirements-mufradat.txt
.venv/bin/python scripts/mufradat_images.py
.venv/bin/python scripts/mufradat_images.py --apply
.venv/bin/python scripts/scan_mufradat.py
.venv/bin/python scripts/render_mufradat_review.py
.venv/bin/python scripts/test_mufradat.py
```

The apply tool verifies source files, target headings, image attributes, adjacency, duplicates, permitted captions and absence of excluded image URLs. It handles adding, replacing or removing only its own managed caption paragraphs, without reserializing unrelated HTML. Reapplying must produce no changes. Removing a previously inserted image requires an explicit edit; the validator reports unexpected tags instead of silently deleting them.

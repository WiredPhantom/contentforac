# Mufradat medicine/image audit — user-accepted assignments

## Current result

- All **78 HTML files** scanned: **234 detailed medicine headings** in 75 files, plus three introductory files.
- **187 image assignments inserted in 66 HTML note files**, using `/images/mufradat/XXX.jpg` and the requested image styling.
- **47 medicine headings still have no image**. All 47 have no candidate asset; none is missing because its candidate is excluded.
- **3 assets remain unconnected** because there is no matching detailed medicine heading: `142.jpg` (Myrrh / مُرمکی), `143.jpg` (Helicteres / مروڑ پھلی), and `144.jpg` (Mastic / مصطگی).
- **0 current exclusions; 0 pending acceptance decisions.**

## Correction to the earlier interpretation

The user clarified that “make them final” meant accept the intended educational assignments, not exclude uncertain images. The user explicitly authorized insertion despite documented identification uncertainty.

Of the original 72 uncertain assignments, three had already been inserted as generic source-plant images. This pass accepts the remaining 69 assets: **67 have matching note headings and are now inserted**; two (`142.jpg`, `144.jpg`) have no matching note and stay unconnected alongside `143.jpg`.

This is **user acceptance for educational publishing, not independent scientific identification**. In `image-mapping.json`, each of the 69 records has an `acceptance_basis`, `identity_verified: false`, and `pre_acceptance_reason` preserving the previous concern. This includes all 19 mineral images: their intended assignments are accepted, but their chemical identities are not verified from appearance. Provenance and earlier reasoning remain available in the audit and expandable on the review page.

No image pixels were changed or regenerated in this pass. The 67 added tags have no visible AI labels or new captions. Existing source-plant/medicinal-part limitation captions on earlier images remain unchanged.

## What remains to complete coverage

1. **Create/source images for the 47 no-candidate headings.** Every missing heading, its note path, intended identity/part and proposed solution is listed in the review dashboard. Proposed new slots `191.jpg`–`237.jpg` are reserved in the plan only, not existing assets. Extend the apply tool’s current 001–190 constraint and regression tests before adding these assets.
2. **Resolve the three assets without notes.** Check aliases and curriculum coverage; only add a reviewed medicine note if needed. Do not attach them to an unrelated heading merely to use every image.
3. **Deploy the HTML and assets** with the app serving JPGs at `/images/mufradat/`.

The 47-gap remediation plan is still a proposal, not completed image generation. User acceptance of existing intended assignments does not fill these separate missing-asset gaps.

## Review and generated reports

- **[review.html](review.html)** — all 190 assets, updated acceptance decisions, actual HTML coverage, searchable missing-medicine and unused-image tables, and per-gap proposals. Open after extracting the full repository; keep `attached_assets/advia_images/` in place.
- **[COVERAGE.md](COVERAGE.md)** — complete readable list of all 47 missing headings and all 3 unconnected images, with solutions.
- **[coverage-plan.json](coverage-plan.json)** — machine-readable coverage and proposed remediation.
- **[NEEDS_CONFIRMATION.md](NEEDS_CONFIRMATION.md)** — final assignment summary and unconnected assets; the old filename is retained for compatibility, not as a new confirmation request.
- **[MEDICINES.md](MEDICINES.md)** — every extracted medicine heading, identity fields and assignment status.
- **[medicine-inventory.json](medicine-inventory.json)** — full per-file headings and identity fields, plus stable detailed medicine IDs.
- **[image-mapping.json](image-mapping.json)** — explicit image decisions, targets, provenance, captions, acceptance basis and historical reasons.

Coverage checks actual image tags immediately under the detailed medicine headings, not merely approval status. File links are encoded for Unicode and spaced paths. The image-card filter and gap-table search are independent.

`review_decision` is `approved_illustration` (187) or `usable_unassigned` (3). `status: matched` authorizes the intended educational placement only; it is not a taxonomy/chemical-authentication flag. Empty target IDs mean the asset is not to be inserted. Existing Latin regex candidates in the inventory may include English phrases and are not authoritative taxonomy.

## Existing mapping search and earlier replacements

The original audit found no explicit numbered-JPG mapping in the repository. Supporting sources were `mufradat-scientific-names.html` (178 numbered identity rows, not an image manifest), two archived copies, `Jsons/Mufradaat/` question/answer notes and the note headings themselves. Image ordering resembles that table but includes extras and shifts; filename order alone must not replace this explicit mapping.

Earlier passes regenerated `014`, `057`, `070`, `071`, `099`, `109`, `133`, `143`, `149`, `159` and `164` using morphological constraints. They are educational depictions, not externally authenticated specimens. Original versions remain in Git history.

## Deployment

```html
<img src="/images/mufradat/001.jpg" alt="آکھ (Aak)" style="max-width:100%; border-radius:8px;">
```

Asset paths in this repository have not moved. Absolute note-image URLs require the deployment route; they will not render from a `file://` note without that route. The review page instead uses relative source-asset paths. No changes were made to accelatest itself.

## Rebuild and validate

```sh
python -m venv .venv
.venv/bin/pip install -r scripts/requirements-mufradat.txt
.venv/bin/python scripts/mufradat_images.py --apply
.venv/bin/python scripts/scan_mufradat.py
.venv/bin/python scripts/render_mufradat_review.py
.venv/bin/python scripts/test_mufradat.py
```

Apply validates source assets, target headings, image attributes, adjacency, caption rules, duplicates and unexpected image URLs. It patches source offsets instead of reserializing the HTML. Reapplying must add nothing. Withdrawing an already inserted image requires an explicit edit; the tool reports unexpected tags rather than silently removing them.

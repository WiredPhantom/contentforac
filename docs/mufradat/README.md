# Mufradat medicine/image audit

## Result

- Scanned all **78 HTML files** under `Notes/Mufradaat/`.
- Extracted **234 detailed medicine headings** from 75 files. The three `Initial/` files contain introductory theory, not detailed medicine entries.
- Visually inspected all **190 JPGs** in numbered batches, comparing their visible features with the note identities and the repository's scientific-name table.
- Inserted **109 images into 52 HTML files** immediately after their detailed medicine headings. Every inserted image now has an explicit AI-illustration caption. Existing note content, styling, and scripts were preserved.
- **80 images remain unresolved** and have **not** been inserted: 8 need reference-guided replacement and 72 need a reliable identity reference (including all 19 minerals). One more usable image has no matching detailed note and is not inserted.
- **47 medicine headings have no image identified**. These are listed separately in the confirmation document; a single plant photo was not automatically reused for different drug parts or varieties.

These are educational illustration matches, not botanical authentication or chemical/mineral identification. Exact species and similar-looking varieties cannot always be established from these pictures. In particular, all 19 mineral images are withheld.

## Existing mapping search

No explicit mapping of `001.jpg`–`190.jpg` to medicine names was found in the tracked repository's HTML, JSON, Markdown, or filenames. Relevant existing identity sources are:

- `mufradat-scientific-names.html`: 178 numbered medicine/scientific-name rows, **not** an image manifest.
- Two archived scientific-name HTML copies in `attached_assets/`.
- `Jsons/Mufradaat/`: medicine question/answer material with botanical names, but no numbered-image references.
- The medicine headings and identity fields in the note HTML itself.

The images broadly follow the scientific-name table, **not lexical folder/file order**, but that resemblance is not sufficient for assignment. For example:

- `063.jpg` and `064.jpg` both depict nutmeg-like plants; the notes separately cover mace and nutmeg. Both are now approved only as labeled source-plant illustrations; the captions distinguish mace/aril from the isolated seed.
- `065.jpg` is the Jadwar candidate, while Jadwar is row 64 of the table.
- `098.jpg` is a white umbellifer/cumin candidate, not a bay-leaf twig. It is withheld.
- `158.jpg` shows silkworm/cocoon material; `160.jpg` an egg; `161.jpg` an earthworm. Animal notes include entries absent from the scientific-name table.
- The original `143.jpg` did not convincingly depict Helicteres. It has been regenerated with screw-shaped fruits, but no matching detailed medicine heading exists, so it remains uninserted.

## Review files

- **[NEEDS_CONFIRMATION.md](NEEDS_CONFIRMATION.md)** — every withheld filename, proposed medicine, reason, source-image link, and the separate list of headings without an identified image.
- **[review.html](review.html)** — all 190 current images with labels and decisions; filter by decision to concentrate on unresolved ones. Open in a browser from this checkout (or serve the repository root) so relative asset links resolve.
- **[MEDICINES.md](MEDICINES.md)** — readable extracted medicine headings, identity fields as written, and image status.
- **[medicine-inventory.json](medicine-inventory.json)** — per-file h1–h6 headings and identity fields, plus detailed medicine entries with stable file/heading-index IDs. Latin regex candidates are deliberately labeled candidates: English phrases may also match, and these are not corrected taxonomy.
- **[image-mapping.json](image-mapping.json)** — exactly one decision record per JPG, including evidence/reason and detailed-heading targets. This is the new explicit mapping artifact.

Please confirm uncertain items as `filename → medicine / variety / medicinal part`, or ask to leave them unassigned. Most plant photos show the source plant, not the prepared medicinal material. No uncertainty was silently resolved using sequence alone. See the second-pass decisions below.

## Deployment

Tags use exactly this form (with the corresponding filename and medicine heading as alt text):

```html
<img src="/images/mufradat/001.jpg" alt="آکھ (Aak)" style="max-width:100%; border-radius:8px;">
```

Upload the HTML notes to accelatest and arrange for the JPG assets to be served at `/images/mufradat/`. This repository's asset location is unchanged. The absolute URLs will not render from a `file://` note or a generic repository-root server unless that URL route is provided. No changes were made to accelatest itself.

## Repeatable checks

Python 3 plus Beautiful Soup is required:

```sh
python -m venv .venv
.venv/bin/pip install -r scripts/requirements-mufradat.txt
.venv/bin/python scripts/mufradat_images.py          # Validate all files and inserted mappings
.venv/bin/python scripts/mufradat_images.py --apply  # Insert matched records only; idempotent
.venv/bin/python scripts/scan_mufradat.py             # Refresh extracted inventory, preserving assignments
.venv/bin/python scripts/render_mufradat_review.py     # Rebuild review HTML and Markdown reports
.venv/bin/python scripts/test_mufradat.py              # Check counts, captions, and review coverage
```

The image tool checks all 190 source files, target heading identities, alt/style attributes, heading adjacency, duplicates, and absence of unapproved image URLs. It patches source offsets rather than reserializing HTML, preserving unrelated markup. Applying twice produces no duplicate insertions.

After a confirmation, update the relevant mapping status and inventory assignment/status together, then run apply and validation. Changing an existing assignment or withdrawing an inserted match requires reviewing/removing its old tag explicitly: the tool will report unexpected tags rather than silently delete them. Review documents are a snapshot of this audit and should be updated with subsequent decisions.

## Second pass: AI-generated educational illustrations

The user confirmed that all original assets were AI-generated and authorized a selective second pass, not blanket species authentication.

- Approved `044.jpg`–`046.jpg` as labeled Butea source-plant illustrations. Captions explicitly say when seeds or gum are **not** shown.
- Approved `063.jpg` and `064.jpg` as labeled nutmeg source-plant illustrations, distinguishing the mace/aril and seed drugs without pretending these show the prepared material.
- Regenerated and visually reviewed `071.jpg` (fenugreek: pale flowers, trifoliate leaves and slender pods), `143.jpg` (Helicteres: twisted fruits), and `149.jpg` (black musli: pleated leaves, low yellow flowers and rhizome, no black berries). The replacements are still AI-generated, not reference photographs. Original assets remain available in Git history.
- Inserted the fenugreek and black-musli replacements. Kept Helicteres as a usable unassigned asset because there is no corresponding detailed note heading.
- Added a short visible AI-illustration disclaimer beneath **every** inserted image, with more specific source/part captions for the seven newly approved assignments.
- Left eight visibly problematic illustrations out for reference-guided replacement rather than generating more plausible but unverified species. Other identity ambiguities, including all minerals, still require reliable reference material.

`review_decision` is the detailed second-pass outcome; `status` remains compatible with the apply tool (`matched` means usable illustration, not authenticated taxonomy). `matched` with no target IDs means a usable asset that must not be inserted. First-pass reasoning is retained in the manifest and expandable on the review page.

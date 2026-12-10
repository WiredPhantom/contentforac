# Mufradat medicine/image audit — user-accepted assignments

For corrections to the **text and revision cards** (distinct from image coverage), see the [spelling and transcription log](spelling-review.html) and [revision build notes](REVISION.md#correction-pass-and-open-readings).

## Current result

- All **78 HTML files** scanned: **234 detailed medicine headings** in 75 files, plus three introductory files.
- **234 image assignments inserted in all 75 medicine-note files**, using `/images/mufradat/XXX.jpg` and the requested image styling.
- **No medicine headings are missing images. All 234 are covered.** The three introductory files have no detailed medicine entries and were not given medicine-image tags.
- **3 assets remain unconnected** because there is no matching detailed medicine heading: `142.jpg` (Myrrh / مُرمکی), `143.jpg` (Helicteres / مروڑ پھلی), and `144.jpg` (Mastic / مصطگی).
- **0 current exclusions; 0 pending acceptance decisions.**

## New image generation — batch 1 of the 47 gaps

The user requested all 47 missing images. The first batch reached the tool’s ten-image per-turn limit and completed `191.jpg`–`200.jpg`, leaving 37 gaps at that stage. Batches two through five below complete the rest: **all 47 images (`191.jpg`–`237.jpg`) are generated and inserted; none remain**. No placeholder assets or broken tags were added for the rest.

| Filename | Medicine / material depicted |
|---|---|
| `191.jpg` | Gum arabic — gum tears |
| `192.jpg` | Baranjasef — Artemisia vulgaris |
| `193.jpg` | Behmen roots — schematic white/red root materials |
| `194.jpg` | Kashoos — Cuscuta reflexa on a host |
| `195.jpg` | Sweet pomegranate — generic fruit depiction |
| `196.jpg` | Sweet-sour pomegranate — generic fruit depiction |
| `197.jpg` | Sour pomegranate — generic fruit depiction |
| `198.jpg` | Anardana — dried arils/seeds |
| `199.jpg` | Pomegranate fruit rind |
| `200.jpg` | Pomegranate root bark |

All ten were visually inspected and inserted under their corresponding detailed headings. The fruit-variety images have an appearance/taste limitation caption because sweetness cannot be identified by the picture; no visible AI labels were added. Other new images have no caption. These are educational depictions, not independently authenticated specimens. Provenance and intended subjects are recorded in the manifest.

The first batch was followed by `201.jpg`–`210.jpg`, completed below. The full remaining queue through `237.jpg` is in the coverage plan. Rebuild scripts and tests now support additional assets without a hardcoded 190-image ceiling. Each new file must still be registered exactly once and have a valid assignment before insertion.

## New image generation — batch 2 completed

| Filename | Medicine / material depicted |
|---|---|
| `201.jpg` | Gulnar — pomegranate flowers |
| `202.jpg` | Halila zard — yellow dried haritaki fruits |
| `203.jpg` | Halila kabuli — mature dried haritaki fruits |
| `204.jpg` | Main — Tamarix-type swellings and source twig |
| `205.jpg` | Tankar — representative borax crystals |
| `206.jpg` | Hajar al yahud — fossil echinoid spine depiction |
| `207.jpg` | Khubs al hadid — iron scale / slag |
| `208.jpg` | Faulad — representative iron / steel |
| `209.jpg` | Qalai — representative tin metal |
| `210.jpg` | Kibrit — representative sulphur |

These ten have been visually reviewed, mapped to the matching headings and inserted without visible AI labels or new captions. Fruit grades, mineral chemistry and fossil identity are not independently authenticated; the audit retains those limitations and provenance. Existing image files were not replaced.

The next batch, `211.jpg`–`220.jpg`, is now completed below. This second batch used all ten generation calls available in its turn.

## New image generation — batch 3 completed

| Filename | Medicine / material depicted |
|---|---|
| `211.jpg` | Rasaut — barberry extract |
| `212.jpg` | Dar hald — yellow barberry wood |
| `213.jpg` | Khiyarin — cucumber fruit and vine |
| `214.jpg` | Filfilmuya — dried long-pepper roots |
| `215.jpg` | Dudhi — garden spurge source plant |
| `216.jpg` | Farfiyun — triangular spurge source plant |
| `217.jpg` | Faranjmishk — shrubby basil |
| `218.jpg` | Black and white peppercorns |
| `219.jpg` | Kat safed — representative pale catechu extract |
| `220.jpg` | Kasni — chicory with taproot |

All ten were visually checked and inserted. No visible AI labels were added. Two short factual captions distinguish garden spurge from the other species in its combined note and clarify that the Farfiyun image shows the source plant, not its dried latex. Provenance and identification limitations remain in the audit.

Batch three was followed by `221.jpg`–`230.jpg`, completed below. Batch three used its ten-image generation allowance.

## New image generation — batch 4 completed

| Filename | Medicine / material depicted |
|---|---|
| `221.jpg` | Kafur — representative camphor material with source twig |
| `222.jpg` | Kakar singhi — horn-shaped Pistacia-type galls |
| `223.jpg` | Kalijiri — elongated achenes and source flowers |
| `224.jpg` | Kahu — cultivated lettuce |
| `225.jpg` | Kaiphal — bark and Myrica-type source context |
| `226.jpg` | Kabab chini — tailed cubeb pepper berries |
| `227.jpg` | Kabab khandan — split Zanthoxylum-type husks and seeds |
| `228.jpg` | Katan — flax flowers and seeds |
| `229.jpg` | Karafs — celery-type herb and fruits |
| `230.jpg` | Kaknaj — Physalis lantern calyces and berry |

All ten were visually inspected and inserted without visible AI labels. The lettuce caption specifies that cultivated lettuce is shown, not a distinguishing depiction of the wild source also listed in the note. Intended subjects, provenance and remaining identification limitations are retained in the audit. No earlier image was overwritten.

Batch four used its ten-image generation allowance. The final seven (`231.jpg`–`237.jpg`) are completed below.

## New image generation — final batch completed

| Filename | Medicine / material depicted |
|---|---|
| `231.jpg` | Karanjwa — prickly pods, gray seeds and source foliage |
| `232.jpg` | Kishneez — coriander flowers and fruits |
| `233.jpg` | Kamila — Mallotus-type fruit material and red powder |
| `234.jpg` | Kundur — representative frankincense resin |
| `235.jpg` | Kanghi booti — Abutilon flowers and crown-like fruits |
| `236.jpg` | Konch — velvet-bean flowers, hairy pods and seeds |
| `237.jpg` | Kewra — Pandanus male inflorescence |

All seven were visually inspected and inserted without new captions or visible AI labels. These are educational depictions; source identity and composition are not independently authenticated. All 47 new files now have distinct note targets, provenance and recorded intended subjects. No existing JPG was overwritten.

**Generation is complete.** There is no next batch or reserved missing-medicine image slot. Coverage validation checks every detailed medicine heading against the actual HTML image tag, not just the mapping status.

## Correction to the earlier interpretation

The user clarified that “make them final” meant accept the intended educational assignments, not exclude uncertain images. The user explicitly authorized insertion despite documented identification uncertainty.

Of the original 72 uncertain assignments, three had already been inserted as generic source-plant images. The previous pass accepted the remaining 69 assets: **67 have matching note headings and are now inserted**; two (`142.jpg`, `144.jpg`) have no matching note and stay unconnected alongside `143.jpg`.

This is **user acceptance for educational publishing, not independent scientific identification**. In `image-mapping.json`, each of the 69 records has an `acceptance_basis`, `identity_verified: false`, and `pre_acceptance_reason` preserving the previous concern. This includes all 19 mineral images: their intended assignments are accepted, but their chemical identities are not verified from appearance. Provenance and earlier reasoning remain available in the audit and expandable on the review page.

No image pixels were changed or regenerated in that acceptance pass. The 67 added tags have no visible AI labels or new captions. Existing source-plant/medicinal-part limitation captions on earlier images remain unchanged.

## What remains

Medicine-image coverage is complete: **234/234 headings**, with **237 source JPGs** in the manifest. All 47 newly requested assets exist and are inserted. No missing-medicine generation or mapping work remains.

1. **Optional: resolve the three assets without notes** (`142.jpg`, `143.jpg`, `144.jpg`). Check aliases and curriculum coverage; only add a reviewed note if needed. These extras do not represent gaps in existing notes and must not be attached to unrelated headings.
2. **Open/review/merge this branch’s PR**, then deploy the HTML and all assets with the app serving JPGs at `/images/mufradat/`. This generation work is not deployed to accelatest automatically.

The review now displays an explicit coverage-complete message and an empty missing-medicine table, while retaining the three optional unconnected-image follow-ups.

## Review and generated reports

- **[review.html](review.html)** — all 237 assets, updated acceptance decisions, actual HTML coverage, searchable missing-medicine and unused-image tables, and per-gap proposals. Open after extracting the full repository; keep `images/mufradat/` in place.
- **[COVERAGE.md](COVERAGE.md)** — coverage-complete report (zero missing headings) and all 3 unconnected images, with optional follow-ups.
- **[coverage-plan.json](coverage-plan.json)** — machine-readable coverage and proposed remediation.
- **[NEEDS_CONFIRMATION.md](NEEDS_CONFIRMATION.md)** — final assignment summary and unconnected assets; the old filename is retained for compatibility, not as a new confirmation request.
- **[MEDICINES.md](MEDICINES.md)** — every extracted medicine heading, identity fields and assignment status.
- **[medicine-inventory.json](medicine-inventory.json)** — full per-file headings and identity fields, plus stable detailed medicine IDs.
- **[image-mapping.json](image-mapping.json)** — explicit image decisions, targets, provenance, captions, acceptance basis and historical reasons.

Coverage checks actual image tags immediately under the detailed medicine headings, not merely approval status. File links are encoded for Unicode and spaced paths. The image-card filter and gap-table search are independent.

`review_decision` is `approved_illustration` (234) or `usable_unassigned` (3). `status: matched` authorizes the intended educational placement only; it is not a taxonomy/chemical-authentication flag. Empty target IDs mean the asset is not to be inserted. Existing Latin regex candidates in the inventory may include English phrases and are not authoritative taxonomy.

## Existing mapping search and earlier replacements

The original audit found no explicit numbered-JPG mapping in the repository. Supporting sources were `Pages/Mufradaat/mufradat-scientific-names.html` (178 numbered identity rows, not an image manifest), two archived copies, `Jsons/Mufradaat/` question/answer notes and the note headings themselves. Image ordering resembles that table but includes extras and shifts; filename order alone must not replace this explicit mapping.

Earlier passes regenerated `014`, `057`, `070`, `071`, `099`, `109`, `133`, `143`, `149`, `159` and `164` using morphological constraints. They are educational depictions, not externally authenticated specimens. Original versions remain in Git history.

## Deployment

```html
<img src="/images/mufradat/001.jpg" alt="آکھ (Aak)" style="max-width:100%; border-radius:8px;">
```

Asset paths in this repository have not moved. Absolute note-image URLs require the deployment route; they will not render from a `file://` note without that route. The review page instead uses relative source-asset paths. No changes were made to accelatest itself.

## Rebuild and validate

```sh
python -m venv .venv
.venv/bin/pip install -r scripts/mufradat/requirements-mufradat.txt
.venv/bin/python scripts/mufradat/mufradat_images.py --apply
.venv/bin/python scripts/mufradat/scan_mufradat.py
.venv/bin/python scripts/mufradat/render_mufradat_review.py
.venv/bin/python scripts/mufradat/test_mufradat.py
```

Apply validates source assets, target headings, image attributes, adjacency, caption rules, duplicates and unexpected image URLs. It patches source offsets instead of reserializing the HTML. Reapplying must add nothing. Withdrawing an already inserted image requires an explicit edit; the tool reports unexpected tags rather than silently removing them.

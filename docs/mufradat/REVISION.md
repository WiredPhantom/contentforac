# Mufradat exam revision companion

Entry point: [`../../mufradat-revision.html`](../../mufradat-revision.html), also linked from the home page.

## Scope and ordering

- Initial contains links to the three introductory/theory notes, not invented medicine cards.
- Medicine sections follow the existing order: First, Second, Third, Fourth, Animals, Minerals.
- Within a section, actual note filenames are naturally/numerically sorted; medicines follow their detailed heading order. Old home-page link defects are not copied.
- All 234 inventory medicines have cards. Detailed original HTML, images and image mappings are unchanged.

## Content status — important

This is an **initial extractive revision draft**, not 234 manually curated or medically authenticated summaries. It summarizes existing local teaching notes, which themselves contain traditional claims, questionable scientific identities and potentially dangerous treatment instructions. Neither scientific identities nor clinical effectiveness have been independently checked. The visible page warns against treatment use.

The extractor uses explicit field headings and labeled language names, selects short whole source sentences/lines, up to three language-labeled synonyms and the first two available compound names. This is not an independent popularity ranking of compounds. The structured JSON retains extracted source blocks separately from the shortened display fields. Missing extraction is explicitly different from a fact being absent in the source: the UI says to consult the original. Review the `missing_fields` properties for the remaining extraction/curation queue. Do not infer that a missing field proves that the detailed note lacks it.

Dosage blocks are not shortened, converted, standardized or filled from other medicines. Aak retains root-bark vs latex and supervisory qualifiers; Biskhapra retains leaf juice, root and seed separately. All dosage and hazard information still requires expert verification; extracting it accurately does not establish clinical safety. The limited unit conversions already in source notes are retained as written, not newly calculated.

Before treating this as a final exam handout: manually review all fields against the prescribed textbook, resolve extraction gaps, confirm synonyms and compound identities, distinguish varieties/parts and audit all medical safety qualifications. The companion deliberately remains marked as a draft until that review is complete.

## Features

Self-contained CSS/JS (no CDN or network needed), Urdu RTL, diacritic-tolerant Urdu/Latin search, section filter, browser-local bookmarks, saved-card filtering for revision alongside each other, quick/full views, global and per-card hide/reveal, filtered printing. Local storage failure is handled. No-JS browsers still show all cards and source links. There is no separate side-by-side comparison engine. Initial theory currently links to full notes rather than newly summarized theory.

## Rebuild and validate

From repository root, using the existing BeautifulSoup dependency:

```sh
.venv/bin/python scripts/build_mufradat_revision.py
.venv/bin/python scripts/render_mufradat_revision.py
.venv/bin/python scripts/test_mufradat_revision.py
.venv/bin/python scripts/test_mufradat.py
git diff --check
```

`revision-data.json` is the reproducible source-derived data artifact; the HTML is generated from it and `scripts/mufradat_revision_template.html`. Make extraction fixes in the builder, not just in generated HTML. A future hand-curation layer should preserve source evidence and flag disagreements rather than silently replace the source.

# Mufradat exam revision companion

Entry point: [`../../mufradat-revision.html`](../../Pages/Mufradaat/revision/mufradat-revision.html), also linked from the home page.

## Scope and ordering

- Initial contains links to the three introductory/theory notes, not invented medicine cards.
- Medicine sections follow the existing order: First, Second, Third, Fourth, Animals, Minerals.
- Within a section, actual note filenames are naturally/numerically sorted; medicines follow their detailed heading order. Old home-page link defects are not copied.
- All 234 inventory medicines have cards. Corrections are made in the lesson HTML; existing card IDs, images and image mappings are preserved.

## Content status — important

This is an **initial extractive revision draft**, not 234 manually curated or medically authenticated summaries. It summarizes existing local teaching notes, which themselves contain traditional claims, questionable scientific identities and potentially dangerous treatment instructions. Selected scientific spellings have been checked, but that is not authentication of the specimens or verification of clinical effectiveness. The visible page warns against treatment use.

The extractor uses explicit field headings and labeled language names, selects short whole source sentences/lines, up to three language-labeled synonyms and the first two available compound names. This is not an independent popularity ranking of compounds. The structured JSON retains extracted source blocks separately from the shortened display fields. Compact numeric ranges in dose fields are isolated left-to-right in the Urdu layout so that the endpoints cannot appear reversed. Missing extraction is explicitly different from a fact being absent in the source: the UI says to consult the original. Review the `missing_fields` properties for the remaining extraction/curation queue. Do not infer that a missing field proves that the detailed note lacks it.

Dosage blocks are not shortened, converted, standardized or filled from other medicines. Aak retains root-bark vs latex and supervisory qualifiers; Biskhapra retains leaf juice, root and seed separately. All dosage and hazard information still requires expert verification; extracting it accurately does not establish clinical safety. The limited unit conversions already in source notes are retained as written, not newly calculated.

Before treating this as a final exam handout: manually review all fields against the prescribed textbook, resolve extraction gaps, confirm synonyms and compound identities, distinguish varieties/parts and audit all medical safety qualifications. The companion deliberately remains marked as a draft until that review is complete.

## Correction pass and open readings

The [correction log](spelling-review.html) records 51 applied spelling/typing findings, ten repaired card transcription patterns, four priority field decisions and the disposition of twelve initially uncertain readings. Pinned source-line links describe the **before** snapshot; card links open the current result. Matching Q&As and the active 178-entry name list were corrected where applicable, not the archived uploads.

- Cards **051–054** use the individual medicine panels, not the repeated comparison table. Keep each part, preparation, range and unit together. Card **100** now retains the range and form from the labelled dose box. Card **195** uses both labelled benefits, not a warning mnemonic.
- For **137 (white sandalwood)** the substitute box disagrees with the mnemonic. The lesson documents both readings; the revision card and quiz explicitly withhold the answer until a subject reviewer checks the prescribed text. The red sandalwood entry is separate. Card **084 (Mehndi)** has no confirmed quantity error; the Hindi and Bengali labels are preserved as printed.
- **Eight textbook questions remain open**, including the identity of bitter Suranjan and several specialist spellings. These are not silently corrected. The four editorial resolutions (H06, H07, H10, H12) are documented separately; notably, the missing plum variety is **not** inferred.

**Rebuild policy.** Exclude multi-medicine comparisons, footers and mnemonic-only text before choosing a source block. Read labelled values within their containers where available. In exceptional layouts `data-revision-field` marks the complete value(s) inside the individual lesson. `data-revision-note` adds a visible qualification without changing that value; `data-revision-hold` withholds a disputed field. Both are recorded in `field_notes` (a `source-conflict` is distinct from an ordinary `missing_fields` entry). The page variants `../../n.html` and `../../n2.html` share the generated chapters and retain their respective shells, embedded fonts and image dimensions. They now retain action qualifiers too.

## Features

Self-contained CSS/JS (no CDN or network needed), Urdu RTL, diacritic-tolerant Urdu/Latin search, section filter, browser-local bookmarks, saved-card filtering for revision alongside each other, quick/full views, global and per-card hide/reveal, filtered printing. Local storage failure is handled. No-JS browsers still show all cards and source links. There is no separate side-by-side comparison engine. Initial theory currently links to full notes rather than newly summarized theory.

## Rebuild and validate

From repository root, using the existing BeautifulSoup dependency:

```sh
.venv/bin/python scripts/mufradat/scan_mufradat.py
.venv/bin/python scripts/mufradat/render_mufradat_review.py
.venv/bin/python scripts/mufradat/build_mufradat_revision.py
.venv/bin/python scripts/mufradat/render_mufradat_revision.py
.venv/bin/python scripts/mufradat/test_mufradat_revision.py
.venv/bin/python scripts/mufradat/test_mufradat.py
git diff --check
```

`revision-data.json` is the reproducible source-derived data artifact; the HTML is generated from it and `scripts/mufradat/mufradat_revision_template.html`. Make extraction fixes in the builder, not just in generated HTML. A future hand-curation layer should preserve source evidence and flag disagreements rather than silently replace the source.

## Responsive study-layout refresh

The companion now uses a colour-coded section palette, a lighter study-dashboard header, stronger card hierarchy and separate dose/hazard emphasis. A sticky, independently scrollable medicine index lets students jump directly to any of the 234 cards without changing source order. The index follows the current search/section/bookmark filter; it collapses behind a toggle on tablet/phone widths. A top scroll-progress indicator and back-to-top button supplement the styled native page scrollbar (native scrollbar visibility can still depend on device/OS settings).

Layout breakpoints: wide-screen two-column cards with sidebar; narrower laptop single-column cards with sidebar (1150px); tablet collapsible index and two-column cards (850px); phone one-column cards (600px). Controls wrap and section tabs scroll horizontally. Reduced-motion preferences, keyboard focus, a skip link, touch-sized controls and print styling are preserved. The study notice is now expandable, without removing its content.

Validation for the refresh: seven Python revision tests and the ten existing image tests pass; JavaScript syntax and DOM-level checks cover generated index links, mobile index toggling, search, bookmarks, hide/reveal, section filters and quick mode. A full Chromium viewport/screenshot check was attempted but could not run because the sandbox lacks `libnspr4.so`; real-device visual verification is still recommended. No medicine data or detailed source notes were changed by this visual refresh.

## Illustrated Nastaliq revision cards

The page now actually loads the locally bundled Noto Nastaliq Urdu variable TTF using `@font-face` and a font preload, rather than merely naming a font that may not be installed. The SIL OFL license and upstream reference are in `assets/fonts/`. Nastaliq text has more generous line height and field spacing; tablet and phone controls no longer stick over the reading area.

Every medicine card now includes its existing approved illustration, without cropping (`object-fit: contain`), with descriptive alt text and any existing part/variety caption from the image manifest. Images are lazy-loaded. The established `/images/mufradat/<filename>.jpg` URL is used first, falling back to the checked-in `images/mufradat/` path in static previews. If neither works, an explicit unavailable state replaces the broken image. Existing image provenance/identity limitations continue to apply; no new medical image assignments were made.

At the user's request, all card-level detailed-note links and global/per-card answer hide/reveal controls have been removed. Cards are readable directly; quick/full revision, bookmarks, section navigation and search remain. Source paths/evidence remain in the structured JSON for auditing; the three introductory theory links remain separate from medicine cards. This supersedes the earlier feature descriptions mentioning answer controls and source links on cards.

Validation: ten revision tests plus ten existing Mufradat tests pass. DOM interaction checks cover navigation, search, bookmarks, quick mode, mobile index toggling, image fallback and absence of the removed controls. All 234 image fallbacks exist on disk; the font and license are bundled. No medical data has changed. Full real-device visual testing is still recommended.

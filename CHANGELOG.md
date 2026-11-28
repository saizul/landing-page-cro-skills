# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `heatmap-and-analytics-reading`: `funnel_report.py` adds `opportunities` for segmented
  funnels: extra end-of-funnel conversions per segment if a step converted like the best
  segment (benchmarks below `--min-users` are skipped), in text and JSON output.

## [0.1.0] - 2026-11-27

### Added

- `landing-page-audit`: `audit_page.py` for title, meta description, viewport, lang, H1
  presence/count/length, CTA above the fold (heuristic), competing CTAs, form field
  count, social proof and trust markers, page weight, render-blocking scripts and image
  hygiene, with a 0-100 checklist score; review checklist.
- `value-proposition-writer`: `score_headline.py` scoring headline/subhead pairs for
  length, jargon, superlatives, specificity, you-vs-we focus, outcome verbs and
  readability, from text, a variants file or a saved page; headline frameworks.
- `cta-optimization`: `list_ctas.py` listing every button and link with text and
  destination and flagging vague, empty, long, dead-link, same-label and generic-submit
  CTAs, with CSV export; CTA copy patterns, placement and WhatsApp/click-to-call.
- `lead-form-review`: `form_review.py` for field count, required/optional, labels,
  autocomplete, input types, phone patterns tested against Bangladesh (+880/01),
  international and US numbers, privacy note, GET forms, CAPTCHA, long selects; form rules.
- `social-proof-and-trust`: `proof_inventory.py` grading testimonials (name, role,
  photo, specific result) and finding ratings, review schema and widgets, logos,
  customer counts, guarantees, badges, contact details and policies; checklist.
- `page-speed-for-conversions`: `asset_summary.py` summarising scripts by category and
  loading mode, anti-flicker snippets, render-blocking CSS, font loading, LCP image
  candidate and eager embeds; fix guide.
- `ab-test-ideas`: `ice_backlog.py` ranking a CSV of ideas by ICE, writing hypotheses,
  flagging weak ideas and computing sample size and duration per test; ICE rubric.
- `heatmap-and-analytics-reading`: `funnel_report.py` for step conversion, drop-off,
  biggest leak, segment gaps and funnel data checks; heatmap and recording reading guide.
- Claude Code plugin marketplace manifest, `tools/validate_skills.py`, CI and release workflows.

[Unreleased]: https://github.com/saizul/landing-page-cro-skills/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/saizul/landing-page-cro-skills/releases/tag/v0.1.0

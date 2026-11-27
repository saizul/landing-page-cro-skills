# AGENTS.md

Guidance for Codex CLI and other coding agents that use or work on this repository.

## Using the skills

The skills live in `skills/<name>/SKILL.md` and follow the Agent Skills format. Codex
discovers them when they are copied to `~/.agents/skills/` or `.agents/skills/` (see
README "Install"). If you are reading this file inside the repository instead:

1. Pick the skill whose `description` matches the user's request:

   | Request is about | Skill |
   | --- | --- |
   | reviewing a whole landing/service page, "why doesn't it convert" | `landing-page-audit` |
   | headline, hero copy, value proposition, tagline | `value-proposition-writer` |
   | buttons, CTA copy, placement, too many CTAs | `cta-optimization` |
   | contact/quote/booking forms, field count, phone validation, +880 numbers | `lead-form-review` |
   | testimonials, reviews, logos, guarantees, trust badges | `social-proof-and-trust` |
   | slow page, PageSpeed, Core Web Vitals, too many tags | `page-speed-for-conversions` |
   | what to A/B test, ICE prioritisation, sample size, test duration | `ab-test-ideas` |
   | heatmaps, scroll/click maps, recordings, funnels, drop-off | `heatmap-and-analytics-reading` |

2. Read that `SKILL.md` completely and follow its Workflow section in order.
3. Paths such as `scripts/x.py`, `references/y.md` and `assets/z.csv` are relative to the
   skill folder. `${CLAUDE_SKILL_DIR}` in the text means that folder; Codex does not expand it.
4. Read files in `references/` only when a workflow step points to them.

## Safety rules (apply to every skill)

- The scripts are read-only and work on saved HTML and CSV files. Do not edit a live
  site, CMS, tag manager or analytics property unless the user explicitly asks. Show
  the exact change first and wait for confirmation.
- Fetching a public page with `curl` is fine when the user gives the URL. Never log in to
  analytics, ad or CMS accounts on the user's behalf, and never ask for passwords.
- Never invent testimonials, ratings, client logos, customer counts or guarantees. Mark
  any number you did not get from the user as "needs confirmation".
- No dark patterns: no fake scarcity or countdowns, no hidden costs, no pre-checked
  consent boxes, no confirmshaming.
- Analytics exports, recordings and form submissions can contain personal data. Work on
  the files locally and quote only aggregates.
- Ask before removing any tracking tag. Someone else may rely on it.

## Working on this repository

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python tools/validate_skills.py   # frontmatter, sections, links, assets, marketplace listing
ruff check . && ruff format --check .
pytest
```

- Scripts: Python 3.8+ standard library only (`html.parser`, `csv`, `statistics`),
  `#!/usr/bin/env python3`, `argparse` with `--help`, `--json` where output is
  structured, exit 0/1/2 (ok / findings / error).
- Scripts must stay standalone (one file each, no shared module) so that a single skill
  folder can be copied on its own.
- Every script needs tests in `tests/test_<skill_with_underscores>.py`. Shared fixture
  pages live in `tests/fixtures/pages/` and CSV exports in `tests/fixtures/csv/`. Use
  `example.com` and obviously fake names and phone numbers.
- Keep each `SKILL.md` under 400 lines and move detail to `references/`.
- A new skill must be added to `.claude-plugin/marketplace.json` (`plugins[0].skills`),
  the README table, the table above, the bug report dropdown and `CHANGELOG.md`. The
  validator enforces the manifest.

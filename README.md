# landing-page-cro-skills

[![CI](https://github.com/saizul/landing-page-cro-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/saizul/landing-page-cro-skills/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saizul/landing-page-cro-skills?sort=semver)](https://github.com/saizul/landing-page-cro-skills/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/saizul/landing-page-cro-skills?style=social)](https://github.com/saizul/landing-page-cro-skills/stargazers)

**Agent Skills that help Claude Code and Codex review and improve landing pages, service pages and lead forms so more visitors convert, using tested scripts that read your actual HTML and analytics exports instead of guessing.**

There are eight skills, one for each part of conversion rate optimization (CRO): a full
page audit, the headline and offer, the buttons, the form, the proof, page speed, what to
test next and how to read heatmaps and funnels. Every skill comes with a Python script
that uses only the standard library and works offline on a saved HTML page or a CSV export.

- **Deterministic checks.** The scripts parse the page with `html.parser`. They report each finding
  with an ID, a severity and a fix, as text or JSON, and use exit codes that work in CI.
- **Safe by default.** Scripts are read-only, never fetch pages or call analytics accounts,
  and work on files you saved. The skills never invent testimonials, ratings or numbers.
- **Practical for service businesses.** You get click-to-call and WhatsApp CTAs, and phone
  validation tested against real numbers, including Bangladesh `+880` and `01XXXXXXXXX` formats.
  Sample sizes tell you before you start whether your traffic can support an A/B test at all.
- **Tested.** The test suite includes fixture pages (good, bad, heavy and form-heavy) and CSV
  exports, and CI runs it on Python 3.11-3.13.

## Skills

| Skill | What it does | Try asking |
| --- | --- | --- |
| [landing-page-audit](skills/landing-page-audit/SKILL.md) | Audits saved HTML for H1, CTA above the fold, competing CTAs, form fields, social proof, trust, page weight, meta, viewport; checklist score and prioritised fixes | "Audit this landing page before we run Google Ads to it" |
| [value-proposition-writer](skills/value-proposition-writer/SKILL.md) | Headline frameworks plus a scorer for headline/subhead clarity: length, jargon, superlatives, specificity, you-vs-we focus, outcome verbs | "Our H1 says 'Innovative solutions'. Write and score 6 better ones" |
| [cta-optimization](skills/cta-optimization/SKILL.md) | Lists every button and link with text and destination; flags "Submit", "Click here", icon-only, dead links, one label going to different places; rewrite patterns | "Nobody clicks our buttons. Fix the CTAs on this page" |
| [lead-form-review](skills/lead-form-review/SKILL.md) | Field count, required fields, labels, autocomplete, input types, phone patterns tested against +880/01 and international numbers, privacy note, GET forms | "Our quote form gets few leads and wrong phone numbers" |
| [social-proof-and-trust](skills/social-proof-and-trust/SKILL.md) | Inventories and grades testimonials, ratings, review schema, logos, counts, guarantees, badges, contact details and policies; collection and placement checklist | "Visitors don't trust us. What proof should this page show?" |
| [page-speed-for-conversions](skills/page-speed-for-conversions/SKILL.md) | Summarises scripts by category and loading mode, anti-flicker snippets, fonts, LCP image, embeds; a fix plan verified with PageSpeed Insights | "Our landing page scores 30 on mobile PageSpeed" |
| [ab-test-ideas](skills/ab-test-ideas/SKILL.md) | Turns evidence into hypotheses, ranks a CSV of ideas by ICE, flags weak ideas and computes sample size and weeks per test | "What should we A/B test first, and how long will it take?" |
| [heatmap-and-analytics-reading](skills/heatmap-and-analytics-reading/SKILL.md) | Reads scroll maps, click maps, recordings and form analytics; a funnel script finds the biggest leak, segment gaps and the extra conversions each fix is worth | "Here's our GA4 funnel by device. Where do we lose people?" |

## Install

### Claude Code: plugin marketplace (recommended)

```text
/plugin marketplace add saizul/landing-page-cro-skills
/plugin install landing-page-cro-skills@landing-page-cro-skills
```

Or from your shell:

```bash
claude plugin marketplace add saizul/landing-page-cro-skills
claude plugin install landing-page-cro-skills@landing-page-cro-skills
```

Plugin skills are namespaced, e.g. `/landing-page-cro-skills:landing-page-audit`. Claude
also picks them up automatically when your request matches a skill's description. Update
later with `/plugin marketplace update landing-page-cro-skills`.

### Claude Code: copy the skills

```bash
git clone https://github.com/saizul/landing-page-cro-skills.git
# all projects (personal skills)
mkdir -p ~/.claude/skills && cp -r landing-page-cro-skills/skills/* ~/.claude/skills/
# or just one project
mkdir -p .claude/skills && cp -r landing-page-cro-skills/skills/lead-form-review .claude/skills/
```

Each release also has one zip per skill and an all-skills zip under
[Releases](https://github.com/saizul/landing-page-cro-skills/releases).

### Codex CLI

Codex reads skills from `~/.agents/skills` (all repositories) and from `.agents/skills`
in a repository (from the current directory up to the repository root):

```bash
git clone https://github.com/saizul/landing-page-cro-skills.git
mkdir -p ~/.agents/skills && cp -r landing-page-cro-skills/skills/* ~/.agents/skills/
# or per repository
mkdir -p .agents/skills && cp -r landing-page-cro-skills/skills/landing-page-audit .agents/skills/
```

Codex also ships a `$skill-installer` skill that can install skills from a GitHub
repository. Ask it to install from `saizul/landing-page-cro-skills`. The
[Codex skills documentation](https://developers.openai.com/codex/skills) describes skill
locations and the installer; check it if your Codex version behaves differently.
[AGENTS.md](AGENTS.md) explains how Codex and other agents should use these skills.

### Any other agent

The skills follow the open [Agent Skills format](https://agentskills.io/specification).
Each one is a folder with `SKILL.md` (YAML frontmatter plus instructions), `scripts/`,
`references/` and sometimes `assets/`. Point your agent at the folder or run the scripts
yourself. Every script supports `--help`.

## Usage examples

```text
> Audit https://example.com/bookkeeping before we spend on ads.
  (Saves the page with curl and runs audit_page.py. It finds no CTA in the first screen,
   a 9-field form, no testimonials and 4 render-blocking scripts. You get a top-5 fix list
   ordered by impact and ease, and each area is handed to the matching specialist skill.)

> Leads say our form rejects their number.
  (form_review.py shows the pattern \d{10} rejects +8801712345678 and 01712345678.
   It returns a tel field with autocomplete, inputmode and a pattern that accepts both,
   plus the server-side normalisation to E.164.)

> We have 4,000 visitors a week. Which of these 12 ideas can we actually test?
  (ice_backlog.py ranks the CSV by ICE and works out that a +20% lift on a 2.4% form
   conversion needs about 9 weeks. It suggests shipping the low-risk changes and testing a
   bolder 2-field form instead.)
```

You can also run the scripts directly:

```bash
python3 skills/landing-page-audit/scripts/audit_page.py page.html --fail-on medium
python3 skills/value-proposition-writer/scripts/score_headline.py --file variants.txt
python3 skills/cta-optimization/scripts/list_ctas.py page.html --only-flagged
python3 skills/lead-form-review/scripts/form_review.py contact.html --countries BD,INTL
python3 skills/social-proof-and-trust/scripts/proof_inventory.py page.html --json
python3 skills/page-speed-for-conversions/scripts/asset_summary.py page.html --site-host example.com
python3 skills/ab-test-ideas/scripts/ice_backlog.py ideas.csv --mde 0.2 --max-weeks 6
python3 skills/heatmap-and-analytics-reading/scripts/funnel_report.py funnel.csv
```

To save a page, use your browser's "Save page as" or run `curl -sL -o page.html URL`. If the
page is rendered by JavaScript, copy the outer HTML of `<html>` from DevTools after it loads.

## How skills work

At startup the agent loads only each skill's `name` and `description` (about 100 tokens
each). When your request matches a description, the agent reads that skill's `SKILL.md`,
which holds the workflow, decision points and safety rules. Longer material lives in
`references/` and is read only when a step needs it. Scripts run as normal commands, so
their output is exact and repeatable.

```
skills/<skill-name>/
  SKILL.md          frontmatter (name, description) + workflow
  scripts/          standalone Python 3 helpers (stdlib only, --help, --json)
  references/       checklists, patterns, rubrics
  assets/           files to copy (CSV templates)
```

## FAQ

**Do the scripts visit my website or my analytics account?**
No. They read files you saved: HTML pages and CSV exports. Nothing is sent anywhere and
there is no telemetry.

**Does it work with WordPress, Webflow, Shopify, Elementor, Next.js...?**
Yes. The scripts read the final HTML, so it does not matter which builder made it. For pages
rendered by JavaScript, save the rendered DOM from the browser.

**Is the audit score a conversion prediction?**
No. It is a checklist score that tells you how many common problems are present. Use it to
compare versions of the same page and to prioritise fixes, then measure real conversions.

**Why Bangladesh phone formats?**
Bangladesh mobile numbers are typed both as `01712345678` and `+8801712345678`, and many
forms reject one of the two, which silently loses leads. The phone check takes `--countries`
and supports `BD` (default), `INTL` and `US`. More country sets are a good first contribution.

**Will these skills write fake reviews or urgency timers?**
No. The skills refuse to invent proof, and they avoid dark patterns such as fake scarcity,
hidden costs and pre-checked consent. See [SECURITY.md](SECURITY.md).

**Can I use the checks in CI?**
Yes. Every page script supports `--json` and `--fail-on`, and exits 1 when it has findings.

## Roadmap

Ideas for new skills (good first contributions; see [CONTRIBUTING.md](CONTRIBUTING.md)):

- `pricing-page-review`: plan comparison, anchor pricing, FAQ on objections, currency display
- `thank-you-page-optimization`: next steps, referral asks, upsells, conversion tracking checks
- `message-match-checker`: compare ad copy (CSV export) with landing page headlines
- `mobile-ux-review`: tap targets, sticky CTAs, font sizes and viewport issues from saved HTML
- `exit-intent-and-popups`: when popups help or hurt, frequency caps, accessible markup
- `cro-report-builder`: combine the script JSON outputs into one client-ready report
- `checkout-friction-review`: guest checkout, payment options (cards, bKash, Nagad, COD), trust at payment
- `survey-and-voc-analysis`: cluster on-site survey and review text into objections and test ideas

## Contributing

Contributions are welcome: new checks, new skills, fixture pages that show false
positives or missed findings, more phone formats, fixes and better docs. Read
[CONTRIBUTING.md](CONTRIBUTING.md) for the skill template, the quality bar and how to run
the validator and tests:

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python tools/validate_skills.py && ruff check . && ruff format --check . && pytest
```

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md) and report security issues
privately as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) (c) Saizul Amin

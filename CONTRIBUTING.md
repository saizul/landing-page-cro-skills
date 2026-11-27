# Contributing to landing-page-cro-skills

Thank you for helping! We welcome new checks, new skills, fixes, fixture pages that show a
false positive or a missed finding, and clearer docs.

- [Ways to contribute](#ways-to-contribute)
- [Good first issues](#good-first-issues)
- [Development setup](#development-setup)
- [Repository layout](#repository-layout)
- [Write a new skill](#write-a-new-skill)
- [Quality bar](#quality-bar)
- [Pull request process](#pull-request-process)

## Ways to contribute

| Size | Idea |
| --- | --- |
| 10 minutes | Fix a typo, add a CTA pattern or a headline example, add a jargon word |
| 30 minutes | Add a fixture page that triggers a false positive or a missed finding |
| 1-2 hours | Add a check or a country phone sample set to an existing script |
| Half a day | Write a new skill from the template |

Please comment on an issue before you start, so that two people don't pick the same one.

## Good first issues

Each of these is self-contained and touches one script and its test file.

1. **lead-form-review: more phone sample sets.** Add `IN`, `PK`, `UK`, `AE` and `MY` to
   `PHONE_SAMPLES` with must-accept and nice-to-accept numbers, plus tests.
2. **lead-form-review: honeypot detection.** Detect a hidden honeypot field (CSS-hidden
   text input named like `website`/`url`, `tabindex="-1"`) and stop suggesting one.
3. **cta-optimization: Bangla vague labels.** Add common vague Bangla labels
   ("জমা দিন", "এখানে ক্লিক করুন", "আরও পড়ুন") to the vague list, with tests.
4. **value-proposition-writer: `--lang bn`.** A Bangla jargon list and word counting
   rules for Bangla script, selected with a flag.
5. **landing-page-audit: `--compare old.html new.html`.** Print the score and findings
   difference between two versions of a page.
6. **landing-page-audit: Open Graph check.** Report `info` when `og:title`/`og:image` are
   missing (shared links on WhatsApp and Facebook look broken).
7. **page-speed-for-conversions: more tag signatures.** Add categories for Microsoft Ads
   UET, Pinterest, Snap and Reddit pixels and for common consent tools, with tests.
8. **social-proof-and-trust: review recency.** Flag testimonials or review widgets
   showing dates older than two years.
9. **ab-test-ideas: `--split 70/30`.** Support uneven traffic splits in the duration
   calculation and document the formula.
10. **heatmap-and-analytics-reading: GA4 export parser.** Accept the GA4 funnel
    exploration CSV export directly (its header rows and column names).
11. **heatmap-and-analytics-reading: `--markdown`.** Output the funnel as a Markdown
    table for client reports.
12. **New skill: `pricing-page-review`** (see the roadmap in the README).

## Development setup

```bash
git clone https://github.com/saizul/landing-page-cro-skills.git
cd landing-page-cro-skills
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt

python tools/validate_skills.py   # SKILL.md frontmatter, sections, links, assets, marketplace listing
ruff check . && ruff format --check .
pytest
```

To try your changes in Claude Code, either copy a skill to `~/.claude/skills/` or add your
checkout as a local marketplace:

```bash
claude plugin marketplace add ./landing-page-cro-skills
claude plugin install landing-page-cro-skills@landing-page-cro-skills
```

For Codex, copy the skill folder to `~/.agents/skills/`.

## Repository layout

```
.claude-plugin/
  marketplace.json      marketplace + plugin entry listing every skill
  plugin.json           plugin manifest (name, version, author)
skills/<name>/
  SKILL.md              frontmatter + workflow (the part agents read)
  scripts/*.py          standalone helpers, Python 3.8+ stdlib only
  references/*.md       detail loaded on demand
  assets/               templates to copy (CSV)
templates/skill/        copy this to start a new skill
tests/
  test_<skill>.py       one test module per skill
  fixtures/pages/       saved HTML pages (good, bad, heavy, forms)
  fixtures/csv/         idea backlogs and funnel exports
tools/validate_skills.py
```

## Write a new skill

1. Open a "New skill proposal" issue first so we can agree on scope.
2. Copy the template:
   ```bash
   cp -r templates/skill skills/my-skill
   mv skills/my-skill/scripts/your_script.py skills/my-skill/scripts/my_check.py
   ```
3. Edit `SKILL.md`:
   - `name` equals the folder name: lowercase letters, digits, single hyphens, max 64 chars.
   - `description` (max 1024 chars) says **what** it does with concrete keywords and **when**
     to use it, with the second part starting "Use when ...". This text decides whether
     the agent picks the skill, so list the phrases users actually type.
   - Required sections: `## When to use`, `## When not to use`, `## Workflow`, `## Output`.
   - Workflow steps are imperative and numbered. Include exact commands, decision points and
     the point where the agent must ask before changing anything.
   - Keep it under 400 lines and move tables, rubrics and long examples to `references/`.
4. Write the script: `argparse` with a useful `--help`, `--json` output, exit codes
   0 (ok) / 1 (findings) / 2 (error), read-only, no network. For HTML, use
   `html.parser.HTMLParser`. Do not use regexes over raw HTML.
5. Add `tests/test_my_skill.py`. Reuse `tests/fixtures/pages/` where you can and add new
   fixtures for your cases. Cover a bad input, a good input with no findings, edge cases
   and the CLI exit codes.
6. Add the skill to `.claude-plugin/marketplace.json` (`plugins[0].skills`), the README
   skills table, the table in `AGENTS.md`, the bug report dropdown and `CHANGELOG.md`
   under "Unreleased".
7. Run the validator, ruff and pytest.

## Quality bar

- **Grounded in practice.** Recommendations should be ones you have seen work, or ones
  backed by published research or platform documentation. Say "test it" when the evidence
  is mixed.
- **Ethical.** No dark patterns, no invented proof, no advice that hides costs or tricks
  consent.
- **Deterministic where it matters.** If a step is "parse this page and find X", write a
  script and test it. Don't rely on the model reading 2,000 lines of HTML.
- **Low false positives.** If a check is often wrong, make it `info` or drop it, and
  document known limits in the skill's references.
- **Fake data only.** Fixtures use example.com, invented companies and numbers like
  01712345678 that are clearly examples.

## Pull request process

1. Fork, create a branch, make focused commits.
2. Make sure CI passes locally (validator, ruff, pytest).
3. Fill in the pull request template.
4. A maintainer reviews within a few days. Small, focused pull requests get merged fastest.

By contributing you agree that your contributions are licensed under the MIT License.

## What does this pull request do?

<!-- One or two sentences. Link the issue: "Closes #123". -->

## Type

- [ ] New skill
- [ ] New check or option in an existing script
- [ ] Workflow / reference improvement
- [ ] Bug fix
- [ ] Repository tooling (validator, CI)

## Checklist

- [ ] `python tools/validate_skills.py` passes
- [ ] `ruff check . && ruff format --check .` passes
- [ ] `pytest` passes; new script behaviour has tests with fixtures in `tests/fixtures/`
- [ ] Scripts use only the Python standard library, support `--help`, have a `--json`
      option where output is structured, and exit non-zero on findings
- [ ] Scripts are read-only, make no network calls and work on saved HTML/CSV files
- [ ] Fixtures contain no real customer data, phone numbers or real company pages (use
      example.com and obviously fake names and numbers)
- [ ] Advice contains no dark patterns, fake urgency or invented proof
- [ ] New skills: listed in `.claude-plugin/marketplace.json`, the README skills table,
      `AGENTS.md` and CHANGELOG.md

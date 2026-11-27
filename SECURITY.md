# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x | yes |

## What counts as a vulnerability

These skills are run by AI agents on real websites and analytics data, so unsafe
behaviour is treated like a code vulnerability:

- A script that makes network calls, writes files outside what the user asked for, or
  executes content from the HTML or CSV it reads
- Code or command injection: a crafted HTML page or CSV that makes a script execute something
- A script or skill that prints, stores or sends personal data from form submissions or
  analytics exports beyond what the user asked to see
- A `SKILL.md` workflow that tells the agent to change a live site, remove tracking tags,
  publish reviews or edit analytics settings without asking the user first
- Guidance that produces deceptive pages: fake testimonials or ratings, fake scarcity or
  countdowns, hidden costs or pre-checked consent boxes

A check that misses a problem (false negative) or reports a wrong finding is a normal
bug: please open an issue.

## Reporting

Please **do not** open a public issue. Use
[GitHub private vulnerability reporting](https://github.com/saizul/landing-page-cro-skills/security/advisories/new)
with the affected skill, version, impact and steps to reproduce. Remove real customer
data and private URLs from examples.

You will get an answer within 5 working days. Fixes are released as soon as possible and
credited in the changelog unless you prefer otherwise.

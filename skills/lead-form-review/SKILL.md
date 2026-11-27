---
name: lead-form-review
description: Review lead, contact, quote and booking forms for friction and data quality with a script on the saved HTML - visible field count, required vs optional, placeholder-only or missing labels, autocomplete on name/email/phone/address, email and phone input types, phone fields typed as number, phone pattern and maxlength tested against real numbers (Bangladesh +880 and 01XXXXXXXXX formats built in, plus international E.164 and US samples), privacy/no-spam note, generic submit text, GET forms leaking personal data, CAPTCHA friction, long selects and confirm-email fields - then a leaner form with exact HTML. Use when the user asks why a form gets few submissions or bad phone numbers, wants a shorter or multi-step form, mentions form abandonment, WhatsApp/phone validation, or shares a contact page.
license: MIT
compatibility: Python 3.8+ standard library only. Works offline on a saved HTML file.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Lead form review

Every field costs submissions; every bad phone number costs a lead. Ask only what you
need to reply, and accept the formats people really type.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Our contact form gets few leads", "people abandon the quote form"
- Leads arrive with wrong or unreachable phone numbers; `+880` numbers are rejected
- Designing a short or multi-step form; adding WhatsApp/phone fields
- A form page to review before launch

## When not to use

- Checkout flows and payment forms: different rules (PCI, address validation)
- Form back-end, CRM routing and email deliverability: out of scope
- Button copy alone: `cta-optimization`

## Workflow

1. **Ask what each field is used for.** For every field: who reads it, and does the reply
   change without it? If not, it goes (or moves to the first call). Ask which countries
   leads come from (decides the phone samples).
2. **Run the review (read-only).**
   ```bash
   python3 scripts/form_review.py contact.html                       # BD phone samples
   python3 scripts/form_review.py contact.html --countries BD,INTL   # also +44, +1 ...
   python3 scripts/form_review.py contact.html --max-fields 4 --json
   python3 scripts/form_review.py --phone-pattern '^(\+?880|0)1[3-9]\d{8}$'  # test a regex
   ```
   Exit 1 = findings at or above `--fail-on` (default `medium`), 2 = error. HTML
   `pattern` is implicitly anchored, so the script tests `^(?:pattern)$` like browsers.
3. **Fix in this order** (details and HTML in [references/form-rules.md](references/form-rules.md)):
   1. `phone.rejects_valid`, `phone.type_number`: real leads cannot submit.
   2. `label.missing`, `label.placeholder_only`: accessibility and errors while typing.
   3. `fields.count`: cut to 3-5 fields, or a two-step form (easy question first).
   4. `autocomplete.*`, `type.email`, `phone.type`: one-tap fill on phones.
   5. `privacy.note`, `submit.generic`, `method.get`: trust and outcome-named button.
4. **Phone numbers for Bangladesh.** Mobile numbers are `01` + operator digit 3-9 + 8
   digits (11 digits), or `+880` / `880` + the number without the leading 0. Accept
   spaces and dashes, then normalise on the server to E.164 (`+8801712345678`). Do not
   use `type="number"`. Suggested field:
   ```html
   <label for="phone">Mobile / WhatsApp</label>
   <input id="phone" name="phone" type="tel" inputmode="tel" autocomplete="tel"
          placeholder="01712-345678" pattern="^(\+?880|0)1[3-9]\d{8}$">
   ```
   With visitors typing spaces or dashes, strip them in JavaScript before validation,
   or drop `pattern` and validate on the server.
5. **Deliver** the new form as HTML (labels, types, autocomplete, microcopy, privacy line),
   a list of removed fields with where that data will come from instead, and the
   tracking events to add (form start, field errors, submit).
6. **Verify**: re-run the script; test on a phone with autofill; submit once with each
   accepted phone format and check what arrives in the CRM/inbox.

## Output

```
Form 'contact' (POST /contact): 9 fields, 2 required, submit "Submit"

HIGH  phone: pattern \d{10} rejects +8801712345678 and 01712345678
HIGH  budget: no label
MED   9 fields -> keep name, phone (WhatsApp), service needed; email optional
MED   7 placeholder-only labels; no privacy note; email field is type=text
LOW   no autocomplete on name/email/phone; button says "Submit"

New form (4 fields): Name | Mobile/WhatsApp (+880 or 01...) | Email (optional) |
What do you need help with? [select]  -> button "Get my free quote"
Microcopy: "We reply within 1 business day on WhatsApp. No spam. Privacy policy"
Removed: company, website, job title (ask on the call), last name (merged into Name).
```

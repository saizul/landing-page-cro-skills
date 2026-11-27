# Lead form rules

## Field budget

| Form | Fields |
| --- | --- |
| Callback / WhatsApp | 2: name, phone |
| Quote request | 3-5: name, phone or email, service, short details (optional) |
| B2B demo | 4-5: name, work email, company, team size (select) |
| Event / webinar | 2-3: name, email (+ phone if reminders by SMS) |

- Merge first and last name into one "Full name" unless the CRM really needs both.
- Make the phone optional if email is the reply channel, and vice versa.
- Ask qualifying questions as selects/radios, not free text.
- Two-step forms: ask an easy question first (service type), contact details second;
  the started form raises completion (commitment effect). Measure step 1 vs step 2.

## Labels

- A visible `<label for="id">` above each field. Placeholders are examples, not labels.
- Mark optional fields "(optional)" instead of starring every required one.
- Error messages next to the field, in words: "Enter an 11-digit mobile number, e.g. 01712345678".

## Input types and autocomplete

| Data | type | autocomplete | inputmode |
| --- | --- | --- | --- |
| Full name | text | name | - |
| Email | email | email | - |
| Phone / WhatsApp | tel | tel | tel |
| Company | text | organization | - |
| Street address | text | street-address | - |
| City | text | address-level2 | - |
| Postcode | text | postal-code | numeric |
| Country | select or text | country-name | - |
| One-time code | text | one-time-code | numeric |

Never `type="number"` for phones, postcodes or IDs: it drops leading zeros and the `+`,
and shows spinner arrows. `autocomplete="off"` on contact fields only blocks autofill.

## Phone formats

| Country | Valid inputs | E.164 | Pattern (no separators) |
| --- | --- | --- | --- |
| Bangladesh mobile | 01712345678, +8801712345678, 8801712345678 | +8801712345678 | `^(\+?880\|0)1[3-9]\d{8}$` |
| Bangladesh, with separators | 01712-345678, +880 1712-345678 | same | strip `[\s-]` first |
| International | +447911123456, +14155550123 | as typed | `^\+[1-9]\d{6,14}$` |
| US | 4155550123, (415) 555-0123 | +14155550123 | strip non-digits, 10 digits |

(In the table `\|` is an escaped pipe; the real pattern uses `|`.)

Bangladesh mobile operator prefixes are 013-019 after the leading 0. Landlines
(e.g. Dhaka 02-) are rare on lead forms; if you accept them, validate on the server.

Server-side: strip everything except digits and a leading `+`, convert `01...` to
`+8801...`, store E.164, and use it for `tel:` and `https://wa.me/8801...` links.

`maxlength` must allow the longest accepted format: `+8801712345678` is 14 characters,
`+880 1712-345678` is 16.

## Trust and microcopy

- Under the button: reply time, "No spam", privacy policy link.
- Button names the outcome: "Get my free quote", "Request my callback".
- Use `method="post"`: GET puts names, emails and phone numbers in URLs, logs and analytics.
- Prefer invisible spam protection (honeypot field, time-to-submit check, Turnstile
  invisible/managed) over a reCAPTCHA checkbox.

## Tracking

Track `form_start` (first field focus), `form_error` (field + message),
`form_submit`, and thank-you page views. A big gap between start and submit means
friction inside the form; few starts means the offer or CTA is the problem.

## Check IDs from form_review.py

| Check | Severity |
| --- | --- |
| fields.count | medium (> max) / high (> max + 4) |
| fields.optional_unmarked, fields.none_required, fields.confirm_email | low |
| label.missing / label.placeholder_only | high / medium |
| autocomplete.off / autocomplete.missing | medium / low |
| type.email, phone.type_number, phone.type | medium / high / low |
| phone.rejects_valid / phone.strict_format / phone.pattern_invalid | high / info / medium |
| select.long | low |
| submit.missing / submit.generic | medium / low |
| privacy.note, method.get | medium |
| captcha.visible | info |

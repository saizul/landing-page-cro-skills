# Social proof and trust checklist

## Testimonials

- [ ] Full name (or first name + city for consumers), role and company
- [ ] Photo or company logo; video if available
- [ ] A specific result: number, timeframe, before/after
- [ ] Answers a real objection (price, time, risk, "is it for someone like me?")
- [ ] Written permission to publish name, photo and quote (keep it on file)
- [ ] Not edited beyond trimming; meaning unchanged
- [ ] Linked to the source (Google review, LinkedIn post, case study) where possible

### Collecting testimonials: 3 questions

1. What was going on before you worked with us?
2. What changed, and can you put a number on it?
3. What would you tell someone who is unsure about hiring us?

Send right after a success moment (delivery, first result). Offer to draft from their
answers and send for approval.

## Ratings and numbers

- [ ] Rating with source and count: "4.8/5 from 312 Google reviews"
- [ ] Numbers that are current and verifiable: customers, projects, years, countries
- [ ] Round down, not up ("1,200+" when you have 1,240)
- [ ] Review widgets load lazily and do not block the page

## Logos and press

- [ ] 4-6 recognisable client logos, with permission
- [ ] "As featured in" only for real coverage; link to the article
- [ ] Greyscale logo strip directly under the hero

## Guarantees and risk reversal

- [ ] Clear promise + timeframe + remedy ("Ranked on page 1 in 90 days or month 4 is free")
- [ ] No small print that cancels the promise
- [ ] Next to the CTA, not only in the FAQ
- [ ] Softer options: free trial, pay after delivery, cancel anytime, free first session

## Trust basics

- [ ] Real phone number, WhatsApp, email on the business domain
- [ ] Physical address or service area; map for local services
- [ ] Company/trade licence or registration number where customers expect it
- [ ] Privacy policy, terms and refund policy links
- [ ] HTTPS everywhere, no mixed content warnings
- [ ] Payment logos only where you take payment (bKash, Nagad, cards, COD)
- [ ] Security/certification badges only if real and relevant (ISO, PCI, partner status)

## Placement map

| Position | Proof |
| --- | --- |
| Next to hero CTA | rating line or customer count |
| Under hero | logo strip |
| After benefits | 2-3 testimonials, each tied to a benefit |
| Above the form | the testimonial that answers the biggest objection |
| Next to submit | guarantee, privacy line, reply time |
| Footer | contact details, address, licences, policies |

## Rules

- Never fabricate, merge or "improve" reviews; do not use stock photos for testimonials.
- Follow consumer protection rules on endorsements (disclose incentives and relationships).
- Only add Review/AggregateRating schema for reviews shown on the page and collected by
  you; self-serving review markup for your own business is not eligible for Google stars.

## Check IDs from proof_inventory.py

| Check | Severity |
| --- | --- |
| testimonials.missing | high |
| testimonials.anonymous | medium |
| testimonials.no_photos, testimonials.not_specific, testimonials.short | low |
| rating.no_count | low |
| proof.no_numbers | medium |
| logos.few | info |
| risk.no_guarantee | low |
| contact.missing | medium |
| contact.no_address | info |
| policy.privacy | medium |

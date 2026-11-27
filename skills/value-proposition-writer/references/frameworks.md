# Value proposition frameworks

Pick two or three that fit; each produces a different angle worth testing.

## Value proposition canvas (input, not output)

| Customer side | Your side |
| --- | --- |
| Jobs: what they try to get done | Product/service: what you offer |
| Pains: risks, costs, frustrations | Pain relievers: what removes them |
| Gains: outcomes they want | Gain creators: how you produce them |

Write down the top 3 pains in the customer's own words before writing any headline.

## Headline formulas

| Framework | Template | Example |
| --- | --- | --- |
| Outcome + timeframe | Get [outcome] in [time] | Get a tax-ready P&L in 48 hours |
| Outcome without pain | [Outcome] without [pain] | Hire senior developers without recruiter fees |
| X for Y | [Category] for [specific audience] | Bookkeeping for Dhaka restaurants |
| Problem first | Stop [pain] / Tired of [pain]? | Stop losing leads to slow replies |
| Problem - agitate - solve | [Pain]. [Cost of the pain]. [Fix]. | Leads go cold overnight. Every hour costs you sales. Reply in 5 minutes, automatically. |
| Before - after - bridge | From [before] to [after] | From 9-day month-end to 2 days |
| Number-led proof | [Number] [audience] [result] | 1,200 clinics book patients with us |
| Objection killer | [Outcome]. [Objection answered]. | Your website live in 7 days. Pay only when you approve. |
| Jobs to be done | The fastest way to [job] | The fastest way to send invoices from WhatsApp |
| Risk reversal | [Outcome] or [remedy] | Ranked in 90 days or the next month is free |

## Subhead jobs (pick one or two)

- Who it is for: "For clinics with 2-20 doctors"
- How it works: "Upload receipts from your phone; we do the rest"
- Why believe it: "Rated 4.9/5 by 212 owners"
- What it costs or what is free: "From $149/month. First month free."

## Writing rules

1. One idea per headline. If you need "and", the second idea belongs in the subhead.
2. Specific beats general: numbers, places, timeframes, named audiences.
3. Customer words beat company words: "you get" beats "we provide".
4. No jargon (`scripts/score_headline.py` has the list) and no unproven superlatives
   ("best", "leading"). If you are the best, show the proof instead.
5. Readable on a phone: under ~60 characters wraps to 2 lines at 32px.
6. Match the traffic source: the ad promise appears in the headline.

## Local and Bangla market notes

- A Bangla headline with English product names often reads more naturally than full
  translation ("মাসিক বুককিপিং, প্রতি মাসের ১০ তারিখের মধ্যে").
- Local trust signals: area served (Dhaka, Chattogram), bKash/Nagad/COD accepted,
  WhatsApp reply time, trade licence number.
- Prices in Tk (৳) pre-qualify visitors; "from ৳4,999" filters better than "affordable".

## What the score means

`score_headline.py` starts at 100 and deducts for: headline length (over 12 or under 4
words), length in characters (over 80), missing or overlong subhead, jargon (8 points
each, max 30), superlatives (5 each, max 15), nothing specific (15), more "we/our" than
"you/your" (10), no outcome verb (10), very long words (5), all caps (5), multiple "!" (5).
It cannot judge truth, relevance or brand voice.

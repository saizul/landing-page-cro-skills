# Page speed fixes for landing pages

## LCP image (usually the hero)

```html
<link rel="preload" as="image" href="/img/hero-1200.avif"
      imagesrcset="/img/hero-800.avif 800w, /img/hero-1200.avif 1200w" imagesizes="100vw">
<img src="/img/hero-1200.avif"
     srcset="/img/hero-800.avif 800w, /img/hero-1200.avif 1200w" sizes="100vw"
     width="1200" height="800" alt="Dashboard showing monthly profit" fetchpriority="high">
```

- Never `loading="lazy"` (or `data-src` lazy loaders) on the first-screen image.
- AVIF or WebP; aim for under 150 KB on mobile.
- CSS background hero images are found late: use an `<img>` or preload it.
- No sliders/carousels in the hero; pick the best slide.
- Text hero (no image) is often the fastest LCP of all.

## Render-blocking resources

- Scripts: `defer` for your own code, `async` for independent tags; move non-critical
  ones to the end of `<body>`.
- CSS: one combined stylesheet; inline critical above-the-fold CSS for very slow pages;
  `media="print"` stylesheets do not block.
- jQuery from a CDN, blocking in `<head>`, just for a slider or a smooth scroll: remove.

## Fonts

- Google Fonts URL with `&display=swap`; `<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>`.
- Better: self-host 1-2 WOFF2 files with `font-display: swap` (or `optional`), preload
  only the font used in the hero headline.
- Limit weights: 400 and 700 usually cover a landing page.
- Bangla text: a Bangla web font (e.g. Hind Siliguri, Noto Sans Bengali) can be large;
  subset it or use `unicode-range` so English pages do not download it.

## Third-party tags

| Tag type | Typical fix |
| --- | --- |
| Tag manager | keep one; audit tags inside it; remove paused/unused tags |
| Analytics | one analytics tool; async |
| Ad pixels (Meta, TikTok, LinkedIn, Google Ads) | via tag manager after consent; only pixels for active campaigns |
| Heatmap / recordings | one tool, sample traffic, only on pages under study |
| A/B testing (client-side) | async + anti-flicker timeout <= 1 s, or server-side/edge testing |
| Chat widget | load on first interaction or after 5-10 s; facade button |
| Consent banner | lightweight; reserve space to avoid layout shift |
| Video embeds | `loading="lazy"` or click-to-load facade (thumbnail + play) |
| Maps | static image linking to Google Maps, or lazy iframe |

Always ask who owns a tag before removing it; agencies and finance teams often rely on
pixels you cannot see in the page analytics.

## Layout shift (CLS)

- width/height (or `aspect-ratio`) on every image and iframe.
- Reserve space for cookie banners, chat buttons, review widgets and ads.
- Do not insert banners above the hero after load.

## Responsiveness (INP)

- Long tasks from tag managers and chat widgets hurt INP: delay them.
- Avoid heavy JavaScript on click of the CTA (validate forms lightly, submit fast).

## Measuring

- PageSpeed Insights: field data (28-day CrUX) + Lighthouse lab run.
- Chrome DevTools > Performance > "LCP" marker shows the LCP element.
- `npx lighthouse URL --preset=perf --form-factor=mobile --output=json` for CI.
- Compare conversion rate by device before and after; speed work is a means, not the goal.

## Check IDs from asset_summary.py

| Check | Severity |
| --- | --- |
| script.blocking | high (third-party, A/B, CDN library, ads, chat) / medium (first-party, analytics) |
| script.anti_flicker | high |
| script.third_party_count | medium (> 8) |
| script.duplicate_heatmap / ab-testing / chat | low |
| script.chat_eager, script.inline_size | low |
| css.blocking_count | medium (> 3) |
| font.display, font.face_display | medium |
| font.preconnect, font.preload_count, hints.preconnect_count | low |
| lcp.lazy | high |
| lcp.size | medium |
| lcp.priority, lcp.format | low |
| lcp.srcset | info |
| img.dimensions, img.lazy_below_fold | low |
| img.large_files, iframe.eager | medium |

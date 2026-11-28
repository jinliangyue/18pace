# 18pace · Half Marathon Pace Calculator

> Sub-1:50 half marathon pacing tools. Static HTML, plain CSS, vanilla JS. No build step, no backend.

**Live:** https://18pace.com (Cloudflare Pages, deploys from `main`)

---

## What This Is

Five indexable pages, each a working tool:

| URL | What it does |
|---|---|
| `/` | 1:50 pace calculator: per-km pace, 5K / 10K / 15K / 20K / 18K checkpoints, printable pace band |
| `/training-plan` | 12-week plan generated from the target finish time |
| `/heart-rate-zones` | Karvonen and Fox zone calculators |
| `/gel-nutrition` | Race-day gel and carbohydrate timeline |
| `/treadmill-pace` | Treadmill speed to outdoor pace converter |

Four P5.js sketches (`wave`, `pulse`, `ripple`, `noise`) ship as unreleased demos: `noindex`, not in
`sitemap.xml`, not linked from any real page.

## Why Sub-1:50 Specifically

Specificity beats generality. A page tuned to one target can show exact splits, race-day strategy and gel
timing for that target instead of a generic calculator. Every tool here assumes the runner has already
picked sub-1:50 and needs the detail generic calculators skip.

## Layout

```
18pace/
├── index.html              # calculator + strategy + printable pace band
├── training-plan.html
├── heart-rate-zones.html
├── gel-nutrition.html
├── treadmill-pace.html
├── wave.html pulse.html ripple.html noise.html   # unreleased demos (noindex)
├── assets/design-system.css                      # shared tokens, type, components
├── llms.txt · robots.txt · sitemap.xml
```

## Constraints

- Static HTML only: no React / Vue / Next / Svelte, no SSR, no build step, no backend, no database.
- Styling is `assets/design-system.css` plus per-page `<style>` blocks. There is no Tailwind CDN in the
  current files even though earlier notes said so.
- Fonts: Inter (body), JetBrains Mono (numbers). Palette: `#102A43` ink, `#42A5E8` accent, `#F7FAFC`
  background, `#D9E6EF` border. No gradients, no heavy shadows, no saturated red/green/yellow.
- Every page carries canonical, JSON-LD, Open Graph and the GA4 tag `G-W24L7KH2YL`.

## Deploy

`git push origin main` → Cloudflare Pages builds and serves https://18pace.com. That is the only deploy
path; `wrangler pages deploy` is retired (it lands on a Preview URL, not the custom domain).

## Status

See `../PROJECT.md` for the current data baseline, what changed in the 2026-11-28 pass, and the open
next steps.
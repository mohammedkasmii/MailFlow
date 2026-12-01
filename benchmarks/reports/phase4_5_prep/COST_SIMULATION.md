# Gemini cost simulation — ESTIMATES (not measured)

Prices verified 2026-12-01; Flash prices from 2027-01-01 (doubled). USD→MAD 9.855 (band 9.362–10.348). Token sizes are heuristic estimates; output 600 tokens, payload 500 tokens per e-mail, 30 days/month, +5 % retries/invalid, escalation 15 % (central).

## Compact prompt (preferred), monthly cost

| Mode | Cache | 50/day USD (MAD) | 100/day USD (MAD) | 200/day USD (MAD) |
|---|---|---|---|---|
| flash_lite_only | none | 7.71 (76) | 15.41 (152) | 30.82 (304) |
| flash_lite_only | plausible | 4.74 (47) | 9.47 (93) | 18.95 (187) |
| flash_only | none | 36.56 (360) | 73.12 (721) | 146.24 (1441) |
| flash_only | plausible | 21.71 (214) | 43.43 (428) | 86.85 (856) |
| flash_lite_with_escalation | none | 13.19 (130) | 26.38 (260) | 52.76 (520) |
| flash_lite_with_escalation | plausible | 7.99 (79) | 15.99 (158) | 31.97 (315) |

## Prompt variants, Flash-Lite only, 100 e-mails/day, no cache hit

| Variant | Fixed input tokens (est.) | USD per e-mail | USD/month | MAD/month |
|---|---|---|---|---|
| minimal | 4997 | 0.00357 | 10.71 | 106 |
| compact | 9975 | 0.00514 | 15.41 | 152 |
| complete | 36630 | 0.01353 | 40.60 | 400 |

## Flash at December 2026 prices (before the 1 January 2027 increase), compact, no cache

| 50/day USD | 100/day USD | 200/day USD |
|---|---|---|
| 18.28 | 36.56 | 73.12 |

## Separate document analysis (20 % of e-mails, one 3-page PDF each)

| Model | 50/day USD (MAD) | 100/day USD (MAD) | 200/day USD (MAD) |
|---|---|---|---|
| gemini-3.5-flash-lite | 0.66 (7) | 1.32 (13) | 2.64 (26) |
| gemini-3.8-flash | 3.23 (32) | 6.46 (64) | 12.92 (127) |

## Explicit context caching break-even (compact prefix kept 24 h/day, 100 % hit while cached)

| Model | Volume/day | Monthly saving USD | Monthly storage USD | Net USD |
|---|---|---|---|---|
| gemini-3.5-flash-lite | 50 | 4.04 | 7.18 | -3.14 |
| gemini-3.5-flash-lite | 100 | 8.08 | 7.18 | +0.90 |
| gemini-3.5-flash-lite | 200 | 16.16 | 7.18 | +8.98 |
| gemini-3.8-flash | 50 | 20.20 | 7.18 | +13.02 |
| gemini-3.8-flash | 100 | 40.40 | 7.18 | +33.22 |
| gemini-3.8-flash | 200 | 80.80 | 7.18 | +73.62 |

Explicit caching is only documented for the GenerateContent API (the Interactions API supports implicit caching only), so using it would change the adapter's endpoint; implicit caching has no storage fee but is best-effort. Neither has been measured.

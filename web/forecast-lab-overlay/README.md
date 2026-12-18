# Forecast Lab overlay (2026-12-18)

This is an incremental, front-end-only overlay on the exact existing production Vercel source deployment `dpl_4yhSw8vShFEeiS8XeLe16PySiVLb`. It is not a complete frontend repository; the original production source synchronization is still pending. The deployment manifest references all unchanged source files by their exact SHA-1. Only react/index.html is changed; the six public assets are added.

## Data contract
- /research-lock-2026-12-18.json is a byte-for-byte copy of the committed immutable research lock (SHA-256 545c4766ccecdb7eb636af60e982c38cb69c5096825b25392e696c468c6ff3a7). All 36 locks precede their recorded kickoffs.
- /research-phase-probabilities.json maps all 36 prior phase research probabilities from the archived phase report after checking exact matchup orientation and forecast margin.
- /api/overview is the original score ledger endpoint; the page does not write to the backend. Grades only post games with finite final scores, matching IDs, and matching kickoff. Neutral-site reversed order is normalized, otherwise mismatches excluded. No future predictions recomputed.
- UI computes matched final MAE, RMSE, win accuracy, Brier and expanded 80% interval coverage; when none are final, metrics are unavailable. Scores refresh once per two minutes when visible or by explicit refresh.
- Run `node test.cjs` from this directory. Synthetic scores and a deliberately mismatched ID test rendering, metrics, filter, timestamps and exclusion; never ship those fixtures as real outcomes.
- Public page: /research-forecasts.html; navigation module adds a Forecast Lab link to the existing site's Research navigation.

## Deployment
Preview `dpl_8dLRVWq26xtw2WXYrZ3orAGRqMAJ`; production build `dpl_EUdZmJ6zsEtp8d9uf7N7N2jDpapA` initiated 2026-12-18. The production file includes tested timestamp normalization. No production model, historical lock, DB records or cron schedule modified. No merge of the separate model research PR.

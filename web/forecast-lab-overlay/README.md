# Forecast Lab overlay (2026-12-18)

Incremental frontend-only overlay on production source deployment `dpl_4yhSw8vShFEeiS8XeLe16PySiVLb` (original-source-manifest.json). The complete production source is still not synchronized. Only react/index.html changes (SHA-1 ead168c9b99fb1d1eb36d95a0fa58626acd18695). The editable assets in react/public are inputs to build_inline_lab.py, not separately deployed files. The Dockerfile explicitly copies react/index.html, jsx, css, mjs and package.json, not react/public; a READY preview showed missing public assets. The first production build was canceled before release. The corrected single-file packaging embeds the same lab HTML, CSS, JS, lock JSON and phase probability archive. A same-origin iframe separates the lab styles from the existing React application, accessible via /research-forecasts.html using Nginx's existing SPA fallback. Existing app navigation receives the Forecast Lab link only on non-lab pages.

## Data
- Exact original lock JSON embedded, SHA-256 545c4766ccecdb7eb636af60e982c38cb69c5096825b25392e696c468c6ff3a7. All 36 locks precede recorded kickoffs.
- All 36 phase-model win probabilities retrieved from the archived phase report and checked against exact matchup orientation and margin.
- Existing /api/overview score ledger; page does not write to backend. Grade only final games with matching IDs, kickoff, and finite scores. Neutral reversed order is normalized, other mismatches excluded. No reforecasting.
- Matched-final MAE/RMSE, win accuracy, Brier, expanded 80% interval coverage; unknown until finals are available. Refresh every two minutes when visible and on manual action.
- Test `node test.cjs` verifies synthetic grade, identity, count, filter, details and timestamp; embedded script and entry route separately exercised via Node VM. No synthetic result is stored or served.

## Deployment
First preview `dpl_8dLRVWq26xtw2WXYrZ3orAGRqMAJ` built but did not include public assets. First production build `dpl_EUdZmJ6zsEtp8d9uf7N7N2jDpapA` canceled. Corrected inline production build `dpl_2pP8vpB2k1Ae2wsygrUYFmkeb1ep` initiated 2026-12-18. No production model, DB record, historical lock or cron schedule modified. Separate model research PR stays draft.
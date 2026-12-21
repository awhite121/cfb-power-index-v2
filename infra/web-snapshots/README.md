# Scheduled website snapshots

The existing Python forecasting engine and Supabase ledger remain authoritative. The React frontend reads a persistent, read-only snapshot of the home overview, official postseason bracket and polls from Supabase. The Model Center continues to read its live matched-game ledger directly. A scheduled Edge Function computes public snapshots using the existing engine only when the published game or forecast revision changes, or when the cached result is nearing expiration.

## Deployment

- SQL schema and restricted RPCs in `snapshots.sql`.
- Edge Function `cfb-web-snapshots` from `worker.ts` using existing worker-token authorization. Deploy with JWT verification disabled because the function validates the existing worker token before any work. The service role is provided by Supabase at runtime.
- `schedule.sql` checks for due snapshots every 10 minutes. Overview and postseason snapshots expire after 30 minutes around games and 180 minutes outside games. Polls expire after six hours. A revision change can trigger an earlier update. Final scores from postseason games must match known database finals before a snapshot can be published.
- `browser.js` fetches fresh snapshots with the existing public Supabase publishable key. Invalid, expired or unreachable snapshots fall back to the original API. Only three exact public GET routes are intercepted. The original forecast and refresh endpoints continue to work.
- Apply `patch_index.py original-index.html output-index.html` to the existing deployed React index, then deploy the updated index and `cfb-nginx.conf` in the existing container.
- `cfb-nginx.conf` provides a bounded 30-second cache with request coalescing on six public read routes. Worker and mutation endpoints are uncached. Explicit worker refresh requests bypass the cache.
- `refresh-worker.ts` is the revised existing `cfb-refresh` Edge Function. It allows more time for cold connections, validates both candidate feeds before accepting a snapshot, and preserves all baseline model validation, lock and supplemental ingestion logic.

## Validation and rollback

Run `node test_browser.cjs` for fresh, expired, failed, protected and concurrent request behavior. Test the worker with the existing authenticated schedule and confirm successful snapshots and matching finals. Exercise the home, bracket and Model Center in a preview before deploying production.

The snapshot SQL and storage are additive. Roll the frontend back to the prior Vercel deployment if needed; the prior version reads the original endpoints. Pause only the new snapshot job if necessary using `select cron.unschedule('cfb-web-snapshots-26');`. Do not drop the original game or prediction tables.

The Python computation engine is still hosted in the original Vercel container and scheduled workers invoke it. The three main frontend reads now bypass that engine when snapshots are current. Per-team and matchup detail computations still use the existing Python API. Observability should compare actual route invocations, duration and error rates over comparable periods before attributing savings.

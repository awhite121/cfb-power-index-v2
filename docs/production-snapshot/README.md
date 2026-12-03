# Production deployment inventory

Live application: https://cfb-power-index-live-2026.vercel.app/

Production deployment: [dpl_DkezxboywUY8ufG1C9N2KHHqp9D9](https://vercel.com/awhite121s-projects/cfb-power-index-live-2026/DkezxboywUY8ufG1C9N2KHHqp9D9)

Recorded December 3, 2026. Base research commit: `0f74d82969595a497c4191f8dbdbe7b42bc5df9d`.

This is a **partial, non-buildable archival snapshot**, not a new deployable application. The six files alongside this document were retrieved in full from the live deployment. The Vercel integration truncated larger source files, including frontend components, model modules and compressed build overlays. Those incomplete files have intentionally not been committed. Credentials, database contents and private environment variables are excluded.

The deployed container builds React with Vite, installs the Python dependencies, overlays analytics modules on the pinned base commit, runs validation and personnel tests, serves the React bundle through Nginx, and routes JSON requests to Python services. The Supabase database and Edge Functions are independently managed cloud resources.

## Full deployment source inventory

| Deployment path | Vercel file identifier | Status |
| --- | --- | --- |
| `Dockerfile.vercel` | `7e7e6f08b498ce8b4d72001f42062adaf39b90ee` | Not archived; full export needed |
| `api_extensions.py` | `465c553001420366357075901ef092af01fe7ea3` | Not archived; full export needed |
| `api_patch.py` | `546e991a94000788eaa620d29abbead22c62ecb0` | Not archived; full export needed |
| `cfb-core.b64` | `4faa509bdff44e0cb6804d45fc742e204a9d7018` | Not archived; full export needed |
| `cfb-nginx.conf` | `d9d49272244172ad6868cfeba4163640e77424fd` | Archived in full |
| `cfb_feed.py` | `eebaaf688f943320edfe1e7e58aa651ec44e7abd` | Not archived; full export needed |
| `cleanup_patch.py` | `d1c85fa195c21010e7b4e9910f400583dbf09a86` | Not archived; full export needed |
| `final_api_patch.py` | `d6483c72ef9b22e17b70b4e9ed4964059b36693c` | Not archived; full export needed |
| `game_personnel.py` | `9640363baf86c54fdc343992b25c222123260f85` | Not archived; full export needed |
| `improved_availability.py` | `8492dc351add17a593621ba635e1f6434290a8ef` | Not archived; full export needed |
| `operations_api_patch.py` | `b5fc7e48157d8cc059cc4433126bb93d3551c94b` | Not archived; full export needed |
| `personnel_patch.py` | `19d4fb13ad8a9473b41447124faec2305b31319e` | Not archived; full export needed |
| `personnel_polish.py` | `a2e43bb339ad6b0bb9d63932ca6a02c95d528be3` | Not archived; full export needed |
| `platform-upgrade.b64` | `7300134fcb625afefc92b655bb2c6255cdc55119` | Not archived; full export needed |
| `react/analytics.css` | `b0e28373464cf51eaf5c2a06ce84d980a2825af9` | Not archived; full export needed |
| `react/analytics.jsx` | `a2e5627aceedbe9c91b5e6f047dd5b424168c9c3` | Not archived; full export needed |
| `react/extra.jsx` | `7f4d74fa4274370463071eb8ca6cc18b052822e8` | Not archived; full export needed |
| `react/final_patch.mjs` | `515cb4e6f415fe01199a5a864cec6be1bf2a86b0` | Not archived; full export needed |
| `react/index.html` | `08468a3b2aeffede74595536a9d2dbb3e31ce3fd` | Archived in full |
| `react/operations.jsx` | `7f88bc6f0b97dffd7a158a03b4139b4d759a9e26` | Not archived; full export needed |
| `react/operations_patch.mjs` | `666506a7b9dae1af3a9c43889957a39ff87f8ef7` | Not archived; full export needed |
| `react/package.json` | `6559d717f0efb7da1d69ec02cca7be6827a14bf8` | Archived in full |
| `react/patch.mjs` | `19784e4fd2c6aec273173c037d937d8986957984` | Not archived; full export needed |
| `react/src.jsx` | `06978da789a4273f4a93d0be7d753186c2ad6c05` | Not archived; full export needed |
| `react/style.css` | `fbf358679a7ad896cfcc404d8dca7e6582e94ec4` | Not archived; full export needed |
| `react_api.py` | `d679305de13e81626eaeb7c4f04000ed28143e53` | Not archived; full export needed |
| `reconcile_upgrade.py` | `4fcb82159c841a2d049d61b574751975f48493b0` | Not archived; full export needed |
| `repair_ops_adapter.py` | `7bc5553a39b15f5e67abfdc2e58f1396f78ce8f0` | Archived in full |
| `research-upgrade.b64` | `a07a4239d6ff10da1b8c4505067ba7721a06983e` | Not archived; full export needed |
| `roster_fix.py` | `4dc98d1187019b028e4e0ad65a6a622063eae2be` | Not archived; full export needed |
| `start.sh` | `93b34ff6de9fec98a3ab8eb762f57075472fac36` | Archived in full |
| `test_native_analytics.py` | `39b034ce5a7f4aaa93ad19a0916c57357b7d81ba` | Not archived; full export needed |
| `test_personnel.py` | `f55e4da26622027853c82ac7f8b748543fe3aa37` | Not archived; full export needed |
| `test_verified.py` | `6a6e2be191c3fb383754c722ae7af192f95f62bf` | Not archived; full export needed |
| `vercel.json` | `1ef6512e58ee0494d030bf2abc528b589fa39a91` | Archived in full |
| `verified_roster.py` | `c456c261fd1915938fb543d791b2a8831580dd2c` | Not archived; full export needed |
| `verify_personnel_live.py` | `16b9a4c273e6c3864e1be23483b5df3b6b4af769` | Not archived; full export needed |

## Source synchronization checklist

1. Export the full source files from the Vercel deployment, preserving relative paths.
2. Inspect and remove any credentials, private data, and environment secrets before committing to this public repository.
3. Extract the three compressed source overlays into a reviewable source tree; preserve their build order and tests.
4. Export sanitized Supabase migrations and Edge Function source separately, without live credentials or subscriber records.
5. Build and test from a clean checkout, compare API contracts and model results with production, then connect the verified repository to the Vercel project.

The original Streamlit code remains intact. No production routing or deployment was modified by this documentation update.

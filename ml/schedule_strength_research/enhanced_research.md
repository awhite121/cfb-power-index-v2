# Possession, QB continuity and recruiting: December 18, 2026
Research only. No production forecast or existing lock changed.

## Reproduction
Start with Stage 3 `diagnostic_features.json` and its frozen game/advanced inputs (see prior README/diagnostic audit). Download the following archives into data/ for 2022–2026 from https://github.com/sportsdataverse/cfbfastR-cfb-data/tree/main/cfb:
- adv_drives/parquet/adv_drives_YEAR.parquet -> data/drives_YEAR.parquet
- adv_passing/parquet/adv_passing_YEAR.parquet -> data/passing_YEAR.parquet
- copy ../../data/raw/2022_2026_recruiting.csv to data/recruiting_archive.csv (actual archive only contains 2022–25).

Check `sha256sum -c enhanced_data_hashes.sha256`; the mutable source may have changed since retrieval, so do not claim exact replication if any hash differs. Requires numpy, pandas, pyarrow, scipy, scikit-learn. Run:
```bash
OPENBLAS_NUM_THREADS=1 python possession_qb_features.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python enhanced_model.py
```
Do not rerun the lock script on existing data to backdate or replace the committed lock. It requires fresh canonical pregame exports and opens output with exclusive creation. Archive forecasts are research only.

## Features and timing
- Drive rows matched to the frozen completed schedule and advanced team-game scores; both teams required. Points per recorded drive includes all scoreboard points, not solely offensive scoring. Two-way offense-defense shrinkage (four pseudo-games, recency half-life 8 weeks), average predicted possessions, EPA and yards per drive, field position and pace/rating interaction. No actual upcoming game drive data.
- Prior-game passer EPA/attempt, last-three-game leader attempt share, and prior-year team passing-attempt overlap. A name-based returning-passer proxy, not verified starting QB identity, transfer history or full returning roster. No future lineup or WPA/spread values.
- Prior recruiting classes only, recency-weighted within up to four years, standardized by class; 2022 missing, both teams required. Not verified historical snapshots, no 2026 class, no actual talent/transfer roster and limited prior years. Missing differences zero rather than treating absent team as poor.
- Target features use prior weeks with a conservative four-hour time buffer. Fold labels use earlier seasons/weeks; the preexisting feature sets and 2026 replay are reused. Model selection uses 2023–25 only, 71 candidate configurations incl prior plus convex blend weights. Both historical selection and the reused 2026 evaluation are exploratory. The probability model conditional on predicted margin, pace, cross-conference and evidence fits residual scale on 2023–24, calibrates empirical residuals on 2025; point model selection also used 2025, so coverage is approximate rather than independent conformal guarantee. A simple constant residual distribution is the predeclared primary, conditional interval shadow.
- Availability gate: 0/36 games with two complete verified team reports before lock/kickoff. No injury adjustment; missing is unknown. Not a player availability model.

## Results
| Model | 2023–25 OOF tuning MAE (2094) | 2026 all (678) | 2026 matched (213) |
|---|---:|---:|---:|
| Deployed headline | — | — | 12.14665 |
| Prior phase challenger | 12.40904 | 11.92606 | 11.61261 |
| Expanded challenger | 12.38450 | 11.92514 | 11.68479 |

Early weeks: recruiting-only group addition, grouped ridge alpha .05, 100%. Late: 50% prior phase challenger + 50% expanded hybrid ElasticNet alpha .02, L1 ratio .75, with drive and QB feature groups. These are selected on historical OOF only. Historical gain 0.025 points is tiny; matched 2026 worse by 0.072; week-block paired 95% interval vs prior +0.040 to +0.155 (only five week blocks, exploratory). Against deployed −0.462 points, CI [−0.891,+0.263]. Prior phase remains preferred research challenger. Do not promote either without genuinely prospective validation.

2026 all: 80% constant interval coverage 80.38%, mean width 39.08 points; 95% coverage 95.58%, width 62.06. Conditional interval 80.53% / 39.27 and 95.43% / 62.00. No meaningful precision gain from conditioning and no independently established betting edge. Conditional Brier .19148 vs constant .19154; point-model Brier .19173. Approximately 29% of matched MAE loss is in worst decile; roughly 49% of squared loss. Neither added features nor penalty tuning eliminates large misses.

## Prospective test
`prospective_lock_2026-12-18.json` created before kickoff, 36 future canonical games, including four first-round CFP games; two started/completed excluded. Actual existing headline baseline prediction IDs/timestamps, phase margin, expanded margin, probabilities and 80/95 intervals frozen. No locked predictions are overwritten. Grade with:
```bash
python grade_enhanced.py prospective_lock_2026-12-18.json canonical_final_scores.json
```
Use final-score export of cfb.games: game_id, status, home_id, away_id, kickoff, home_score, away_score. Only final games count; mismatched team IDs or kickoff cause an assertion. Reports MAE/RMSE, winner accuracy, Brier and 80% interval coverage. A synthetic grading test and compile checks passed; actual grading waits for games. No sportsbook pricing or ATS validation; no wagers.

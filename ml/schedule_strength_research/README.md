# CFB schedule-strength challenger — 2026-12-17

Research-only branch. No production forecasts, ratings, tournament simulations, existing locked predictions, database records, or deployment settings were changed. All data are public game/advanced logs plus a read-only snapshot of this project's recorded replay.

## Results
- 3,393 eligible completed games across 2022–26 (2022: 621, 2023: 685, 2024: 700, 2025: 709, 2026: 678); 2022 is a cold start with zero prior-year rating, and subsequent seasons use the preceding season.
- 2022–23 initial training, 2024–25 rolling season-held-out tuning (1,409 games), 2026 retrospective evaluation. Features computed strictly from earlier weeks with a four-hour completion buffer. Postseason games are pooled as week 16 to keep same-bowl-period results out of the forecasts. No 2026 result was used to select the model or mixture, although 2026 was already examined in prior project research.
- Stage 1: 72 ridge, Huber and gradient-boost configurations, plus 66 convex-mixture candidates. Stage 2: 42 original-PI and rating variants plus 21 direct PI weight candidates. Selected by 2024–25 MAE alone. The selection is 95% stage-1 blend (20% scoring ridge alpha .01, 20% scoring/rating ridge alpha .0001, 60% ratings Huber epsilon 1.15 alpha .001) and 5% original PI. Alpha is normalized by mirrored training sample count. Huber is robust to large misses; no coefficient or result is hand-adjusted for Texas.
- Original PI calculation recovered from prior deployment archive: clipped score-margin regression, fixed FCS rating -16, home advantage +2.4, decreasing ridge prior and small regularizer, points rounded to two decimals. Historical July preseason ratings were not available, so replay uses zero prior; this is a reconstruction, not a claim that historical live forecasts were stored. The Texas forecast reproduces the displayed +16.8 exactly.
- Identical 213-game late-2026 replay (one neutral-site game with verified reversed home/away IDs was reoriented): existing ensemble MAE 12.14665; selected rolling challenger 11.69082 (-0.45583, 3.75%); RMSE 15.9058 -> 15.4844; Brier .1980 -> .1871; winner accuracy .7324 -> .7230. Game-level bootstrap difference 95% CI [-.8693,-.0588], five-week block bootstrap [-.8130,+.1377]. Week-level interval includes zero and neither interval accounts for all selection/multiple-testing uncertainty. Do not promote on this evidence alone.
- On 52 games defined in advance using reconstructed PI absolute margin >=14: average absolute forecast margin 14.23 -> 17.25; MAE 13.45 -> 12.69. This supports less aggressive favorite compression, but it is an exploratory subgroup.
- Direct PI gets only 5% weight. Its pure replay MAE was 12.34; excluding PI from the blend yielded matched MAE 11.68, versus 11.69 with PI. This marginal difference does not establish standalone PI inclusion adds predictive value. The 5% weight was selected strictly on 2024–25 tuning, not 2026 results.
- Conference-aware rating model estimates conference strength from prior results, not a hardcoded SEC bonus. The reduced rating set tests omission of current hierarchical features, not an isolated pure conference ablation (the prior-year rating also uses partial pooling). Boise's raw offensive EPA gap was -0.26 Texas perspective, already adjusted to -0.118. Ratings evidence and tuning support investigating score and schedule strength in addition to EPA.
- Availability coverage: two complete official team reports for one game (as of 2026-12-17); not enough historical pregame timestamps to safely train injury/QB/opt-out adjustments. No fabricated values.

## Reproduce
The research scripts import the existing `ml/advanced_learning.py` from the parent directory. From repository root:

```bash
cd ml/schedule_strength_research
python -m pip install numpy pandas scipy scikit-learn pyarrow
bash download_data.sh
# Verify source hashes; if public data were revised the hashes are expected to fail.
sha256sum -c data_hashes.sha256
export PYTHONPATH=..${PYTHONPATH:+:$PYTHONPATH}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python build_challenger.py
python tune_challenger.py
python power_index_replay.py
python test_pi_blend.py
```

`challenger_report.json` records first-stage metrics; `power_index_blend_report.json` is the final research report. The first-stage report drops a reversed neutral-site game; the final comparison reconciles it using canonical team IDs, so its 213-game figures are authoritative. `data/current_replay*.json` are sanitized public-sports projections/results from the existing project, used only for a comparison, not selection or training. Both reports also include first-round/other scheduled matchup estimates; they are research predictions, not published locks or market odds. `current_recipe` in first-stage future records is a same-recipe re-fit for context only, not a recorded production forecast and not used in selection. Use the final report for pre-week-locked estimates.

Next: log new version prospectively without changing headline forecasts; grade after future games, monitor scoring and calibration, check sample and week-block uncertainty, and require independent confirmation before promotion. Add verified timestamped two-team personnel reports when sufficient history exists. Do not claim a spread-market edge without archived closing lines and prospective ATS evaluation.

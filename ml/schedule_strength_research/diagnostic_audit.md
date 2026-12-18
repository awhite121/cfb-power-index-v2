# Collinearity, bias/variance and loss audit — 2026-12-17

**Research only.** This is a continuation of the open draft schedule-strength challenger PR. No production data, forecasts, model registry, deployment, or locked predictions are modified.

## Protocol

- 3,393 completed eligible games, 29 initial input columns, 2022–2026. Identical source hashes and the 213-game recorded late-season 2026 reference from the preceding research. One neutral-site orientation is reconciled with canonical team IDs, not using labels to select orientation.
- All features are recomputed using games strictly before each target week, including four-hour completion buffer, current-season known conference affiliations, and prior-season ratings. First season's prior is zero. The new features include robust capped margin ratings, prior-season partial pooling, recency, opponent-adjusted scoring offense/defense and rest-day gap. No player-availability data.
- 118 diagnostic configurations (ridge, smooth absolute-error optimization, robust Huber IRLS, Elastic Net and train-fold PCA regression); 91 phase regularization candidates including 75 new grouped-penalty configurations and 16 prior-stage choices. For every fit, scalers, PCA and model parameters train only on past games. Unsigned context appears only through signed interactions. Stage 1/2 selection uses 2,094 rolling forecasts from 2023–25; 826 are weeks 11+. New phase-specific model uses early weeks <11 and late weeks >=11. The exact cutoff is a research design choice. Prior challenger already used 2024–25 for selection; historical comparison and nested diagnostics are conditional on the candidate menu and prior research, not fresh independent tests.
- 2026 data had already been examined in earlier stages and is used only for retrospective replay, not configuration selection. No automatic promotion. Week-block bootstraps are based on a few correlated weekly groups and don't account for the complete model search; uncertainty may be larger.
- Some exploratory low-penalty elastic fits warned about convergence. The selected late Elastic Net converged on all chronological historical and replay folds.

## Results (exact same 213 games)

| Model | MAE | RMSE | Accuracy | Brier |
|---|---:|---:|---:|---:|
| Recorded production | 12.14665 | 15.90581 | 73.24% | 0.1980 (stored prior report) |
| Previous challenger | 11.69082 | 15.48436 | 72.30% | 0.18713 |
| First diagnostic, all-season | 11.76253 | 15.39957 | 73.24% | 0.18666 |
| Selected phase-specific | 11.61261 | 15.30813 | 73.24% | 0.18576 |

The previous challenger Brier here uses 2023–25 rolling calibration; its original report used 2024–25 fixed-season calibration (0.18711). Margin metrics exactly reproduce the earlier benchmark.

Phase-specific improves MAE 4.40% vs production, 0.67% vs prior challenger. Week-block delta CI vs production [-0.9373,+0.1078]; vs prior challenger [-0.1361,+0.0340]. Both include zero. On all 678 completed 2026 rows, MAE 12.06137 -> 11.92606, accuracy 69.76% -> 71.09%. Historical late 826-game tuning MAE 12.40266 -> 12.35057; pooled 2,094-game historical tuning MAE 12.55468 -> 12.40904.

Early model is grouped ridge, normalized alpha 0.03, family-size penalty, 3x interaction multiplier. Late model is Elastic Net, alpha 0.05, l1_ratio 0.75, RMS scaling fitted on training only, 19 signed input variables, 18 nonzero pre-bowl coefficients. Late model is selected on pre-2026 late-week chronological predictions. Stage-2 all-season model does not improve the late replay. Nested historical selection improves 2024 late MAE but worsens 2025 late MAE; results are mixed. Conditional phase-specific differences on 11 interconference games are too sparse to establish playoff transfer quality.

## Multicollinearity / bias / variance

Prior 29-feature standardized matrix on 2,715 games (2022–25) has rank 28. Exact identity: home rating proxy = hierarchical rating + 2.4 * home venue, so the three associated VIFs are infinite. Team rating VIF 119.0; recent rating 90.4; offensive EPA 30.8; defensive EPA 30.7; Power Index 24.3. Removing the redundant proxy reduces standardized condition number from 5.76e15 to 42.92. Other correlations remain. Highly correlated features make standalone coefficient attribution unstable, not necessarily predictions bad.

Augmented full ridge training/rolling validation MAE by normalized alpha: 0.0001 (12.3519/12.6555), 0.003 (12.3572/12.6292), 0.03 (12.3839/12.5561), 0.15 (12.4307/12.4941). Stronger regularization sacrifices fit in exchange for better validation MAE, a sign of overfit at weak penalties. Two-feature rating+venue baseline train 12.8373, validation 12.7021, matched 12.1240; underfits relative to richer model. Train and roll validation differ in sample composition, so gaps are descriptive rather than a formal decomposition.

60 season/week-block bootstrap fits, frozen at beginning of week 11: mean prediction SD weak full ridge 1.355; heavily regularized full ridge 0.935; deduplicated rating ridge 0.457; previous challenger 0.564; selected late Elastic Net 0.881. The new model is not lower-variance than our previous challenger; its benefit is modestly improved error/ranking tradeoff. Bootstrap SD measures fitting instability, not irreducible game uncertainty.

## Loss localization

Prior challenger median error 9.21, 90th percentile 25.89, top error decile contributes 29.1% of absolute loss and 48.7% of squared loss. Phase model median 9.44, p90 26.42; top decile 29.0% absolute / 48.8% squared. Actual 28+ margin games (33 of 213) contribute ~31.9% of phase absolute loss; MAE 24.69 -> 23.89. This is a postgame diagnostic, not a forecast feature. Main large-error examples and paired records are in JSON. Close games defined by forecast spread 0–7 (102 games) still have MAE 11.41 -> 11.42; major improvements are harder than tuning alone. 14–21 forecast spread subgroup 14.59 -> 14.11; 21+ subgroup 12.48 -> 11.87.

Historical late ablation (keeping parameters fixed): removing all rating features worsened MAE by .360; venue .154; adjusted scoring .037; interactions .039. Removing standalone scoring margin or net EPA barely changes historical validation (improvement .0015/.0059), evidence of redundancy, not a significant incremental effect. Opponent and conference rating features are pooled; individual coefficients are not causal feature importance.

Training-window sensitivity: one/two/three/four prior seasons plus earlier 2026 weeks -> matched MAE 11.6745/11.5901/11.5849/11.6126. 3 and 4 years tie on 2023–25 late tuning, because at most 3 prior seasons can exist in those folds. Three-year cap is a diagnostic candidate, NOT a separately confirmed improvement. Keep primary result 11.6126, not a selected minimum from 2026.

## Reproduce

From ml/schedule_strength_research, after following the original README to build challenger_features_pi.json:

```sh
export PYTHONPATH=..${PYTHONPATH:+:$PYTHONPATH}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python diagnostic_features.py
python diagnostic_tuning.py
python phase_regularization.py
python phase_audit.py
```

- diagnostic_report.json: correlation/VIF, hyperparameter ranking, train vs validation, error tails, bootstrap.
- phase_regularization_report.json: phase selection, history, metrics and pre-week locked estimates.
- phase_audit_report.json: exact paired reference, ablation, sample-window sensitivity, fit instability, convergence and coefficients.

The 2026 first-round estimates are research forecasts, not deployed production locks. Future work: prospective benchmarks, timestamped personnel/QB data, outcome-independent uncertainty intervals, archived market lines if ATS evaluation is desired. Do not tune on the playoff games before grading the already recorded forecasts.

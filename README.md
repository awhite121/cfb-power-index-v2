# CFB Power Index

Independent college football intelligence, predictive analytics and model research.

[![Live application](https://img.shields.io/badge/Live%20application-CFB%20Power%20Index-C8AA6E?style=for-the-badge&logo=vercel)](https://cfb-power-index-live-2026.vercel.app/)

**[Explore the live platform →](https://cfb-power-index-live-2026.vercel.app/#home)**

CFB Power Index is a full-stack college football analytics platform that combines current-season results, independently engineered ratings, matchup forecasts, playoff simulations and transparent statistical validation.

## Product

| Area | Capabilities |
| --- | --- |
| Overview | Current-season rankings, results and upcoming matchups |
| Rankings | Independent Power Index, AP Top 25 and ESPN FPI |
| Teams | Schedules, rating breakdowns, efficiency, observed starters, rosters and reported availability |
| Matchups | Win probabilities, projected margins, game details and custom game predictor |
| Playoffs | Committee-aware 12-team bracket projections, championship scenarios and title probabilities |
| Research | Opponent-adjusted metrics, model validation, calibration, prediction history, transfer analysis and pipeline health |

## Architecture

```mermaid
flowchart TD
    A[ESPN and SportsDataverse] --> B[Python ingestion and feature engineering]
    C[CFP committee rankings] --> B
    B --> D[Ratings, ML and Monte Carlo simulation]
    D --> E[(Supabase PostgreSQL)]
    D --> F[Python JSON API]
    E --> F
    G[Scheduled refresh and training workers] --> E
    F --> H[Nginx / Vercel container]
    H --> I[React + Vite website]
```

**Stack:** React 19, Vite, JavaScript, Python 3.12, pandas, NumPy, SciPy, scikit-learn, Docker, Nginx, Vercel and Supabase PostgreSQL.

## Modeling and feature engineering

The production in-season composite rating is separate from the predictive rating used for game projections.

| Ranking component | Weight |
| --- | ---: |
| Opponent-adjusted performance | 48% |
| Strength of record | 22% |
| Quality wins | 12% |
| Recent form | 8% |
| Scoring offense | 5% |
| Scoring defense | 5% |

Game projections use predictive point-rating differences, a 2.4-point home-field adjustment (zero at neutral venues) and a normal margin distribution with standard deviation 16.5 points.

Research models incorporate opponent-adjusted EPA, success rate, passing/rushing efficiency, explosiveness and yards per play. Ridge regression and gradient boosting are evaluated using chronological holdouts and matched games.

### Model validation

December 3, 2026 snapshot: 1,577 matched holdout games across 2024–2026.

| Model | Margin MAE | Brier score | Winner accuracy |
| --- | ---: | ---: | ---: |
| Production Power Index | 12.884 | 0.1961 | 69.56% |
| Adjusted + passing ridge challenger | 12.625 | 0.1934 | 70.83% |

The advanced challenger is exploratory, not promoted: its multiple-comparison-adjusted p-value for margin improvement is approximately 0.106. Historical replays are distinct from genuinely recorded pregame forecasts.

## Data engineering and operations

- ESPN: schedules, scores, rosters, statistics and external polls.
- SportsDataverse: ESPN-derived historical and current-season advanced game logs.
- CFP: committee rankings and postseason scenarios.
- CollegeFootballData: archived transfer and recruiting data.
- Supabase: timestamped predictions, rankings, game outcomes, model evaluations, retraining records and weekly reports.
- Scheduled workers: three-hour refresh, weekly scoring-calibration retraining and report generation.

## Current limitations

The reviewed production snapshot contains 902 game records and 124 ranked teams versus 138 teams in the FPI feed. Sun Belt coverage, conference championship scenario completeness, havoc coverage and availability reporting remain incomplete. The live 2027 transfer feed requires credentials and email delivery requires a verified sender. Injury-impact coefficients are not yet fitted. CFP selection is a heuristic, not an official or historically calibrated committee model. Prospective evaluation was still awaiting completed games at the review date.

## Repository and deployment

[Production deployment inventory and recovered configuration](docs/production-snapshot/README.md).

[Live React application](https://cfb-power-index-live-2026.vercel.app/). The deployment inventory documents the current production configuration. Full production source synchronization is pending.

## Author

Andrew White — MS in Business Analytics, University of Texas at Austin, McCombs School of Business.

[Portfolio](https://andrewwhitedata.com) · [GitHub](https://github.com/awhite121)

Independent analytics project; not affiliated with ESPN, the CFP or the NCAA.

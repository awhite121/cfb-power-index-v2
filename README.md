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
| Playoffs | Official 12-team bracket, bowl schedule, locked six-model forecasts and title probabilities |
| Research | Opponent-adjusted metrics, model validation, calibration, prediction history, transfer analysis and pipeline health |

## Architecture

```mermaid
flowchart TD
    A[ESPN and SportsDataverse] --> B[Python forecasting engine]
    C[CFP committee rankings] --> B
    G[Scheduled Supabase workers] --> B
    G --> E[(Supabase prediction ledger)]
    G --> S[(Public read-only snapshots)]
    B --> G
    S --> I[React + Vite website]
    E --> I
    B --> F[Python API for detailed and recovery requests]
    F --> I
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

### Model validation and postseason coverage

Current production tracks six models: Power Index, scoring calibration, scoring ridge, opponent-adjusted EPA ridge, gradient boosting and a learned ensemble. Forecasts are timestamped before kickoff; grading uses verified final scores and preserves the original forecast.

Verified December 12, 2026: 138 ranked FBS teams, 942 scheduled or completed games, 40 announced postseason matchups, 240 distinct upcoming game/model forecasts, and 24 graded prospective results across 10 games.

A separate five-season experiment evaluated 21 configurations on 3,256 eligible game observations (2022–2026), with tuning on 2024–2025 and retrospective evaluation on 675 games in 2026.

| Candidate | Margin MAE | Winner accuracy |
| --- | ---: | ---: |
| Scoring ridge | 12.601 | 69.04% |
| Compact efficiency ridge | 12.628 | 68.30% |
| Gradient boosting | 12.745 | 69.04% |

These results do not justify promoting a new champion. The archived Elo benchmark also beat the compact efficiency model on 674 matched games. [Training code](ml/multiseason_learning.py) · [Research results](ml/multiseason_report_2026.json).

## Data engineering and operations

- ESPN: schedules, scores, rosters, statistics and external polls.
- SportsDataverse: ESPN-derived historical and current-season advanced game logs.
- CFP: committee rankings and postseason scenarios.
- CollegeFootballData: archived transfer and recruiting data.
- Supabase: timestamped predictions, rankings, game outcomes, model evaluations, retraining records and weekly reports.
- Scheduled workers: three-hour primary refresh and model learning, hourly independent score reconciliation, game-day score checks, weekly calibration and report generation.\n- Scheduled public website snapshots: checks every ten minutes with revision-based publication, validated postseason finals, and a lightweight read path for overview, polls and playoff data. [Infrastructure source and tests](infra/web-snapshots/README.md).

## Current limitations

The official CFP field is fixed; advancement probabilities assume independent outcomes under the current Power Index. Later-round opponents depend on game results. Availability, havoc coverage and fitted player injury effects remain incomplete. Live transfer and email delivery require provider configuration. Empirical margin intervals use retrospective residuals and are not guaranteed coverage. The archived Elo benchmark is not a timestamped FPI or market spread comparison.

## Repository and deployment

[Production deployment inventory and recovered configuration](docs/production-snapshot/README.md).

[Live React application](https://cfb-power-index-live-2026.vercel.app/). The deployment inventory documents the current production configuration. Full production source synchronization is pending.

## Author

Andrew White — MS in Business Analytics, University of Texas at Austin, McCombs School of Business.

[Portfolio](https://andrewwhitedata.com) · [GitHub](https://github.com/awhite121)

Independent analytics project; not affiliated with ESPN, the CFP or the NCAA.

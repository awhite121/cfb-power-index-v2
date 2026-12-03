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
| Research | Opponent-adjusted metrics, model validation, calibration, prediction history, transfer archive and pipeline health |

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

### Historical evaluation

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

The public React application is the primary product. The original Streamlit implementation is preserved for historical research. Production was built using the original source plus deployment-specific overlays; until those files are synchronized, this repository is not a complete reproducible checkout of the React release.

- [Live React application](https://cfb-power-index-live-2026.vercel.app/)
- [Original Streamlit dashboard](https://cfb-power-index-v2.streamlit.app/)

## Author

Andrew White — MS in Business Analytics, University of Texas at Austin, McCombs School of Business.

[Portfolio](https://andrewwhitedata.com) · [GitHub](https://github.com/awhite121)

Independent analytics project; not affiliated with ESPN, the CFP or the NCAA.

---

## Historical documentation (original Streamlit implementation)


[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://cfb-power-index-v2.streamlit.app)

**2025 Season Analysis + 2026 Preseason Projections** · Verified QB situations · Transfer portal intelligence · Game predictor with weather adjustments

---

## Live App

👉 **[cfb-power-index-v2.streamlit.app](https://cfb-power-index-v2.streamlit.app)**

---

## What This Is

A full college football analytics platform combining:
- **V1** — 2025 season retrospective: composite efficiency rankings, CFP validation (9/11 bracket games correct), win probability model
- **V2** — 2026 preseason projections: roster continuity, verified QB situations, transfer portal intelligence, recruiting talent, coaching continuity, schedule strength

---

## The 6 Tabs

| Tab | What it does |
|-----|-------------|
| **📊 2026 Rankings** | Top 10 cards, filterable bar chart (conference / movement / QB status), "why this team ranks here" explainer |
| **🔍 Team Intel** | Per-team deep dive — 2025 efficiency profile, 2026 component radar, verified QB card with real stats, portal additions, schedule |
| **🏆 2025 CFP History** | Power Index vs committee scatter, bracket retrodiction, CFP seed vs rank analysis |
| **⚔️ Game Predictor** | Head-to-head win probability with weather adjustments + interactive QB assigner (what if a portal QB suited up?) |
| **🔬 Portal Lab** | Transfer tier system (Elite/Proven/Raw), team hauls, upside targets, all 2026 QB situations |
| **📐 Methodology** | V1 and V2 model specs, data file status, QB data sourcing |

---

## 2026 Model — 8 Components

| Component | Weight | Source |
|-----------|--------|--------|
| Prior-Year Team Quality | **35%** | 2025 efficiency stats |
| Returning Production | **20%** | CBS Sports starters data |
| QB Room | **12%** | Verified 2026 starters (hardcoded from ESPN/CBS) |
| Transfer Impact | **10%** | 247Sports portal rankings |
| Recruiting Talent | **8%** | CFBD 5-year composite |
| Coaching Continuity | **7%** | Staff retention data |
| Schedule Strength | **5%** | 2026 opponent quality |
| Context | **3%** | Game-level factors |

**Missing data defaults to neutral 50/100** — the model always runs and flags what's real vs estimated.

---

## Verified 2026 QB Data (Key Corrections)

| Team | QB | Type | 2025 Stats |
|------|----|------|-----------|
| Ohio State | Julian Sayin | Returning | 3,610 yds / 32 TD / 77.0% comp (Big Ten record) |
| Texas | Arch Manning | Returning | 3,163 yds / 26 TD / 7 INT |
| Miami (FL) | Darian Mensah | Transfer (Duke) | 3,973 yds / 34 TD / 6 INT |
| LSU | Sam Leavitt | Transfer (ASU) | 4,652 career yds / 36 TD |
| Penn State | Rocco Becht | Transfer (Iowa State) | 9,275 career yds / 64 TD |
| Auburn | Byrum Brown | Transfer (USF) | 3,158 yds / 28 TD + 1,008 rush yds |
| Oklahoma State | Drew Mestemaker | Transfer (North Texas) | 4,379 yds / 34 TD (led FBS) |

---

## Running Locally

```bash
git clone https://github.com/awhite121/cfb-power-index-v2.git
cd cfb-power-index-v2
pip install -r requirements.txt
python model_v2.py           # builds cfb_power_index_v2.csv
streamlit run app_v2.py
```

Requires `cfb_combined_data.xlsx` in the root directory for V1 features.

---

## Project Structure

```
cfb-power-index-v2/
├── app_v2.py                    # Combined V1+V2 Streamlit app (6 tabs)
├── model_v2.py                  # Model engine — builds all component scores
├── cfb_power_index_v2.csv       # Generated V2 output
├── cfb_combined_data.xlsx       # 2025 base stats (V1 + V2 prior-year quality)
├── requirements.txt
├── data/
│   ├── raw/                     # API + manual source data
│   └── processed/               # Generated model output
└── scripts/
    └── 01_pull_cfbd_data.py     # CFBD API puller
```

---

## Author

**Andrew White** — MSBA, University of Texas at Austin McCombs School of Business

[![GitHub](https://img.shields.io/badge/GitHub-awhite121-181717?logo=github)](https://github.com/awhite121)
[![Portfolio](https://img.shields.io/badge/Portfolio-andrewwhitedata.com-c8aa6e)](https://andrewwhitedata.com)

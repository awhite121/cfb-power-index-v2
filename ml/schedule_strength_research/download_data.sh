#!/usr/bin/env bash
set -euo pipefail
mkdir -p data
for y in 2022 2023 2024 2025 2026; do
  curl --fail --silent --show-error --location --retry 2 "https://raw.githubusercontent.com/sportsdataverse/cfbfastR-data/main/schedules/csv/cfb_schedules_${y}.csv" -o "data/schedule_${y}.csv"
    curl --fail --silent --show-error --location --retry 2 "https://raw.githubusercontent.com/sportsdataverse/cfbfastR-cfb-data/main/cfb/adv_team_gamelog/parquet/adv_team_gamelog_${y}.parquet" -o "data/advanced_${y}.parquet"
done

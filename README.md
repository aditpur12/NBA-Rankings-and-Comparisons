# 🏀 NBA Rankings & Comparisons

An interactive [Streamlit](https://streamlit.io/) app for ranking NBA players and comparing their careers using customizable, era-adjusted (z-score) stat weighting.

## Overview

Raw counting stats don't compare fairly across eras — pace, scoring, and stat averages have shifted a lot over NBA history. This app normalizes player stats relative to their peers in the same season (z-scores) so you can build your own ranking formula and compare players across different eras on a level playing field.

## Features

- **Preloaded or uploadable data** — Home page auto-loads bundled CSVs (per-game, totals, awards, All-Star selections) from the workspace, or lets you upload your own.
- **Customizable career rankings** — Adjust sliders for the weight of points, assists, rebounds, steals, blocks, and turnovers, and see rankings update live.
- **Multiple ranking modes** — Balanced, Career Totals, Peak Seasons, and Legacy/Awards, each combining z-scored stats with award and All-Star bonus points.
- **Era filtering** — Restrict eligibility (or scoring) to a specific window of seasons so you can compare players within or across eras.
- **Player Comparison Lab** — Select multiple players and visualize them with:
  - Bar charts
  - Radar charts
  - Scatter plots (with adjustable X/Y/size metrics)
  - Season-by-season timelines
- **Flexible comparison modes** — Per-game, normalized (0–100 among selected players), or z-score (against the full eligible pool).
- **Award & All-Star scoring** — MVP, DPOY, ROY, SMOY, All-NBA/All-Defensive teams, Finals MVP, and All-Star selections all contribute weighted bonus points to a player's score.

## Tech Stack

- [Streamlit](https://streamlit.io/) — app framework and UI
- [pandas](https://pandas.pydata.org/) / [NumPy](https://numpy.org/) — data processing and scoring
- [Plotly](https://plotly.com/python/) — interactive charts (bar, radar, scatter, timeline), with a fallback to Streamlit's built-in charts if Plotly isn't available

## Project Structure

```
.
├── Home.py                          # Landing page: loads/uploads the datasets
├── pages/
│   └── 1_Rankings.py                # Career rankings & Player Comparison Lab
└── nba project/
    ├── Player Per Game.csv          # Season per-game stats
    ├── Player Totals.csv            # Season/career totals
    ├── Player Award Shares.csv      # MVP/DPOY/ROY/etc. voting shares
    ├── All-Star Selections.csv      # All-Star appearances
    ├── nba_career_rankings.py       # Early CLI prototype: career rankings
    ├── nba_rankings_avg.py          # Early CLI prototype: per-game averages
    └── nba_season_rankings.py       # Early CLI prototype: season rankings
```

The scripts in `nba project/` were the original command-line prototypes this app grew out of; the Streamlit app (`Home.py` + `pages/`) is the current, interactive version.

## Getting Started

### Prerequisites

- Python 3.9+

### Installation

```bash
git clone https://github.com/aditpur12/NBA-Rankings-and-Comparisons.git
cd NBA-Rankings-and-Comparisons
pip install streamlit pandas numpy plotly
```

### Run the app

```bash
streamlit run Home.py
```

Then open the local URL Streamlit prints (usually `http://localhost:8501`) in your browser.

1. On the **Home** page, confirm the bundled CSVs loaded (or upload your own Per Game / Totals / Award Shares / All-Star files).
2. Go to the **Rankings** page in the sidebar.
3. Adjust the stat-weight sliders, ranking mode, minimum games, and era filter to build your ranking.
4. Use the **Player Comparison Lab** at the bottom to select players and explore bar, radar, scatter, or timeline visualizations.

## How Rankings Work

Each counting stat is converted to a **z-score** relative to the eligible player pool for the selected era, then combined using your custom weights:

- **Era adjustment** — comparing players by standard deviations from their peers, not raw totals, makes cross-era comparisons meaningful.
- **Stat balance** — z-scores keep large-magnitude stats (like points) from automatically dominating the ranking.
- **Bonus points** — award shares (MVP, DPOY, All-NBA teams, etc.) and All-Star selections add weighted bonus points on top of the base stat score.

## Data

The CSVs used here follow a Basketball-Reference-style schema (`player_id`, `player`, `season`, `g`, `pts`, `ast`, `trb`, `stl`, `blk`, `tov`, awards, etc.). Swap in updated data by replacing the files in `nba project/` or uploading your own on the Home page.

## Notes

- Sample stats shown on the Home page (LeBron, Jordan, Kobe) are for demonstration only and aren't part of the ranking calculations.
- Radar and scatter charts require Plotly; without it, the app falls back to Streamlit's native charts with reduced interactivity.

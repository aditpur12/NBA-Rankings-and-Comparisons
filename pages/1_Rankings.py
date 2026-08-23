import streamlit as st
import pandas as pd
import numpy as np

try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except Exception:
    PLOTLY_AVAILABLE = False

st.set_page_config(page_title="Career Rankings & Comparison", layout="wide")
st.title("Career Rankings & Player Comparison")

st.markdown(
    """
<h4 style='color:#ff9800;'>Customize Stat Weights</h4>
<span style='font-size:0.95em;'>Adjust the sliders to set the importance of each stat in the career ranking formula. These weights drive both the rankings table below and the per-game/normalized comparisons in the Player Comparison Lab.</span>
""",
    unsafe_allow_html=True,
)


def zscore(series: pd.Series) -> pd.Series:
    series = pd.to_numeric(series, errors="coerce")
    valid = series.dropna()
    if valid.empty or valid.std(ddof=0) == 0:
        return pd.Series(0.0, index=series.index)
    return (series - valid.mean()) / valid.std(ddof=0)


@st.cache_data(show_spinner=False)
def parse_start_year_column(season_series: pd.Series) -> pd.Series:
    season_str = season_series.astype(str)
    extracted = season_str.str.extract(r"(\d{2,4})")[0]
    years = pd.to_numeric(extracted, errors="coerce")
    short_mask = years.between(0, 99, inclusive="both")
    years.loc[short_mask] = np.where(
        years.loc[short_mask] >= 50,
        years.loc[short_mask] + 1900,
        years.loc[short_mask] + 2000,
    )
    return years


@st.cache_data(show_spinner=False)
def collapse_to_one_row_per_player_season(data: pd.DataFrame) -> pd.DataFrame:
    """Prefer TOT rows when present, otherwise sum numeric stats across team stints."""
    if data.empty:
        return data.copy()

    work = data.copy()
    numeric_cols = work.select_dtypes(include=[np.number]).columns.tolist()
    key_cols = ["player_id", "season"]
    string_pref_cols = [col for col in ["player", "tm", "lg", "pos"] if col in work.columns]

    collapsed_rows = []
    for _, grp in work.groupby(key_cols, dropna=False, sort=False):
        if "tm" in grp.columns and grp["tm"].astype(str).eq("TOT").any():
            row = grp.loc[grp["tm"].astype(str).eq("TOT")].iloc[0].copy()
            collapsed_rows.append(row)
            continue

        row = grp.iloc[0].copy()
        for col in numeric_cols:
            row[col] = pd.to_numeric(grp[col], errors="coerce").sum(min_count=1)
        for col in string_pref_cols:
            non_null = grp[col].dropna()
            if not non_null.empty:
                row[col] = non_null.iloc[0]
        collapsed_rows.append(row)

    return pd.DataFrame(collapsed_rows).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def prepare_base_df(df: pd.DataFrame) -> pd.DataFrame:
    work_df = df.copy()
    work_df["season_start"] = parse_start_year_column(work_df["season"])
    work_df = work_df.dropna(subset=["season_start"]).copy()
    work_df["season_start"] = work_df["season_start"].astype(int)
    if work_df.empty:
        return work_df
    return collapse_to_one_row_per_player_season(work_df)


@st.cache_data(show_spinner=False)
def aggregate_award_points(awards_df: pd.DataFrame) -> pd.DataFrame:
    if awards_df is None or awards_df.empty:
        return pd.DataFrame(columns=["player_id", "season", "award_points"])

    award_weights = {
        "nba mvp": 0.50,
        "nba dpoy": 0.35,
        "nba roy": 0.10,
        "nba smoy": 0.05,
        "all-nba 1st team": 0.18,
        "all-nba 2nd team": 0.12,
        "all-nba 3rd team": 0.08,
        "finals mvp": 0.20,
        "all-defensive 1st team": 0.08,
        "all-defensive 2nd team": 0.05,
    }

    awards_work = awards_df.copy()
    awards_work["award_name"] = awards_work["award"].astype(str).str.strip().str.lower()
    awards_work["award_weight"] = awards_work["award_name"].map(award_weights).fillna(0.0)

    if "share" in awards_work.columns:
        awards_work["share"] = pd.to_numeric(awards_work["share"], errors="coerce").fillna(1.0)
    else:
        awards_work["share"] = 1.0

    awards_work["award_points"] = awards_work["award_weight"] * awards_work["share"]
    return awards_work.groupby(["player_id", "season"], as_index=False)["award_points"].sum()


@st.cache_data(show_spinner=False)
def aggregate_allstar_points(allstar_df: pd.DataFrame, bonus_per_selection: float = 0.20) -> pd.DataFrame:
    if allstar_df is None or allstar_df.empty:
        return pd.DataFrame(columns=["player_id", "season", "allstar_points"])

    allstar_work = allstar_df.copy()
    allstar_work["allstar_points"] = bonus_per_selection
    return allstar_work.groupby(["player_id", "season"], as_index=False)["allstar_points"].sum()


@st.cache_data(show_spinner=False)
def build_scoring_base_table(
    work_df: pd.DataFrame,
    season_award_points: pd.DataFrame,
    season_allstar_points: pd.DataFrame,
) -> pd.DataFrame:
    scoring_df = work_df.copy()
    scoring_df = scoring_df.merge(season_award_points, on=["player_id", "season"], how="left")
    scoring_df = scoring_df.merge(season_allstar_points, on=["player_id", "season"], how="left")
    scoring_df["award_points"] = scoring_df["award_points"].fillna(0.0)
    scoring_df["allstar_points"] = scoring_df["allstar_points"].fillna(0.0)

    scoring_df["pts_pg"] = np.where(scoring_df["g"] > 0, scoring_df["pts"] / scoring_df["g"], np.nan)
    scoring_df["ast_pg"] = np.where(scoring_df["g"] > 0, scoring_df["ast"] / scoring_df["g"], np.nan)
    scoring_df["trb_pg"] = np.where(scoring_df["g"] > 0, scoring_df["trb"] / scoring_df["g"], np.nan)

    for stat in ["stl", "blk", "tov", "trp_dbl"]:
        if stat in scoring_df.columns:
            scoring_df[f"{stat}_pg"] = np.where(scoring_df["g"] > 0, scoring_df[stat] / scoring_df["g"], np.nan)
        else:
            scoring_df[f"{stat}_pg"] = np.nan

    return scoring_df



def build_weighted_score(df_in: pd.DataFrame, stat_weights: dict, suffix: str = "") -> pd.Series:
    weighted_sum = pd.Series(0.0, index=df_in.index)
    active_weight_sum = pd.Series(0.0, index=df_in.index)

    for stat, weight in stat_weights.items():
        z_col = f"z_{stat}{suffix}"
        if z_col not in df_in.columns:
            continue
        values = pd.to_numeric(df_in[z_col], errors="coerce")
        available = values.notna()
        weighted_sum = weighted_sum.add(values.fillna(0) * weight, fill_value=0)
        active_weight_sum = active_weight_sum.add(available.astype(float) * abs(weight), fill_value=0)

    active_weight_sum = active_weight_sum.replace(0, np.nan)
    return (weighted_sum / active_weight_sum).fillna(0.0)


# --- Controls ---
col1, col2, col3 = st.columns(3)
with col1:
    points = st.slider("Points", 0.0, 1.0, 0.35, 0.01, help="Weight for career points. Default is 0.35")
    assists = st.slider("Assists", 0.0, 1.0, 0.25, 0.01, help="Weight for career assists. Default is 0.25")
with col2:
    rebounds = st.slider("Rebounds", 0.0, 1.0, 0.25, 0.01, help="Weight for career rebounds. Default is 0.25")
    steals = st.slider("Steals", 0.0, 0.5, 0.125, 0.005, help="Weight for career steals. Default is 0.125")
with col3:
    blocks = st.slider("Blocks", 0.0, 0.5, 0.125, 0.005, help="Weight for career blocks. Default is 0.125")
    turnovers = st.slider("Turnovers", -0.5, 0.0, -0.10, 0.005, help="Negative weight for career turnovers. Default is -0.10")

stat_weights = {
    "pts": points,
    "ast": assists,
    "trb": rebounds,
    "stl": steals,
    "blk": blocks,
    "tov": turnovers,
}

# Use preloaded data from Home.py if available
_df = st.session_state.get("totals_df")
_awards = st.session_state.get("awards_df")
_allstar = st.session_state.get("allstar_df")

if _df is None or _df.empty:
    st.warning("Career totals dataset not loaded. Please go to Home and load the CSVs (or upload them).")
    st.stop()

if _awards is None:
    _awards = pd.DataFrame(columns=["player_id", "season", "award", "share"])
if _allstar is None:
    _allstar = pd.DataFrame(columns=["player_id", "season"])

required_cols = ["player_id", "player", "season", "g", "pts", "ast", "trb"]
missing_cols = [col for col in required_cols if col not in _df.columns]
if missing_cols:
    st.error(f"Missing required columns in totals_df: {missing_cols}")
    st.stop()

base_df = prepare_base_df(_df)
if base_df.empty:
    st.warning("No valid seasons were found in totals_df.")
    st.stop()

season_award_points = aggregate_award_points(_awards)
season_allstar_points = aggregate_allstar_points(_allstar)
season_base_df = build_scoring_base_table(base_df, season_award_points, season_allstar_points)

controls_left, controls_mid, controls_right = st.columns(3)
with controls_left:
    min_games = st.number_input("Minimum career games", min_value=0, max_value=2500, value=200, step=10)
with controls_mid:
    ranking_mode = st.selectbox(
        "Ranking mode",
        ["Balanced", "Career Totals", "Peak Seasons", "Legacy / Awards"],
        index=0,
    )
with controls_right:
    peak_window = st.slider(
        "Peak seasons window",
        min_value=1,
        max_value=7,
        value=3,
        help="Used for Peak Seasons and Balanced modes.",
    )

min_year = int(base_df["season_start"].min())
max_year = int(base_df["season_start"].max())
era_start, era_end = st.slider(
    "Era filter (eligibility window)",
    min_value=min_year,
    max_value=max_year,
    value=(1980 if min_year <= 1980 <= max_year else min_year, max_year),
    help="Players are eligible if they played at least one season in this range.",
)

scope_mode = st.checkbox(
    "Only use seasons inside the selected era window",
    value=False,
    help="Leave unchecked to use the era only for eligibility, so players keep their full career totals.",
)

eligible_ids = set(
    base_df.loc[base_df["season_start"].between(era_start, era_end), "player_id"].dropna().unique().tolist()
)

if not eligible_ids:
    st.info("No players match that era filter.")
    st.stop()

scoring_df = season_base_df[season_base_df["player_id"].isin(eligible_ids)].copy()
if scope_mode:
    scoring_df = scoring_df[scoring_df["season_start"].between(era_start, era_end)].copy()

if scoring_df.empty:
    st.info("No seasons remain after applying the selected settings.")
    st.stop()

season_stat_map = {
    "pts": "pts_pg",
    "ast": "ast_pg",
    "trb": "trb_pg",
    "stl": "stl_pg",
    "blk": "blk_pg",
    "tov": "tov_pg",
}
for stat, source_col in season_stat_map.items():
    scoring_df[f"z_{stat}_season"] = zscore(scoring_df[source_col])

scoring_df["season_score"] = build_weighted_score(scoring_df, stat_weights, suffix="_season")
scoring_df["season_score"] += scoring_df["award_points"] + scoring_df["allstar_points"]

agg_dict = {
    "g": "sum",
    "pts": "sum",
    "ast": "sum",
    "trb": "sum",
    "season": "count",
    "award_points": "sum",
    "allstar_points": "sum",
    "player": "first",
}
for optional_col in ["stl", "blk", "tov", "trp_dbl"]:
    if optional_col in scoring_df.columns:
        agg_dict[optional_col] = "sum"

career_stats = scoring_df.groupby("player_id", as_index=False).agg(agg_dict)
career_stats = career_stats.rename(columns={"season": "seasons_played"})
career_stats = career_stats[career_stats["g"] >= min_games].copy()

if career_stats.empty:
    st.info("No players remain after the minimum games filter.")
    st.stop()

for optional_col in ["stl", "blk", "tov", "trp_dbl"]:
    if optional_col not in career_stats.columns:
        career_stats[optional_col] = np.nan

career_stats["pts_pg"] = np.where(career_stats["g"] > 0, career_stats["pts"] / career_stats["g"], np.nan)
career_stats["ast_pg"] = np.where(career_stats["g"] > 0, career_stats["ast"] / career_stats["g"], np.nan)
career_stats["trb_pg"] = np.where(career_stats["g"] > 0, career_stats["trb"] / career_stats["g"], np.nan)
career_stats["stl_pg"] = np.where(career_stats["g"] > 0, career_stats["stl"] / career_stats["g"], np.nan)
career_stats["blk_pg"] = np.where(career_stats["g"] > 0, career_stats["blk"] / career_stats["g"], np.nan)
career_stats["tov_pg"] = np.where(career_stats["g"] > 0, career_stats["tov"] / career_stats["g"], np.nan)
career_stats["points_per_season"] = np.where(career_stats["seasons_played"] > 0, career_stats["pts"] / career_stats["seasons_played"], np.nan)
career_stats["awards_per_season"] = np.where(career_stats["seasons_played"] > 0, career_stats["award_points"] / career_stats["seasons_played"], np.nan)

for stat in ["pts", "ast", "trb", "stl", "blk", "tov"]:
    career_stats[f"z_{stat}"] = zscore(career_stats[stat])

career_stats["career_totals_score"] = build_weighted_score(career_stats, stat_weights)
career_stats["career_totals_score"] += 0.005 * career_stats["trp_dbl"].fillna(0)
career_stats["career_totals_score"] += 0.10 * zscore(career_stats["g"])

peak_scores = (
    scoring_df.sort_values(["player_id", "season_score"], ascending=[True, False])
    .groupby("player_id")
    .head(peak_window)
    .groupby("player_id", as_index=False)
    .agg(
        peak_seasons_score=("season_score", "mean"),
        peak_best_season=("season_score", "max"),
    )
)
career_stats = career_stats.merge(peak_scores, on="player_id", how="left")
career_stats["peak_seasons_score"] = career_stats["peak_seasons_score"].fillna(0.0)
career_stats["peak_best_season"] = career_stats["peak_best_season"].fillna(0.0)

career_stats["legacy_score"] = (
    career_stats["award_points"].fillna(0.0)
    + career_stats["allstar_points"].fillna(0.0)
    + 0.05 * zscore(career_stats["seasons_played"])
)

if ranking_mode == "Career Totals":
    career_stats["career_score"] = career_stats["career_totals_score"]
elif ranking_mode == "Peak Seasons":
    career_stats["career_score"] = career_stats["peak_seasons_score"]
elif ranking_mode == "Legacy / Awards":
    career_stats["career_score"] = career_stats["legacy_score"]
else:
    career_stats["career_score"] = (
        0.50 * career_stats["career_totals_score"]
        + 0.30 * career_stats["peak_seasons_score"]
        + 0.20 * career_stats["legacy_score"]
    )

career_stats = career_stats.sort_values("career_score", ascending=False).reset_index(drop=True)
career_stats["rank"] = np.arange(1, len(career_stats) + 1)

rank = st.number_input("How many top career rankings do you want to see?", min_value=1, max_value=500, value=50, step=1)
st.subheader(f"Top {rank} Career Rankings | Mode: {ranking_mode} | Era eligibility: {era_start}-{era_end}")
st.caption(
    "Era filter controls who is eligible. Toggle the checkbox above if you want the stats themselves restricted to the selected era. Missing older-era stats are not treated like hard zeroes inside the weighted score."
)

score_breakdown_cols = [
    "rank",
    "player",
    "seasons_played",
    "g",
    "pts",
    "ast",
    "trb",
    "pts_pg",
    "peak_seasons_score",
    "legacy_score",
    "career_totals_score",
    "career_score",
]
for optional_col in ["stl", "blk", "tov", "trp_dbl"]:
    if optional_col in career_stats.columns:
        score_breakdown_cols.insert(7, optional_col)

available_display_columns = [col for col in score_breakdown_cols if col in career_stats.columns]
top_n = career_stats[available_display_columns].head(rank).copy()
st.dataframe(top_n.round(3), use_container_width=True)

csv = top_n.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download Top Rankings as CSV",
    data=csv,
    file_name=f"career_top_{rank}.csv",
    mime="text/csv",
)

if not career_stats.empty:
    top_player = career_stats.iloc[0]
    st.markdown(
        """
    <div style='background:#23272f;border-radius:12px;padding:18px 24px;margin-top:24px;display:flex;align-items:center;'>
        <div style='flex:1;'>
            <h3 style='color:#ff9800;margin-bottom:8px;'>🏆 Top Career Player</h3>
            <span style='font-size:1.2em;font-weight:600;color:#fff;'>{player}</span><br>
            <span style='color:#bbb;'>Seasons: {seasons} | Games: {g} | Points: {pts} | Assists: {ast} | Rebounds: {trb}</span><br>
            <span style='color:#bbb;'>Peak Score: {peak:.2f} | Legacy Score: {legacy:.2f} | Totals Score: {totals:.2f}</span><br>
            <span style='color:#ff9800;font-weight:500;'>Final Score: {score:.2f}</span>
        </div>
    </div>
    """.format(
            player=top_player["player"],
            seasons=int(top_player["seasons_played"]),
            g=int(top_player["g"]),
            pts=int(top_player["pts"]),
            ast=int(top_player["ast"]),
            trb=int(top_player["trb"]),
            peak=top_player["peak_seasons_score"],
            legacy=top_player["legacy_score"],
            totals=top_player["career_totals_score"],
            score=top_player["career_score"],
        ),
        unsafe_allow_html=True,
    )

st.divider()
st.header("Player Comparison Lab")
st.caption("Compare any players with raw values, per-game production, normalized values, scatter views, and season-by-season timelines.")

name_to_id = dict(zip(career_stats["player"], career_stats["player_id"]))
ranked_player_names = career_stats["player"].dropna().astype(str).tolist()
default_compare = ranked_player_names[:2] if len(ranked_player_names) >= 2 else ranked_player_names[:1]

compare_col1, compare_col2, compare_col3 = st.columns([2, 1, 1])
with compare_col1:
    selected_players = st.multiselect(
        "Select players to compare",
        options=ranked_player_names,
        default=default_compare,
    )
with compare_col2:
    compare_mode = st.selectbox(
        "Value mode",
        ["Raw", "Per-Game", "Normalized (Selected Players)", "Z-Score (Eligible Pool)"],
        index=2,
    )
with compare_col3:
    chart_type = st.selectbox(
        "Chart type",
        ["Bar", "Radar", "Scatter", "Timeline"],
        index=0,
    )

metric_label_map = {
    "g": "Games",
    "seasons_played": "Seasons Played",
    "pts": "Points",
    "ast": "Assists",
    "trb": "Rebounds",
    "stl": "Steals",
    "blk": "Blocks",
    "tov": "Turnovers",
    "trp_dbl": "Triple Doubles",
    "pts_pg": "Points Per Game",
    "ast_pg": "Assists Per Game",
    "trb_pg": "Rebounds Per Game",
    "stl_pg": "Steals Per Game",
    "blk_pg": "Blocks Per Game",
    "tov_pg": "Turnovers Per Game",
    "career_totals_score": "Career Totals Score",
    "peak_seasons_score": "Peak Seasons Score",
    "peak_best_season": "Best Season Score",
    "legacy_score": "Legacy Score",
    "career_score": "Final Career Score",
    "award_points": "Award Points",
    "allstar_points": "All-Star Points",
    "points_per_season": "Points Per Season",
    "awards_per_season": "Award Points Per Season",
}

available_metrics = [m for m in metric_label_map if m in career_stats.columns]
default_metrics = [m for m in ["career_score", "peak_seasons_score", "pts_pg", "ast_pg", "trb_pg", "legacy_score"] if m in available_metrics]
selected_metrics = st.multiselect(
    "Metrics for comparison",
    options=available_metrics,
    default=default_metrics,
    format_func=lambda x: metric_label_map.get(x, x),
)

selected_compare_df = career_stats[career_stats["player"].isin(selected_players)].copy()

if selected_compare_df.empty:
    st.info("Pick at least one player to start comparing.")
else:
    compare_df = selected_compare_df[["player", "rank", "seasons_played"] + [m for m in available_metrics if m in selected_compare_df.columns]].copy()

    plot_df = compare_df.copy()
    if compare_mode == "Per-Game":
        per_game_fallback = {
            "pts": "pts_pg",
            "ast": "ast_pg",
            "trb": "trb_pg",
            "stl": "stl_pg",
            "blk": "blk_pg",
            "tov": "tov_pg",
        }
        remapped_metrics = []
        for metric in selected_metrics:
            remapped_metrics.append(per_game_fallback.get(metric, metric))
        selected_metrics = [m for m in remapped_metrics if m in plot_df.columns]
    elif compare_mode == "Normalized (Selected Players)":
        for metric in selected_metrics:
            if metric in plot_df.columns:
                vals = pd.to_numeric(plot_df[metric], errors="coerce")
                vmin = vals.min(skipna=True)
                vmax = vals.max(skipna=True)
                if pd.isna(vmin) or pd.isna(vmax) or vmax == vmin:
                    plot_df[metric] = 50.0
                else:
                    plot_df[metric] = 100 * (vals - vmin) / (vmax - vmin)
    elif compare_mode == "Z-Score (Eligible Pool)":
        for metric in selected_metrics:
            if metric in plot_df.columns and metric in career_stats.columns:
                z_map = zscore(career_stats[metric])
                plot_df[metric] = plot_df[metric].map(dict(zip(career_stats[metric], z_map)))
                # safer replacement below when duplicate values exist
                metric_z_by_player = dict(zip(career_stats["player"], zscore(career_stats[metric])))
                plot_df[metric] = plot_df["player"].map(metric_z_by_player)

    usable_metrics = [m for m in selected_metrics if m in plot_df.columns]
    if not usable_metrics:
        st.info("Choose at least one metric available for the selected comparison mode.")
    else:
        long_df = plot_df[["player"] + usable_metrics].melt(id_vars="player", var_name="metric", value_name="value")
        long_df["metric_label"] = long_df["metric"].map(metric_label_map).fillna(long_df["metric"])

        if chart_type == "Bar":
            if PLOTLY_AVAILABLE:
                fig = px.bar(
                    long_df,
                    x="metric_label",
                    y="value",
                    color="player",
                    barmode="group",
                    title="Player Comparison",
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.bar_chart(long_df.pivot(index="metric_label", columns="player", values="value"))

        elif chart_type == "Radar":
            if PLOTLY_AVAILABLE:
                radar_df = long_df.copy()
                fig = go.Figure()
                metric_order = radar_df["metric_label"].drop_duplicates().tolist()
                for player_name in radar_df["player"].drop_duplicates():
                    player_slice = radar_df[radar_df["player"] == player_name].set_index("metric_label").reindex(metric_order)
                    values = player_slice["value"].fillna(0).tolist()
                    if values:
                        values = values + values[:1]
                        theta = metric_order + metric_order[:1]
                        fig.add_trace(go.Scatterpolar(r=values, theta=theta, fill="toself", name=player_name))
                fig.update_layout(title="Radar Comparison", polar=dict(radialaxis=dict(visible=True)))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("Radar chart needs Plotly in this environment.")

        elif chart_type == "Scatter":
            scatter_col1, scatter_col2, scatter_col3 = st.columns(3)
            default_x = "career_score" if "career_score" in available_metrics else usable_metrics[0]
            default_y = "peak_seasons_score" if "peak_seasons_score" in available_metrics else usable_metrics[min(1, len(usable_metrics)-1)]
            with scatter_col1:
                x_metric = st.selectbox("X axis", options=available_metrics, index=available_metrics.index(default_x), format_func=lambda x: metric_label_map.get(x, x))
            with scatter_col2:
                y_metric = st.selectbox("Y axis", options=available_metrics, index=available_metrics.index(default_y), format_func=lambda x: metric_label_map.get(x, x))
            with scatter_col3:
                size_metric = st.selectbox("Point size", options=["None"] + available_metrics, index=(["None"] + available_metrics).index("g" if "g" in available_metrics else "None"), format_func=lambda x: x if x == "None" else metric_label_map.get(x, x))

            scatter_df = career_stats.copy()
            scatter_df["highlight"] = np.where(scatter_df["player"].isin(selected_players), "Selected", "Pool")
            if PLOTLY_AVAILABLE:
                fig = px.scatter(
                    scatter_df,
                    x=x_metric,
                    y=y_metric,
                    size=None if size_metric == "None" else size_metric,
                    color="highlight",
                    hover_name="player",
                    hover_data=["rank", "seasons_played", "g"],
                    title="Free-Range Scatter Explorer",
                )
                if selected_players:
                    highlighted = scatter_df[scatter_df["player"].isin(selected_players)]
                    fig.add_scatter(
                        x=highlighted[x_metric],
                        y=highlighted[y_metric],
                        mode="markers+text",
                        text=highlighted["player"],
                        textposition="top center",
                        name="Selected Labels",
                        showlegend=False,
                    )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.scatter_chart(scatter_df[[x_metric, y_metric]])

        elif chart_type == "Timeline":
            timeline_metric_map = {
                "Season Score": "season_score",
                "Points": "pts",
                "Assists": "ast",
                "Rebounds": "trb",
                "Points Per Game": "pts_pg",
                "Assists Per Game": "ast_pg",
                "Rebounds Per Game": "trb_pg",
                "Award Points": "award_points",
                "All-Star Points": "allstar_points",
            }
            timeline_label = st.selectbox("Timeline metric", options=list(timeline_metric_map.keys()), index=0)
            timeline_metric = timeline_metric_map[timeline_label]
            timeline_df = scoring_df[scoring_df["player"].isin(selected_players)].copy()
            timeline_df = timeline_df.sort_values(["player", "season_start"])
            if timeline_df.empty:
                st.info("Pick players to view their season timeline.")
            elif PLOTLY_AVAILABLE:
                fig = px.line(
                    timeline_df,
                    x="season_start",
                    y=timeline_metric,
                    color="player",
                    markers=True,
                    hover_data=["season", "g", "award_points", "allstar_points"],
                    title=f"Season Timeline: {timeline_label}",
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.line_chart(timeline_df.pivot(index="season_start", columns="player", values=timeline_metric))

        st.subheader("Selected Players Table")
        compare_table_cols = ["player", "rank", "career_score", "career_totals_score", "peak_seasons_score", "legacy_score", "g", "seasons_played"]
        compare_table_cols += [m for m in usable_metrics if m not in compare_table_cols]
        compare_table_cols = [c for c in compare_table_cols if c in selected_compare_df.columns]
        st.dataframe(selected_compare_df[compare_table_cols].round(3), use_container_width=True)

        with st.expander("Comparison notes"):
            st.write(
                "Older players may have missing steals, blocks, or other era-limited stats. Those missing values are not treated like hard zeroes in the ranking formula. In the charts, missing values may appear blank."
            )
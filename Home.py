
import streamlit as st
import pandas as pd
import numpy as np
import os

def try_load_csv(path):
	if os.path.exists(path):
		return pd.read_csv(path)
	return None

st.markdown(
    """
    <div style='
        background: linear-gradient(90deg, #ff9800 0%, #232526 100%);
        color: white;
        padding: 1.5rem 0;
        text-align: center;
        font-size: 2rem;
        font-weight: bold;
        border-radius: 12px;
        margin-bottom: 2rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.12);
    '>
        🏀 Welcome to the NBA Rankings Calculator! 🏀
    </div>
    """,
    unsafe_allow_html=True
)
per_game_path = "nba project/Player Per Game.csv"
totals_path = "nba project/Player Totals.csv"
awards_path = "nba project/Player Award Shares.csv"
allstar_path = "nba project/All-Star Selections.csv"

per_game_df = try_load_csv(per_game_path)
totals_df = try_load_csv(totals_path)
awards_df = try_load_csv(awards_path)
allstar_df = try_load_csv(allstar_path)


st.markdown("<h4 style='color:#ff9800;'>NBA Data Files (Preloaded & Upload Option)</h4>", unsafe_allow_html=True)
col1, col2 = st.columns([1, 5])
with col1:
	st.image(
		"https://cdn.freebiesupply.com/images/large/2x/nba-logo-transparent.png",
		width=60,
		output_format="auto",
		use_container_width=False
	)
with col2:
	st.markdown("""
		<h1 style='color:#ff9800; font-size:2.3rem; margin-bottom:0;'>NBA Rankings Calculator</h1>
		<h3 style='color:#fff; margin-top:0;'>Rank, Compare, and Visualize NBA Players</h3>
	""", unsafe_allow_html=True)

st.markdown(
	"""
	<div class='st-bb'>
	<p style='font-size:1.2rem;'>
	Welcome to the <b>NBA Rankings Calculator</b>! This interactive app lets you:
	<ul>
		<li><b>Rank NBA players</b> by <span style='color:#ff9800;'>season</span> or <span style='color:#ff9800;'>career</span> stats</li>
		<li><b>Visualize</b> player performance with beautiful charts</li>
		<li><b>Compare</b> your favorite players side by side</li>
	</ul>
	</p>
	</div>
	""",
	unsafe_allow_html=True
)

if per_game_df is not None:
	st.session_state["per_game_df"] = per_game_df
	st.markdown("<b>Player Per Game CSV loaded from workspace.</b>", unsafe_allow_html=True)
	if st.checkbox("View Player Per Game Data"):
		st.dataframe(per_game_df)
else:
	per_game_file = st.file_uploader("Upload Player Per Game CSV", type="csv", key="per_game")
	if per_game_file:
		st.session_state["per_game_df"] = pd.read_csv(per_game_file)

if totals_df is not None:
	st.session_state["totals_df"] = totals_df
	st.markdown("<b>Player Totals CSV loaded from workspace.</b>", unsafe_allow_html=True)
	if st.checkbox("View Player Totals Data"):
		st.dataframe(totals_df)
else:
	totals_file = st.file_uploader("Upload Player Totals CSV", type="csv", key="totals")
	if totals_file:
		st.session_state["totals_df"] = pd.read_csv(totals_file)

if awards_df is not None:
	st.session_state["awards_df"] = awards_df
	st.markdown("<b>Player Award Shares CSV loaded from workspace.</b>", unsafe_allow_html=True)
	if st.checkbox("View Player Award Shares Data"):
		st.dataframe(awards_df)
else:
	awards_file = st.file_uploader("Upload Player Award Shares CSV", type="csv", key="awards")
	if awards_file:
		st.session_state["awards_df"] = pd.read_csv(awards_file)

if allstar_df is not None:
	st.session_state["allstar_df"] = allstar_df
	st.markdown("<b>All-Star Selections CSV loaded from workspace.</b>", unsafe_allow_html=True)
	if st.checkbox("View All-Star Selections Data"):
		st.dataframe(allstar_df)
else:
	allstar_file = st.file_uploader("Upload All-Star Selections CSV", type="csv", key="allstar")
	if allstar_file:
		st.session_state["allstar_df"] = pd.read_csv(allstar_file)

st.info('ℹ️ These files are preloaded from your workspace if available, or you can upload your own. "Per Game" stats are used for season rankings, "Totals" for career rankings.')

st.set_page_config(page_title="NBA Rankings Calculator", page_icon="🏀", layout="centered")

# Custom CSS for a modern look
st.markdown(
	"""
	<style>
	.main {
		background: linear-gradient(135deg, #232526 0%, #414345 100%);
		color: #fff;
	}
	.block-container {
		padding-top: 2rem;
		padding-bottom: 2rem;
	}
	.stButton>button {
		background-color: #ff9800;
		color: white;
		border-radius: 8px;
		font-weight: bold;
		border: none;
		padding: 0.5rem 1.5rem;
	}
	.st-bb {
		background: #222;
		border-radius: 10px;
		padding: 1.5rem;
		margin-bottom: 1.5rem;
		box-shadow: 0 2px 8px rgba(0,0,0,0.15);
	}
	.st-emotion-cache-1v0mbdj {
		color: #ff9800 !important;
	}
	</style>
	""",
	unsafe_allow_html=True
)





st.markdown(
	"""
	<div class='st-bb'>
	<b>How to use:</b>
	<ol>
		<li>Use the sidebar to select <span style='color:#ff9800;'>Season Rankings</span>, <span style='color:#ff9800;'>Career Rankings</span>, or <span style='color:#ff9800;'>Player Chart Comparison</span>.</li>
		<li>Explore interactive data and visualizations.</li>
		<li>Compare and analyze NBA player performance!</li>
	</ol>
	</div>
	""",
	unsafe_allow_html=True
)



# Best season stats for LeBron James, Michael Jordan, and Kobe Bryant
st.info('ℹ️ These stats are for demonstration and are not adjusted for actual rankings or advanced metrics!')

sample_data = pd.DataFrame({
	'Player': [
		'LeBron James (07-08)',
		'Michael Jordan (86-87)',
		'Kobe Bryant (05-06)'
	],
	'Points': [30.0, 37.1, 35.4],
	'Rebounds': [7.9, 5.2, 5.3],
	'Assists': [7.2, 4.6, 4.5]
})

st.markdown("<h4 style='color:#ff9800;'>Sample Player Stats Chart</h4>", unsafe_allow_html=True)

img_col1, img_col2, img_col3 = st.columns(3)
with img_col1:
	st.image('https://cdn.nba.com/headshots/nba/latest/1040x760/977.png', use_container_width=True)
with img_col2:
	st.image('https://cdn.nba.com/headshots/nba/latest/1040x760/2544.png', use_container_width=True)
with img_col3:
	st.image('https://cdn.nba.com/headshots/nba/latest/1040x760/893.png', use_container_width=True)
st.bar_chart(sample_data.set_index('Player'))


st.markdown(
	"""
	<div class='st-bb' style='display: flex; justify-content: center; align-items: center; flex-direction: column; text-align: center; margin: 2rem auto; max-width: 700px;'>
		<b style='font-size:1.3rem;'>Why use z-scores for NBA rankings?</b><br><br>
		<ul style='text-align:left; margin: 0 auto; display: inline-block;'>
			<li><b>Era Adjustment:</b> Z-scores normalize player stats relative to their peers in the same season, so players from different eras can be compared fairly.</li>
			<li><b>Playstyle Differences:</b> The NBA has evolved—pace, scoring, and stat averages change over time. Z-scores account for these shifts, making rankings more meaningful.</li>
			<li><b>Stat Balance:</b> Using z-scores prevents stats with larger raw numbers (like points) from dominating the rankings, giving a balanced view of overall performance.</li>
		</ul>
		<div style='margin-top:1rem; font-style:italic;'>In short, z-scores help ensure that rankings reflect true impact, not just raw totals.</div>
	</div>
	""",
	unsafe_allow_html=True
)



st.success("Use the sidebar to start exploring NBA player rankings and comparisons!")



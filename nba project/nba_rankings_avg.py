#Make this into a bigger project where I take into account averages and make more interactive by asking people how much they value each topic
import pandas as pd
import numpy as np
import csv

pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 100)
pd.set_option("display.width", None)


try:
    df = pd.read_csv("nbaStats.csv", low_memory=False)
    print("Data loaded successfully!")
except Exception as e:
    print(f"Error loading data: {e}")
    quit()
    

# Calculate total rebounds
df['total_rebounds'] = df['reboundsDefensive'] + df['reboundsOffensive']

# Grouping player statistics to get career stats
career_stats = df.groupby('personId').agg({
    'points': ['sum', 'mean'],
    'assists': ['sum', 'mean'],
    'blocks': ['sum', 'mean'],
    'steals': ['sum', 'mean'],
    'reboundsDefensive': ['sum', 'mean'],
    'reboundsOffensive': ['sum', 'mean'],
    'total_rebounds': ['sum', 'mean'],
    'foulsPersonal': ['sum', 'mean'],
    'turnovers': ['sum', 'mean'],
    'plusMinusPoints': ['sum', 'mean']
}).fillna(0)

# Flatten column names
career_stats.columns = ['_'.join(col).strip() for col in career_stats.columns]

# Get games played
games_played = df.groupby('personId').size().reset_index(name='games_played')
career_stats = career_stats.reset_index().merge(games_played, on='personId', how='left')

# Get player names
player_info = df[['personId', 'firstName', 'lastName']].drop_duplicates()
career_stats = career_stats.merge(player_info, on='personId', how='left')

# Create display name
career_stats['display_name'] = career_stats['firstName'] + ' ' + career_stats['lastName']

# Normalize statistics using z-scores to account for the change in the game's pacing
stats_to_normalize = [
    'points_mean', 'assists_mean', 'total_rebounds_mean', 
    'blocks_mean', 'steals_mean', 'turnovers_mean', 'plusMinusPoints_mean'
]

for stat in stats_to_normalize:
    if stat in career_stats.columns and career_stats[stat].std() != 0:
        career_stats[f'z_{stat}'] = (career_stats[stat] - career_stats[stat].mean()) / career_stats[stat].std()
    else:
        career_stats[f'z_{stat}'] = 0

# Calculate player score with weighted components
career_stats['player_score'] = (
    0.35 * career_stats.get('z_points_mean', 0) +
    0.25 * career_stats.get('z_assists_mean', 0) +
    0.20 * career_stats.get('z_total_rebounds_mean', 0) +
    0.10 * career_stats.get('z_steals_mean', 0) +
    0.10 * career_stats.get('z_blocks_mean', 0) +
    0.10 * career_stats.get('z_plusMinusPoints_mean', 0) -
    0.10 * career_stats.get('z_turnovers_mean', 0)
)

# Sort by player score to get rankings
career_rankings = career_stats.sort_values('player_score', ascending=False)

# Display top 25 players
print("\n=== NBA All-Time Rankings (Based on Career Statistics) ===")
print("Ranking considers: Points (35%), Assists (25%), Rebounds (20%), Steals (10.5%), Blocks (10.5%), Plus/Minus (9%), Turnovers (-10%)")
print("=" * 120)

display_columns = ['display_name', 'position', 'games_played', 'points_mean', 'assists_mean', 'total_rebounds_mean', 'steals_mean', 'blocks_mean', 'player_score']
available_columns = [col for col in display_columns if col in career_rankings.columns]

top_50 = career_rankings[available_columns].head(50)
top_50['rank'] = range(1, len(top_50) + 1)

# Format the display
pd.set_option(
    'display.float_format',
    lambda x: f"{x:,.2f}" if pd.notnull(x) and x % 1 else f"{int(x):,}" if pd.notnull(x) else "0"
)

print(top_50.to_string(index=False, columns=['rank'] + available_columns))

print("\n=== Ranking Complete ===")
print(f"Total players analyzed: {len(career_rankings)}")

# Additional insights
print("\n=== Additional Insights ===")
print(f"Highest career points: {career_rankings['points_mean'].max():,.0f}")
print(f"Highest career assists: {career_rankings['assists_mean'].max():,.0f}")
print(f"Highest career rebounds: {career_rankings['total_rebounds_mean'].max():,.0f}")
print(f"Most games played: {career_rankings['games_played'].max():,.0f}")
"""
CSCI 126 - Phase 5: Data Mining & Insight Charts
Generates charts from nba.db for the tri-fold poster.
Run:  python generate_charts.py
Requires: pip install matplotlib pandas seaborn
Output: PNG files in ./charts/
"""

import sqlite3
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns

DB_PATH = "nba.db"
OUT_DIR = "charts"
os.makedirs(OUT_DIR, exist_ok=True)

# ── Style ─────────────────────────────────────────────────────────
sns.set_theme(style="whitegrid")
plt.rcParams.update({
    "figure.figsize": (10, 6),
    "figure.dpi": 200,
    "axes.titlesize": 16,
    "axes.labelsize": 13,
    "xtick.labelsize": 11,
    "ytick.labelsize": 11,
    "legend.fontsize": 11,
})

PALETTE = sns.color_palette("mako", 10)

con = sqlite3.connect(DB_PATH)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CHART 1 — Top 15 All-Time Scorers (multi-table JOIN + GROUP BY)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
q1 = """
SELECT p.player_name,
       SUM(s.points)        AS total_points,
       COUNT(s.game_id)     AS games_played,
       ROUND(AVG(s.points), 1) AS ppg
FROM   player_game_stats s
JOIN   players p ON s.player_id = p.player_id
GROUP  BY p.player_name
ORDER  BY total_points DESC
LIMIT  15;
"""
df1 = pd.read_sql(q1, con)

fig, ax = plt.subplots()
bars = ax.barh(df1["player_name"][::-1], df1["total_points"][::-1], color=PALETTE)
ax.set_xlabel("Total Points Scored")
ax.set_title("Top 15 All-Time Scorers (NBA Dataset)")
ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x/1000:.0f}K"))
for bar, ppg in zip(bars, df1["ppg"][::-1]):
    ax.text(bar.get_width() + 200, bar.get_y() + bar.get_height()/2,
            f"{ppg} ppg", va="center", fontsize=9, color="gray")
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/01_top_scorers.png")
plt.close()
print("Chart 1 saved: Top 15 All-Time Scorers")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CHART 2 — League Average PPG by Season (trend over time)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
q2 = """
SELECT g.season,
       ROUND(AVG(s.points), 2) AS avg_ppg
FROM   player_game_stats s
JOIN   games g ON s.game_id = g.game_id
GROUP  BY g.season
ORDER  BY g.season;
"""
df2 = pd.read_sql(q2, con)

fig, ax = plt.subplots()
ax.plot(df2["season"], df2["avg_ppg"], marker="o", markersize=5,
        linewidth=2.5, color=PALETTE[3])
ax.fill_between(df2["season"], df2["avg_ppg"], alpha=0.15, color=PALETTE[3])
ax.set_xlabel("Season (start year)")
ax.set_ylabel("Average Points Per Game")
ax.set_title("League-Wide Average PPG by Season")
ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.1f"))
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/02_avg_ppg_trend.png")
plt.close()
print("Chart 2 saved: League Avg PPG Trend")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CHART 3 — Home Court Advantage by Season (derived data filter)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
q3 = """
SELECT season,
       COUNT(*) AS total_games,
       SUM(home_team_wins) AS home_wins,
       ROUND(100.0 * SUM(home_team_wins) / COUNT(*), 1) AS home_win_pct
FROM   games
WHERE  pts_home IS NOT NULL
GROUP  BY season
ORDER  BY season;
"""
df3 = pd.read_sql(q3, con)

fig, ax = plt.subplots()
ax.bar(df3["season"], df3["home_win_pct"], color=PALETTE[5], width=0.7)
ax.axhline(50, color="red", linestyle="--", linewidth=1, label="50% (no advantage)")
ax.set_xlabel("Season (start year)")
ax.set_ylabel("Home Win %")
ax.set_title("Home Court Advantage Over Time")
ax.legend()
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/03_home_court_advantage.png")
plt.close()
print("Chart 3 saved: Home Court Advantage")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CHART 4 — Player Efficiency: Assist-to-Turnover Ratio (subquery/CTE)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
q4 = """
WITH career AS (
    SELECT s.player_id,
           p.player_name,
           COUNT(s.game_id)      AS gp,
           SUM(s.assists)        AS total_ast,
           SUM(s.turnovers)      AS total_to,
           ROUND(1.0 * SUM(s.assists) / MAX(SUM(s.turnovers), 1), 2) AS ast_to_ratio
    FROM   player_game_stats s
    JOIN   players p ON s.player_id = p.player_id
    GROUP  BY s.player_id, p.player_name
    HAVING gp >= 400
)
SELECT player_name, total_ast, total_to, ast_to_ratio
FROM   career
ORDER  BY ast_to_ratio DESC
LIMIT  15;
"""
df4 = pd.read_sql(q4, con)

fig, ax = plt.subplots()
colors = sns.color_palette("viridis", len(df4))
ax.barh(df4["player_name"][::-1], df4["ast_to_ratio"][::-1], color=colors)
ax.set_xlabel("Career Assist-to-Turnover Ratio")
ax.set_title("Top 15 Players by Assist-to-Turnover Ratio (min 400 GP)")
for bar, val in zip(ax.patches, df4["ast_to_ratio"][::-1]):
    ax.text(bar.get_width() + 0.03, bar.get_y() + bar.get_height()/2,
            f"{val:.2f}", va="center", fontsize=9, color="gray")
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/04_ast_to_ratio.png")
plt.close()
print("Chart 4 saved: Assist-to-Turnover Ratio")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CHART 5 — Conference Win % Comparison (GROUP BY + derived filter)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
q5 = """
SELECT SUBSTR(season_id, 2)    AS season,
       conference,
       ROUND(AVG(win_pct), 3)  AS avg_win_pct
FROM   rankings
GROUP  BY season_id, conference
ORDER  BY season_id;
"""
df5 = pd.read_sql(q5, con)

fig, ax = plt.subplots()
for conf, grp in df5.groupby("conference"):
    ax.plot(grp["season"], grp["avg_win_pct"], marker="o", markersize=4,
            linewidth=2, label=conf)
ax.set_xlabel("Season")
ax.set_ylabel("Avg Win %")
ax.set_title("East vs West Conference: Average Win Percentage")
ax.legend()
ax.tick_params(axis="x", rotation=45)
# Show every Nth label to avoid clutter
for i, label in enumerate(ax.xaxis.get_ticklabels()):
    if i % 3 != 0:
        label.set_visible(False)
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/05_conference_comparison.png")
plt.close()
print("Chart 5 saved: Conference Win % Comparison")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CHART 6 — Scoring vs Assists Correlation Heatmap (non-obvious insight)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
q6 = """
SELECT ROUND(AVG(points), 1)   AS avg_pts,
       ROUND(AVG(assists), 1)  AS avg_ast,
       ROUND(AVG(rebounds), 1) AS avg_reb,
       ROUND(AVG(steals), 1)   AS avg_stl,
       ROUND(AVG(blocks), 1)   AS avg_blk,
       ROUND(AVG(turnovers), 1) AS avg_to,
       ROUND(AVG(minutes_played), 1) AS avg_min
FROM   player_game_stats;
"""
# For heatmap, get per-player career averages with enough games
q6b = """
SELECT p.player_name,
       AVG(s.points)          AS pts,
       AVG(s.assists)         AS ast,
       AVG(s.rebounds)        AS reb,
       AVG(s.steals)          AS stl,
       AVG(s.blocks)          AS blk,
       AVG(s.turnovers)       AS tov,
       AVG(s.minutes_played)  AS min
FROM   player_game_stats s
JOIN   players p ON s.player_id = p.player_id
GROUP  BY s.player_id
HAVING COUNT(*) >= 200;
"""
df6 = pd.read_sql(q6b, con)
corr = df6[["pts", "ast", "reb", "stl", "blk", "tov", "min"]].corr()

fig, ax = plt.subplots(figsize=(8, 7))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0,
            square=True, linewidths=0.5, ax=ax,
            xticklabels=["Points", "Assists", "Rebounds", "Steals",
                          "Blocks", "Turnovers", "Minutes"],
            yticklabels=["Points", "Assists", "Rebounds", "Steals",
                          "Blocks", "Turnovers", "Minutes"])
ax.set_title("Stat Correlation Matrix (Players with 200+ Games)")
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/06_stat_correlation.png")
plt.close()
print("Chart 6 saved: Stat Correlation Heatmap")


con.close()
print(f"\nAll charts saved to ./{OUT_DIR}/")
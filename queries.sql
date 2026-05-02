-- NBA Player Efficiency Analysis
-- Research question: Which players produce the most per minute played,
-- and do coaches reward efficient players with more playing time?
--
-- Efficiency formula (NBA standard):
--   (PTS + REB + AST + STL + BLK - missed_FG - missed_FT - TO) / minutes_played


-- Query 1: Multi-table JOIN
-- Average efficiency rating per player across all games they appeared in.
-- Requires a meaningful sample: at least 500 total minutes played.
SELECT
    p.player_name,
    t.nickname                              AS team,
    COUNT(pgs.game_id)                      AS games_played,
    ROUND(SUM(pgs.minutes_played), 1)       AS total_minutes,
    ROUND(AVG(pgs.points), 1)               AS avg_points,
    ROUND(AVG(
        (pgs.points + pgs.rebounds + pgs.assists + pgs.steals + pgs.blocks
         - (pgs.fg_attempted - pgs.fg_made)
         - (pgs.ft_attempted - pgs.ft_made)
         - pgs.turnovers)
        / pgs.minutes_played
    ), 3)                                   AS efficiency_per_min
FROM player_game_stats pgs
JOIN players p ON pgs.player_id = p.player_id
JOIN teams   t ON pgs.team_id   = t.team_id
GROUP BY pgs.player_id
HAVING SUM(pgs.minutes_played) >= 500
ORDER BY efficiency_per_min DESC
LIMIT 20;


-- Query 2: GROUP BY with aggregation
-- Which teams field the most efficient rosters on average?
-- Helps connect individual efficiency to team-level outcomes.
SELECT
    t.city,
    t.nickname                              AS team,
    COUNT(DISTINCT pgs.player_id)           AS roster_size,
    ROUND(SUM(pgs.minutes_played), 0)       AS total_team_minutes,
    ROUND(AVG(
        (pgs.points + pgs.rebounds + pgs.assists + pgs.steals + pgs.blocks
         - (pgs.fg_attempted - pgs.fg_made)
         - (pgs.ft_attempted - pgs.ft_made)
         - pgs.turnovers)
        / pgs.minutes_played
    ), 3)                                   AS avg_roster_efficiency
FROM player_game_stats pgs
JOIN teams t ON pgs.team_id = t.team_id
GROUP BY pgs.team_id
ORDER BY avg_roster_efficiency DESC;


-- Query 3: CTE
-- Most efficient player on each team (minimum 200 minutes to qualify).
-- Shows the top performer per roster — useful for comparing stars across franchises.
WITH player_efficiency AS (
    SELECT
        pgs.player_id,
        pgs.team_id,
        p.player_name,
        SUM(pgs.minutes_played)  AS total_minutes,
        AVG(
            (pgs.points + pgs.rebounds + pgs.assists + pgs.steals + pgs.blocks
             - (pgs.fg_attempted - pgs.fg_made)
             - (pgs.ft_attempted - pgs.ft_made)
             - pgs.turnovers)
            / pgs.minutes_played
        )                        AS efficiency_per_min
    FROM player_game_stats pgs
    JOIN players p ON pgs.player_id = p.player_id
    GROUP BY pgs.player_id, pgs.team_id
    HAVING SUM(pgs.minutes_played) >= 200
),
ranked AS (
    SELECT
        pe.*,
        t.nickname AS team,
        RANK() OVER (PARTITION BY pe.team_id ORDER BY pe.efficiency_per_min DESC) AS team_rank
    FROM player_efficiency pe
    JOIN teams t ON pe.team_id = t.team_id
)
SELECT
    player_name,
    team,
    ROUND(total_minutes, 0)       AS total_minutes,
    ROUND(efficiency_per_min, 3)  AS efficiency_per_min
FROM ranked
WHERE team_rank = 1
ORDER BY efficiency_per_min DESC;


-- Query 4: Filtering on derived data
-- Players who perform above the league-average efficiency.
-- Shows how far above (or below) average each qualifying player lands.
WITH league_avg AS (
    SELECT AVG(
        (pgs.points + pgs.rebounds + pgs.assists + pgs.steals + pgs.blocks
         - (pgs.fg_attempted - pgs.fg_made)
         - (pgs.ft_attempted - pgs.ft_made)
         - pgs.turnovers)
        / pgs.minutes_played
    ) AS avg_efficiency
    FROM player_game_stats pgs
),
player_eff AS (
    SELECT
        p.player_name,
        t.nickname AS team,
        SUM(pgs.minutes_played) AS total_minutes,
        AVG(
            (pgs.points + pgs.rebounds + pgs.assists + pgs.steals + pgs.blocks
             - (pgs.fg_attempted - pgs.fg_made)
             - (pgs.ft_attempted - pgs.ft_made)
             - pgs.turnovers)
            / pgs.minutes_played
        ) AS efficiency_per_min
    FROM player_game_stats pgs
    JOIN players p ON pgs.player_id = p.player_id
    JOIN teams   t ON pgs.team_id   = t.team_id
    GROUP BY pgs.player_id
    HAVING SUM(pgs.minutes_played) >= 500
)
SELECT
    pe.player_name,
    pe.team,
    ROUND(pe.total_minutes, 0)                                          AS total_minutes,
    ROUND(pe.efficiency_per_min, 3)                                     AS efficiency_per_min,
    ROUND(la.avg_efficiency, 3)                                         AS league_avg,
    ROUND((pe.efficiency_per_min - la.avg_efficiency)
          / la.avg_efficiency * 100, 1)                                 AS pct_above_avg
FROM player_eff pe, league_avg la
WHERE pe.efficiency_per_min > la.avg_efficiency
ORDER BY pct_above_avg DESC;


-- Query 5: Non-obvious conclusion
-- Do coaches actually reward efficient players with more playing time?
-- Splits all qualifying players into 4 efficiency quartiles and compares
-- their average minutes per game. If coaching decisions track efficiency,
-- minutes should rise with each quartile.
WITH player_stats AS (
    SELECT
        pgs.player_id,
        AVG(pgs.minutes_played) AS avg_minutes_per_game,
        AVG(
            (pgs.points + pgs.rebounds + pgs.assists + pgs.steals + pgs.blocks
             - (pgs.fg_attempted - pgs.fg_made)
             - (pgs.ft_attempted - pgs.ft_made)
             - pgs.turnovers)
            / pgs.minutes_played
        )                       AS efficiency_per_min,
        COUNT(pgs.game_id)      AS games_played
    FROM player_game_stats pgs
    GROUP BY pgs.player_id
    HAVING COUNT(pgs.game_id) >= 20
),
quartiles AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY efficiency_per_min) AS efficiency_quartile
    FROM player_stats
)
SELECT
    efficiency_quartile                         AS quartile,
    COUNT(*)                                    AS player_count,
    ROUND(AVG(avg_minutes_per_game), 1)         AS avg_minutes_per_game,
    ROUND(AVG(efficiency_per_min), 3)           AS avg_efficiency_per_min
FROM quartiles
GROUP BY efficiency_quartile
ORDER BY efficiency_quartile;

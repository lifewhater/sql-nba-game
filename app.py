# Project is about NBA Player efficiency. 
import kagglehub
import sqlite3
import pandas as pd
import argparse

DB_PATH = "nba.db"

def convert_minutes(val):
    """Convert 'MM:SS' string to decimal minutes. Returns None for DNP entries."""
    if pd.isna(val) or str(val).strip() in ('', 'None', 'nan'):
        return None
    s = str(val).strip()
    if ':' in s:
        parts = s.split(':')
        try:
            return int(parts[0]) + float(parts[1]) / 60
        except ValueError:
            return None
    try:
        return float(s)
    except ValueError:
        return None

def create_schema(con):
    con.executescript("""
        PRAGMA foreign_keys = OFF;

        DROP TABLE IF EXISTS player_game_stats;
        DROP TABLE IF EXISTS rankings;
        DROP TABLE IF EXISTS players;
        DROP TABLE IF EXISTS games;
        DROP TABLE IF EXISTS teams;

        CREATE TABLE teams (
            team_id             INTEGER PRIMARY KEY,
            abbreviation        TEXT    NOT NULL UNIQUE,
            nickname            TEXT    NOT NULL,
            year_founded        INTEGER NOT NULL,
            city                TEXT    NOT NULL,
            arena               TEXT,
            arena_capacity      INTEGER CHECK (arena_capacity > 0),
            owner               TEXT,
            general_manager     TEXT,
            head_coach          TEXT,
            dleague_affiliation TEXT
        );

        CREATE TABLE games (
            game_id         INTEGER PRIMARY KEY,
            game_date       TEXT    NOT NULL,
            season          INTEGER NOT NULL,
            home_team_id    INTEGER NOT NULL,
            visitor_team_id INTEGER NOT NULL,
            pts_home        INTEGER CHECK (pts_home >= 0),
            pts_away        INTEGER CHECK (pts_away >= 0),
            home_team_wins  INTEGER NOT NULL CHECK (home_team_wins IN (0, 1)),
            FOREIGN KEY (home_team_id)    REFERENCES teams(team_id),
            FOREIGN KEY (visitor_team_id) REFERENCES teams(team_id)
        );

        CREATE TABLE players (
            player_id   INTEGER PRIMARY KEY,
            player_name TEXT    NOT NULL,
            team_id     INTEGER,
            FOREIGN KEY (team_id) REFERENCES teams(team_id)
        );

        CREATE TABLE player_game_stats (
            game_id         INTEGER NOT NULL,
            player_id       INTEGER NOT NULL,
            team_id         INTEaGER NOT NULL,
            minutes_played  REAL    NOT NULL CHECK (minutes_played > 0),
            points          INTEGER NOT NULL CHECK (points >= 0),
            rebounds        INTEGER NOT NULL CHECK (rebounds >= 0),
            assists         INTEGER NOT NULL CHECK (assists >= 0),
            steals          INTEGER NOT NULL CHECK (steals >= 0),
            blocks          INTEGER NOT NULL CHECK (blocks >= 0),
            turnovers       INTEGER NOT NULL CHECK (turnovers >= 0),
            fg_made         INTEGER          CHECK (fg_made >= 0),
            fg_attempted    INTEGER          CHECK (fg_attempted >= 0),
            fg3_made        INTEGER          CHECK (fg3_made >= 0),
            fg3_attempted   INTEGER          CHECK (fg3_attempted >= 0),
            ft_made         INTEGER          CHECK (ft_made >= 0),
            ft_attempted    INTEGER          CHECK (ft_attempted >= 0),
            plus_minus      REAL,
            PRIMARY KEY (game_id, player_id),
            FOREIGN KEY (game_id)   REFERENCES games(game_id),
            FOREIGN KEY (player_id) REFERENCES players(player_id),
            FOREIGN KEY (team_id)   REFERENCES teams(team_id)
        );

        CREATE TABLE rankings (
            team_id        INTEGER NOT NULL,
            standings_date TEXT    NOT NULL,
            season_id      TEXT    NOT NULL,
            conference     TEXT    NOT NULL CHECK (conference IN ('East', 'West')),
            wins           INTEGER NOT NULL CHECK (wins >= 0),
            losses         INTEGER NOT NULL CHECK (losses >= 0),
            win_pct        REAL             CHECK (win_pct BETWEEN 0 AND 1),
            PRIMARY KEY (team_id, standings_date),
            FOREIGN KEY (team_id) REFERENCES teams(team_id)
        );
    """)
    print("Schema created.")

def load_data(path, con):
    # --- Teams ---
    # Cleaning: drop LEAGUE_ID/MIN_YEAR/MAX_YEAR (not meaningful), replace arena_capacity=0 with NULL
    teams = pd.read_csv(f"{path}/teams.csv")
    teams = teams[['TEAM_ID', 'ABBREVIATION', 'NICKNAME', 'YEARFOUNDED', 'CITY',
                   'ARENA', 'ARENACAPACITY', 'OWNER', 'GENERALMANAGER', 'HEADCOACH',
                   'DLEAGUEAFFILIATION']]
    teams.columns = ['team_id', 'abbreviation', 'nickname', 'year_founded', 'city',
                     'arena', 'arena_capacity', 'owner', 'general_manager', 'head_coach',
                     'dleague_affiliation']
    teams['arena_capacity'] = teams['arena_capacity'].replace(0, None)
    teams.to_sql('teams', con, if_exists='append', index=False)
    print(f"Loaded {len(teams)} teams")

    # --- Games ---
    # Cleaning: drop derived team-level FG/FT/3PT% columns (computable from player_game_stats),
    #           drop rows missing home_team_wins, deduplicate on game_id
    games = pd.read_csv(f"{path}/games.csv")
    games = games[['GAME_ID', 'GAME_DATE_EST', 'SEASON', 'HOME_TEAM_ID',
                   'VISITOR_TEAM_ID', 'PTS_home', 'PTS_away', 'HOME_TEAM_WINS']]
    games.columns = ['game_id', 'game_date', 'season', 'home_team_id',
                     'visitor_team_id', 'pts_home', 'pts_away', 'home_team_wins']
    games = games.dropna(subset=['home_team_wins'])
    games['home_team_wins'] = games['home_team_wins'].astype(int)
    games = games.drop_duplicates(subset=['game_id'])
    games.to_sql('games', con, if_exists='append', index=False)
    print(f"Loaded {len(games)} games")

    # --- Players ---
    # Cleaning: a player appears once per season — keep only their most recent team
    players = pd.read_csv(f"{path}/players.csv")
    players = players.sort_values('SEASON', ascending=False)
    players = players.drop_duplicates(subset=['PLAYER_ID'], keep='first')
    players = players[['PLAYER_ID', 'PLAYER_NAME', 'TEAM_ID']]
    players.columns = ['player_id', 'player_name', 'team_id']
    players.to_sql('players', con, if_exists='append', index=False)
    print(f"Loaded {len(players)} players")

    # --- Player Game Stats ---
    # Cleaning:
    #   1. Convert MIN from "MM:SS" string to decimal minutes
    #   2. Remove DNP rows (null minutes or zero minutes)
    #   3. Deduplicate on (game_id, player_id)
    #   4. Drop FG_PCT / FG3_PCT / FT_PCT — derived from FGM/FGA etc. (redundant column removal)
    #   5. Drop TEAM_ABBREVIATION / TEAM_CITY — already in teams table (redundant)
    #   6. Fill null stat values with 0 (player played but stat was not recorded)
    details = pd.read_csv(f"{path}/games_details.csv")
    details['MIN'] = details['MIN'].apply(convert_minutes)
    details = details.dropna(subset=['MIN', 'PTS'])
    details = details[details['MIN'] > 0]
    details = details.drop_duplicates(subset=['GAME_ID', 'PLAYER_ID'])

    # Add players that appear in game logs but are missing from players.csv
    known_ids = set(pd.read_sql("SELECT player_id FROM players", con)['player_id'])
    missing = (details[~details['PLAYER_ID'].isin(known_ids)]
               [['PLAYER_ID', 'PLAYER_NAME', 'TEAM_ID']]
               .drop_duplicates('PLAYER_ID'))
    if len(missing) > 0:
        missing.columns = ['player_id', 'player_name', 'team_id']
        missing.to_sql('players', con, if_exists='append', index=False)
        print(f"Added {len(missing)} players missing from players.csv")

    # Filter to games that exist in the games table (avoid FK violations)
    known_games = set(pd.read_sql("SELECT game_id FROM games", con)['game_id'])
    details = details[details['GAME_ID'].isin(known_games)]

    details = details[['GAME_ID', 'PLAYER_ID', 'TEAM_ID', 'MIN',
                       'FGM', 'FGA', 'FG3M', 'FG3A', 'FTM', 'FTA',
                       'REB', 'AST', 'STL', 'BLK', 'TO', 'PTS', 'PLUS_MINUS']]
    details.columns = ['game_id', 'player_id', 'team_id', 'minutes_played',
                       'fg_made', 'fg_attempted', 'fg3_made', 'fg3_attempted',
                       'ft_made', 'ft_attempted', 'rebounds', 'assists',
                       'steals', 'blocks', 'turnovers', 'points', 'plus_minus']
    stat_cols = ['fg_made', 'fg_attempted', 'fg3_made', 'fg3_attempted',
                 'ft_made', 'ft_attempted', 'rebounds', 'assists',
                 'steals', 'blocks', 'turnovers', 'points']
    details[stat_cols] = details[stat_cols].fillna(0).astype(int)
    details.to_sql('player_game_stats', con, if_exists='append', index=False)
    print(f"Loaded {len(details)} player game stats")

    # --- Rankings ---
    # Cleaning: deduplicate on (team_id, standings_date), filter to valid conference values,
    #           clip win_pct to [0, 1] to satisfy CHECK constraint
    ranking = pd.read_csv(f"{path}/ranking.csv")
    ranking = ranking[['TEAM_ID', 'STANDINGSDATE', 'SEASON_ID', 'CONFERENCE', 'W', 'L', 'W_PCT']]
    ranking.columns = ['team_id', 'standings_date', 'season_id', 'conference', 'wins', 'losses', 'win_pct']
    ranking = ranking[ranking['conference'].isin(['East', 'West'])]
    ranking['win_pct'] = ranking['win_pct'].clip(0, 1)
    ranking = ranking.drop_duplicates(subset=['team_id', 'standings_date'])
    ranking.to_sql('rankings', con, if_exists='append', index=False)
    print(f"Loaded {len(ranking)} ranking entries")

def main():
    parser = argparse.ArgumentParser(description='NBA player efficiency database loader')
    parser.add_argument('--rebuild', action='store_true',
                        help='Drop and recreate all tables before loading data')
    parser.add_argument('--schema-only', action='store_true',
                        help='Create schema only, skip data loading')
    args = parser.parse_args()

    con = sqlite3.connect(DB_PATH)

    if args.rebuild or args.schema_only:
        create_schema(con)

    if not args.schema_only:
        path = kagglehub.dataset_download("nathanlauga/nba-games")
        load_data(path, con)

    con.close()
    print("Done.")

if __name__ == "__main__":
    main()

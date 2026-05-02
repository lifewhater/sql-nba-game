PRAGMA foreign_keys = ON;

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

-- Primary key is composite (game_id, player_id) because a player appears once per game.
-- FG_PCT / FG3_PCT / FT_PCT are intentionally excluded — they are derived from
-- fg_made/fg_attempted etc. and storing them would violate BCNF (derived column).
CREATE TABLE player_game_stats (
    game_id         INTEGER NOT NULL,
    player_id       INTEGER NOT NULL,
    team_id         INTEGER NOT NULL,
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

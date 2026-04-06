"""
CMPT 371 A3: Battleship game database

This file is a very simple sqlite3 database for tracking usernames and the results history
This is beyond the requirements of this assignment, but we wanted a way to assign a username to a user and track their
match history before entering a game. There is no secure login / session management, just a simple username and store the match history
associated with this user.
"""
import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parents[1] / "battleship.db"

def _connect():
    # Create a short-lived SQLite connection
    return sqlite3.connect(DATABASE_PATH)

def init_db():
    # Create required tables if they do not already exist
    with _connect() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE COLLATE NOCASE NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS game_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                opponent_username TEXT NOT NULL,
                outcome TEXT NOT NULL,                  -- WIN or LOSS
                ships_sunk INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_game_results_user_id ON game_results(user_id)"
        )
        connection.commit()


def _normalize_username(username):
    # Trim and normalize username input
    return (username or "").strip()


def user_exists(username):
    # Return True if the username is already present
    normalized_username = _normalize_username(username)
    if not normalized_username:
        return False

    with _connect() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE",
            (normalized_username,),
        )
        return cursor.fetchone() is not None


def get_or_create_user(username):
    """
    Ensure user exists.
    Returns: (stored_username, was_created_bool)
    """
    normalized_username = _normalize_username(username)
    if not normalized_username:
        return None, False

    with _connect() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT username FROM users WHERE username = ? COLLATE NOCASE",
            (normalized_username,),
        )
        existing_row = cursor.fetchone()
        if existing_row:
            return existing_row[0], False

        cursor.execute("INSERT INTO users(username) VALUES(?)", (normalized_username,))
        connection.commit()
        return normalized_username, True


def _get_user_id(connection, username):
    # Fetch user id by username. Returns None if not found
    cursor = connection.cursor()
    cursor.execute(
        "SELECT id FROM users WHERE username = ? COLLATE NOCASE",
        (username,),
    )
    row = cursor.fetchone()
    return row[0] if row else None


def record_match_result(player_one_username, player_two_username, winner_username, player_one_ships_sunk, player_two_ships_sunk):
    # Persist one completed match as 2 rows (one row per user perspective)
    with _connect() as connection:
        cursor = connection.cursor()

        # Ensure users exist before writing result rows.
        get_or_create_user(player_one_username)
        get_or_create_user(player_two_username)

        player_one_id = _get_user_id(connection, player_one_username)
        player_two_id = _get_user_id(connection, player_two_username)

        player_one_outcome = "WIN" if winner_username.lower() == player_one_username.lower() else "LOSS"
        player_two_outcome = "WIN" if winner_username.lower() == player_two_username.lower() else "LOSS"

        cursor.execute(
            """
            INSERT INTO game_results(user_id, opponent_username, outcome, ships_sunk)
            VALUES (?, ?, ?, ?)
            """,
            (player_one_id, player_two_username, player_one_outcome, player_one_ships_sunk),
        )
        cursor.execute(
            """
            INSERT INTO game_results(user_id, opponent_username, outcome, ships_sunk)
            VALUES (?, ?, ?, ?)
            """,
            (player_two_id, player_one_username, player_two_outcome, player_two_ships_sunk),
        )

        connection.commit()


def get_user_history(username, limit=25):
    """
    Return (records, stats) for one user.
    records: recent games
    stats: total_games, wins, losses, total_ships_sunk
    """
    normalized_username = _normalize_username(username)
    if not normalized_username:
        return [], {"total_games": 0, "wins": 0, "losses": 0, "total_ships_sunk": 0}

    with _connect() as connection:
        cursor = connection.cursor()
        user_id = _get_user_id(connection, normalized_username)
        if user_id is None:
            return [], {"total_games": 0, "wins": 0, "losses": 0, "total_ships_sunk": 0}

        cursor.execute(
            """
            SELECT opponent_username, outcome, ships_sunk, created_at
            FROM game_results
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        )
        rows = cursor.fetchall()

        records = [
            {
                "opponent": row[0],
                "outcome": row[1],
                "ships_sunk": row[2],
                "played_at": row[3],
            }
            for row in rows
        ]

        cursor.execute(
            """
            SELECT
                COUNT(*) as total_games,
                SUM(CASE WHEN outcome = 'WIN' THEN 1 ELSE 0 END) as wins,
                SUM(CASE WHEN outcome = 'LOSS' THEN 1 ELSE 0 END) as losses,
                COALESCE(SUM(ships_sunk), 0) as total_ships_sunk
            FROM game_results
            WHERE user_id = ?
            """,
            (user_id,),
        )
        summary = cursor.fetchone()

        stats = {
            "total_games": summary[0] or 0,
            "wins": summary[1] or 0,
            "losses": summary[2] or 0,
            "total_ships_sunk": summary[3] or 0,
        }

        return records, stats
"""Central SQLite persistence layer for EchoM.

All cogs must use get_db_connection(); do not maintain module-local database paths.
"""
import os
import sqlite3
from pathlib import Path


def _database_path():
    configured = os.getenv("DATABASE_PATH")
    if configured:
        path = Path(configured).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        return str(path)
    # Railway persistent volume used by the original main.py deployment.
    if Path("/data").is_dir():
        return "/data/database.db"
    if Path("/app/data").is_dir():
        return "/app/data/economy.db"
    Path("data").mkdir(parents=True, exist_ok=True)
    return str(Path("data") / "economy.db")


DATABASE_PATH = _database_path()


class ClosingConnection(sqlite3.Connection):
    """Make ``with connection`` release the underlying SQLite handle as well."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def get_db_connection():
    """Return a configured SQLite connection with predictable concurrency settings."""
    conn = sqlite3.connect(DATABASE_PATH, timeout=30.0, isolation_level="DEFERRED", factory=ClosingConnection)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn


def _ensure_columns(conn, table, columns):
    existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for name, definition in columns:
        if name not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")


def init_db():
    """Create all shared tables and safely migrate older EchoM databases."""
    user_columns = [
        ("balance", "INTEGER NOT NULL DEFAULT 500"), ("xp", "INTEGER NOT NULL DEFAULT 0"),
        ("fiery_xp", "INTEGER NOT NULL DEFAULT 0"), ("fiery_level", "INTEGER NOT NULL DEFAULT 1"),
        ("level", "INTEGER NOT NULL DEFAULT 1"), ("wins", "INTEGER NOT NULL DEFAULT 0"),
        ("kills", "INTEGER NOT NULL DEFAULT 0"), ("deaths", "INTEGER NOT NULL DEFAULT 0"),
        ("duel_wins", "INTEGER NOT NULL DEFAULT 0"), ("bio", "TEXT DEFAULT 'A tribute.'"),
        ("last_daily", "TEXT"), ("last_weekly", "TEXT"), ("last_monthly", "TEXT"),
        ("class", "TEXT DEFAULT 'None'"), ("last_work", "TEXT"), ("last_beg", "TEXT"),
        ("last_cumcleaner", "TEXT"), ("last_pimp", "TEXT"), ("last_experiment", "TEXT"),
        ("last_mystery", "TEXT"), ("last_flirt", "TEXT"), ("first_bloods", "INTEGER DEFAULT 0"),
        ("games_played", "INTEGER DEFAULT 0"), ("top_2", "INTEGER DEFAULT 0"),
        ("top_3", "INTEGER DEFAULT 0"), ("top_4", "INTEGER DEFAULT 0"), ("top_5", "INTEGER DEFAULT 0"),
        ("current_win_streak", "INTEGER DEFAULT 0"), ("max_win_streak", "INTEGER DEFAULT 0"),
        ("current_kill_streak", "INTEGER DEFAULT 0"), ("max_kill_streak", "INTEGER DEFAULT 0"),
        ("titles", "TEXT DEFAULT '[]'"), ("spouse", "INTEGER"), ("marriage_date", "TEXT"),
        ("last_daily_streak", "TEXT"), ("last_weekly_streak", "TEXT"), ("last_monthly_streak", "TEXT"),
        ("daily_streak", "INTEGER DEFAULT 0"), ("weekly_streak", "INTEGER DEFAULT 0"),
        ("monthly_streak", "INTEGER DEFAULT 0"), ("streak_alerts", "INTEGER DEFAULT 1"),
        ("premium_type", "TEXT DEFAULT 'Free'"), ("premium_date", "TEXT"),
        ("last_slut", "TEXT"), ("last_cuckhold", "TEXT"), ("last_deepthroat", "TEXT"),
        ("last_spit", "TEXT"), ("last_tease", "TEXT"),
    ]
    with get_db_connection() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY)")
        _ensure_columns(conn, "users", user_columns)
        conn.execute("""CREATE TABLE IF NOT EXISTS global_stats (
            id INTEGER PRIMARY KEY, total_games INTEGER NOT NULL DEFAULT 0,
            total_kills INTEGER NOT NULL DEFAULT 0, total_deaths INTEGER NOT NULL DEFAULT 0,
            first_deaths INTEGER NOT NULL DEFAULT 0)""")
        _ensure_columns(conn, "global_stats", [("total_kills", "INTEGER DEFAULT 0"), ("total_deaths", "INTEGER DEFAULT 0"), ("first_deaths", "INTEGER DEFAULT 0")])
        conn.execute("INSERT OR IGNORE INTO global_stats (id) VALUES (1)")
        conn.execute("""CREATE TABLE IF NOT EXISTS game_config (
            id INTEGER PRIMARY KEY, game_edition INTEGER DEFAULT 1, nsfw_mode INTEGER DEFAULT 0)""")
        conn.execute("INSERT OR IGNORE INTO game_config (id, game_edition, nsfw_mode) VALUES (1, 1, 0)")
        conn.execute("CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT)")
        conn.execute("""CREATE TABLE IF NOT EXISTS relationships (
            user_one INTEGER NOT NULL, user_two INTEGER NOT NULL, type TEXT,
            shared_luck REAL DEFAULT 0.0, passive_income REAL DEFAULT 0.0,
            shared_protection REAL DEFAULT 0.0, PRIMARY KEY (user_one, user_two))""")
        _ensure_columns(conn, "relationships", [("shared_luck", "REAL DEFAULT 0.0"), ("passive_income", "REAL DEFAULT 0.0"), ("shared_protection", "REAL DEFAULT 0.0")])
        conn.execute("""CREATE TABLE IF NOT EXISTS contracts (
            dominant_id INTEGER, submissive_id INTEGER PRIMARY KEY, expiry TEXT,
            tax_rate REAL DEFAULT 0.2)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS duel_history (
            winner_id INTEGER, loser_id INTEGER, win_count INTEGER DEFAULT 0,
            PRIMARY KEY (winner_id, loser_id))""")
        quest_cols = ["user_id INTEGER PRIMARY KEY"] + [f"d{i} INTEGER DEFAULT 0" for i in range(1, 21)] + [f"w{i} INTEGER DEFAULT 0" for i in range(1, 21)] + ["last_reset TEXT"]
        conn.execute(f"CREATE TABLE IF NOT EXISTS quests ({', '.join(quest_cols)})")
        _ensure_columns(conn, "quests", [(f"d{i}", "INTEGER DEFAULT 0") for i in range(1, 21)] + [(f"w{i}", "INTEGER DEFAULT 0") for i in range(1, 21)] + [("last_reset", "TEXT")])
        conn.execute("""CREATE TABLE IF NOT EXISTS active_boosts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            boost_key TEXT NOT NULL, multiplier REAL NOT NULL DEFAULT 1.0,
            expires_at TEXT, source_item TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_active_boosts_user ON active_boosts(user_id, expires_at)")
        conn.execute("CREATE TABLE IF NOT EXISTS ignis_settings (guild_id INTEGER PRIMARY KEY, role_id INTEGER)")
        conn.execute("CREATE TABLE IF NOT EXISTS lobby_participants (guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, PRIMARY KEY (guild_id, user_id))")
        conn.execute("CREATE TABLE IF NOT EXISTS sfw_lobby_participants (guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, PRIMARY KEY (guild_id, user_id))")
        conn.execute("CREATE TABLE IF NOT EXISTS user_pets (guild_id INTEGER, user_id INTEGER, pet_name TEXT, rarity TEXT, luck_boost REAL, avatar_owner_id INTEGER, avatar_owner_name TEXT, PRIMARY KEY (guild_id, user_id, pet_name))")
        conn.execute("CREATE TABLE IF NOT EXISTS crime_lobby_participants (guild_id INTEGER, user_id INTEGER, team_num INTEGER, slot_num INTEGER)")
        conn.execute("CREATE TABLE IF NOT EXISTS crime_server_stats (guild_id INTEGER PRIMARY KEY, server_edition INTEGER DEFAULT 1)")
        conn.execute("CREATE TABLE IF NOT EXISTS reaction_roles (message_id INTEGER, emoji TEXT, role_id INTEGER)")
        conn.commit()


def get_user(user_id):
    """Fetch a user, creating the default account atomically if necessary."""
    with get_db_connection() as conn:
        conn.execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (int(user_id),))
        return conn.execute("SELECT * FROM users WHERE id = ?", (int(user_id),)).fetchone()


def save_game_config(game_edition, nsfw_mode_active):
    with get_db_connection() as conn:
        conn.execute("UPDATE game_config SET game_edition = ?, nsfw_mode = ? WHERE id = 1", (int(game_edition), int(bool(nsfw_mode_active))))
        conn.commit()


def load_game_config():
    with get_db_connection() as conn:
        row = conn.execute("SELECT game_edition, nsfw_mode FROM game_config WHERE id = 1").fetchone()
        return (int(row["game_edition"]), bool(row["nsfw_mode"])) if row else (1, False)


def massivereset():
    """Delete player progression while retaining schema and global configuration."""
    with get_db_connection() as conn:
        for table in ("users", "contracts", "duel_history", "quests", "active_boosts"):
            conn.execute(f"DELETE FROM {table}")
        conn.execute("UPDATE global_stats SET total_games=0, total_kills=0, total_deaths=0, first_deaths=0 WHERE id=1")
        conn.commit()


# Safe for imports from older modules; main.py calls this explicitly at startup.

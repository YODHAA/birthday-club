import hashlib
import os
import secrets
import sqlite3
from datetime import datetime

def _resolve_db_path() -> str:
    custom = os.environ.get("SQLITE_PATH", "").strip()
    if custom:
        parent = os.path.dirname(os.path.abspath(custom))
        if parent:
            os.makedirs(parent, exist_ok=True)
        return custom
    if os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
        return "/tmp/birthday_club.db"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "birthday_club.db")


DB_PATH = _resolve_db_path()

_PG_INITIALIZED = False

MONTH_NAMES = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]

DEFAULT_JOKES = [
    (1, "Why did the January birthday cake go to therapy? It had too many layers to unpack for the New Year!"),
    (1, "January birthdays are special — you're literally the reason everyone breaks their New Year's diet!"),
    (2, "Why are February birthdays the coolest? Because even the calendar couldn't handle more than 28 days of this awesomeness!"),
    (2, "What do you give a teammate born in February? A sweater and a double slice of cake to stay warm!"),
    (3, "Why do March birthday folks always win at team games? Because they spring into action!"),
    (3, "March birthdays: the official start of spring and the unofficial start of eating cake before lunch."),
    (4, "No April Fools here — we really did get you cake! (Okay, mostly so we could eat it too.)"),
    (4, "Why did the April birthday star bring an umbrella to the office party? Because we're showering them with wishes!"),
    (5, "May your birthday be as bright as your Slack status when you're actually on PTO!"),
    (5, "What did the cake say to the May birthday crew? 'May the frosting be with you!'"),
    (6, "June birthdays are proof that sunshine comes in human form — and also in mango cake form!"),
    (6, "Why do June birthday parties never run out of energy? Halfway through the year, twice the celebration!"),
    (7, "July birthdays: because fireworks weren't enough, we needed cake too!"),
    (7, "Why did the July birthday team ask for ice cream cake? Because regular cake couldn't handle their chill!"),
    (8, "August birthday folks don't get older — they just level up their legendary status!"),
    (8, "What's the best thing about an August birthday? Nobody can argue with a mid-year cake break!"),
    (9, "September birthdays are like great code deployments: crisp, reliable, and always worth celebrating!"),
    (9, "Why did the September birthday star get promoted? Because they always bring great fall-ow through!"),
    (10, "October birthdays: the only time it's totally acceptable to eat cake AND candy in the same meeting!"),
    (10, "What's spookier than Halloween? Forgetting an October teammate's birthday! Good thing we have this app."),
    (11, "November birthdays give the whole team one extra thing to be genuinely thankful for — free cake!"),
    (11, "Why are November birthday people the best teammates? They're warm, cozy, and always bring good vibes!"),
    (12, "December birthdays: you survived the whole year AND still deserve your own non-holiday-wrapped birthday cake!"),
    (12, "Why did the December birthday star smile at the office party? Because two celebrations in one month is elite efficiency!"),
]

DEFAULT_POLL_TEMPLATES = [
    ("Cake Flavor", ["Belgian Chocolate Truffle", "Red Velvet Cream Cheese", "Fresh Fruit & Cream", "Butterscotch Crunch"]),
    ("Celebration Day", ["Last Friday of the Month", "3rd Thursday Afternoon", "Mid-Month Wednesday", "First Friday"]),
    ("Venue / Format", ["Office Pantry Party", "Team Lunch Out", "Cafeteria + Fun Games", "Evening Coffee & Cake"]),
]


def get_database_url() -> str:
    url = (os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or "").strip()
    # Normalize legacy postgres:// scheme (used by Heroku/Render/Dokku) to postgresql://
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


def is_postgres() -> bool:
    return bool(get_database_url())


def storage_label() -> str:
    url = get_database_url()
    if not url:
        return "sqlite"
    return "neon-postgres" if "neon.tech" in url else "postgres"


def hash_secret(secret: str, salt: str = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return f"{salt}${digest}"


def verify_secret(secret: str, stored: str) -> bool:
    try:
        salt, expected = stored.split("$", 1)
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return secrets.compare_digest(digest, expected)


class DBConn:
    """Thin unified wrapper for Postgres (Neon) and SQLite."""

    def __init__(self, raw_conn, postgres: bool):
        self._conn = raw_conn
        self.postgres = postgres

    def _adapt(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.postgres else sql

    def execute(self, sql: str, params=()):
        if self.postgres:
            cur = self._conn.cursor()
            cur.execute(self._adapt(sql), params)
            return cur
        return self._conn.execute(sql, params)

    def insert_returning_id(self, sql: str, params=()) -> int:
        if self.postgres:
            cur = self._conn.cursor()
            cur.execute(self._adapt(sql) + " RETURNING id", params)
            return int(cur.fetchone()["id"])
        cur = self._conn.execute(sql, params)
        return int(cur.lastrowid)

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()


def get_conn() -> DBConn:
    url = get_database_url()
    if url:
        import psycopg2
        import psycopg2.extras
        raw = psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)
        return DBConn(raw, postgres=True)
    raw = sqlite3.connect(DB_PATH)
    raw.row_factory = sqlite3.Row
    raw.execute("PRAGMA foreign_keys = ON;")
    return DBConn(raw, postgres=False)


def _create_tables(conn: DBConn):
    pk = "SERIAL PRIMARY KEY" if conn.postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
    num = "DOUBLE PRECISION" if conn.postgres else "REAL"

    ddl_statements = [
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            role TEXT NOT NULL CHECK(role IN ('member', 'admin')),
            display_name TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS members (
            id {pk},
            name TEXT NOT NULL,
            birth_month INTEGER NOT NULL CHECK(birth_month BETWEEN 1 AND 12),
            department TEXT DEFAULT '',
            avatar_emoji TEXT DEFAULT '🎂',
            avatar_color TEXT DEFAULT '#6366f1',
            created_at TEXT NOT NULL
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS wishes (
            id {pk},
            month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
            year INTEGER NOT NULL,
            target_member_id INTEGER NULL REFERENCES members(id) ON DELETE SET NULL,
            author_name TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS wish_reactions (
            id {pk},
            wish_id INTEGER NOT NULL REFERENCES wishes(id) ON DELETE CASCADE,
            emoji TEXT NOT NULL,
            reactor_name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(wish_id, emoji, reactor_name)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS month_reactions (
            id {pk},
            month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
            year INTEGER NOT NULL,
            emoji TEXT NOT NULL,
            reactor_name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(month, year, emoji, reactor_name)
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS jokes (
            id {pk},
            month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
            text TEXT NOT NULL,
            author_name TEXT DEFAULT 'Birthday Club',
            created_at TEXT NOT NULL
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS fund_transactions (
            id {pk},
            tx_type TEXT NOT NULL CHECK(tx_type IN ('credit', 'expense', 'adjustment')),
            amount {num} NOT NULL,
            month INTEGER NULL CHECK(month IS NULL OR (month BETWEEN 1 AND 12)),
            year INTEGER NOT NULL,
            description TEXT NOT NULL,
            payment_method TEXT DEFAULT 'manual',
            contributor_name TEXT DEFAULT '',
            payment_ref TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'approved' CHECK(status IN ('pending', 'approved', 'rejected')),
            created_by TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            reviewed_at TEXT NULL
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS polls (
            id {pk},
            month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
            year INTEGER NOT NULL,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS poll_options (
            id {pk},
            poll_id INTEGER NOT NULL REFERENCES polls(id) ON DELETE CASCADE,
            label TEXT NOT NULL
        )
        """,
        f"""
        CREATE TABLE IF NOT EXISTS poll_votes (
            id {pk},
            poll_id INTEGER NOT NULL REFERENCES polls(id) ON DELETE CASCADE,
            option_id INTEGER NOT NULL REFERENCES poll_options(id) ON DELETE CASCADE,
            voter_name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(poll_id, voter_name)
        )
        """,
    ]
    for stmt in ddl_statements:
        conn.execute(stmt)


def init_db(force: bool = False):
    global _PG_INITIALIZED
    if is_postgres() and _PG_INITIALIZED and not force:
        return

    conn = get_conn()
    try:
        _create_tables(conn)

        now = datetime.now()
        now_iso = now.isoformat(timespec="seconds")

        default_settings = {
            "team_name": "Birthday Club",
            "team_passcode_hash": hash_secret(os.environ.get("DEFAULT_TEAM_PASSCODE", "CHANGE_ME_TEAM")),
            "admin_pin_hash": hash_secret(os.environ.get("DEFAULT_ADMIN_PIN", "CHANGE_ME_ADMIN")),
            "upi_id": os.environ.get("DEFAULT_UPI_ID", "yourteam@upi"),
            "upi_payee_name": "Birthday Club Fund",
            "razorpay_key_id": "",
            "razorpay_key_secret": "",
            "razorpay_payment_link": os.environ.get("RAZORPAY_PAYMENT_LINK", "https://rzp.io/rzp/HiDVZ6Ln"),
            "currency_symbol": "₹",
        }
        for k, v in default_settings.items():
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO NOTHING",
                (k, v),
            )

        joke_count = conn.execute("SELECT COUNT(*) AS cnt FROM jokes").fetchone()["cnt"]
        if joke_count == 0:
            for m, text in DEFAULT_JOKES:
                conn.execute(
                    "INSERT INTO jokes (month, text, author_name, created_at) VALUES (?, ?, ?, ?)",
                    (m, text, "Birthday Bot", now_iso),
                )

        member_count = conn.execute("SELECT COUNT(*) AS cnt FROM members").fetchone()["cnt"]
        if member_count == 0:
            cur_m = now.month
            next_m = (cur_m % 12) + 1
            after_m = (next_m % 12) + 1
            sample_members = [
                ("Aarav Sharma", cur_m, "Engineering", "🚀", "#6366f1"),
                ("Priya Nair", cur_m, "Design", "🎨", "#ec4899"),
                ("Rohan Verma", next_m, "Product", "⚡", "#f59e0b"),
                ("Meera Iyer", next_m, "Operations", "🌟", "#10b981"),
                ("Kabir Joshi", after_m, "Marketing", "🎯", "#8b5cf6"),
            ]
            for name, bm, dept, emoji, color in sample_members:
                conn.execute(
                    "INSERT INTO members (name, birth_month, department, avatar_emoji, avatar_color, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (name, bm, dept, emoji, color, now_iso),
                )

            conn.execute(
                "INSERT INTO wishes (month, year, target_member_id, author_name, message, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (cur_m, now.year, None, "Team Bot", f"Happy {MONTH_NAMES[cur_m]} birthdays to our awesome stars! Drop your wishes and emojis below 🎉🎂", now_iso),
            )

        conn.commit()
        if is_postgres():
            _PG_INITIALIZED = True
    finally:
        conn.close()


def ensure_month_polls(conn: DBConn, month: int, year: int):
    existing = conn.execute(
        "SELECT COUNT(*) AS cnt FROM polls WHERE month = ? AND year = ?", (month, year)
    ).fetchone()["cnt"]
    if existing > 0:
        return
    now_iso = datetime.now().isoformat(timespec="seconds")
    for title, options in DEFAULT_POLL_TEMPLATES:
        poll_id = conn.insert_returning_id(
            "INSERT INTO polls (month, year, title, created_at) VALUES (?, ?, ?, ?)",
            (month, year, title, now_iso),
        )
        for opt in options:
            conn.execute(
                "INSERT INTO poll_options (poll_id, label) VALUES (?, ?)",
                (poll_id, opt),
            )
    conn.commit()


def get_setting(conn: DBConn, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn: DBConn, key: str, value: str):
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def get_fund_summary(conn: DBConn, year: int):
    # Automatic carry-forward from all previous years so balance rolls over every year without redeployment
    prev_rows = conn.execute(
        """
        SELECT tx_type, amount
        FROM fund_transactions
        WHERE year < ? AND status = 'approved'
        """,
        (year,),
    ).fetchall()

    carry_forward = 0.0
    for r in prev_rows:
        amt = float(r["amount"])
        if r["tx_type"] == "credit":
            carry_forward += amt
        elif r["tx_type"] == "expense":
            carry_forward -= amt
        elif r["tx_type"] == "adjustment":
            carry_forward += amt
    carry_forward = round(carry_forward, 2)

    rows = conn.execute(
        """
        SELECT tx_type, amount, month, status
        FROM fund_transactions
        WHERE year = ?
        """,
        (year,),
    ).fetchall()

    total_credits = 0.0
    total_expenses = 0.0
    total_adjustments = 0.0
    pending_count = 0
    pending_amount = 0.0
    monthly_expenses = {m: 0.0 for m in range(1, 13)}

    for r in rows:
        if r["status"] == "pending":
            pending_count += 1
            pending_amount += float(r["amount"])
            continue
        if r["status"] != "approved":
            continue
        amt = float(r["amount"])
        if r["tx_type"] == "credit":
            total_credits += amt
        elif r["tx_type"] == "expense":
            total_expenses += amt
            if r["month"]:
                monthly_expenses[r["month"]] += amt
        elif r["tx_type"] == "adjustment":
            total_adjustments += amt

    balance = round(carry_forward + total_credits + total_adjustments - total_expenses, 2)
    total_added = round(max(0.0, carry_forward) + total_credits, 2)
    return {
        "year": year,
        "carry_forward": carry_forward,
        "balance": balance,
        "total_added": total_added,
        "total_expenses": round(total_expenses, 2),
        "pending_count": pending_count,
        "pending_amount": round(pending_amount, 2),
        "monthly_expenses": [
            {"month": m, "month_name": MONTH_NAMES[m], "spent": round(monthly_expenses[m], 2)}
            for m in range(1, 13)
        ],
    }

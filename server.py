import argparse
import json
import mimetypes
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import cricket_analytics
import nosql_store

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "cricket_management.db"
SCHEMA_PATH = BASE_DIR / "db" / "schema.sql"
SEED_PATH = BASE_DIR / "db" / "seed.sql"
PUBLIC_DIR = BASE_DIR / "public"


def col(name, label, col_type="text", required=False, options=None, fk=None, auto_pk=False):
    """Build a uniform column definition for schema metadata and validation."""
    return {
        "name": name,
        "label": label,
        "type": col_type,
        "required": required,
        "options": options or [],
        "fk": fk,
        "auto_pk": auto_pk,
    }


TABLE_CONFIG = {
    "TEAMS": {
        "label": "Teams",
        "group": "core",
        "pk": ["Team_Id"],
        "columns": [
            col("Team_Id", "Team ID", "int", required=False, auto_pk=True),
            col("Team_Name", "Team Name", "text", required=True),
            col("Coach_Name", "Coach Name", "text"),
            col("Founded_Year", "Founded Year", "int"),
            col("Coach_Id", "Linked Coach", "int", fk={"table": "COACHES", "value": "Coach_Id", "display": "Coach_Name"}),
        ],
        "list_sql": """
            SELECT t.*, c.Coach_Name AS _Linked_Coach
            FROM TEAMS t
            LEFT JOIN COACHES c ON t.Coach_Id = c.Coach_Id
            ORDER BY t.Team_Id
        """,
    },
    "PLAYERS": {
        "label": "Players",
        "group": "core",
        "pk": ["Player_Id"],
        "columns": [
            col("Player_Id", "Player ID", "int", required=False, auto_pk=True),
            col("Player_Name", "Player Name", "text", required=True),
            col("Dob", "Date of Birth", "date"),
            col("Nationality", "Nationality", "text"),
            col("Role", "Role", "select", options=["Batsman", "Bowler", "All-Rounder", "Wicketkeeper"]),
            col("Batting_Style", "Batting Style", "select", options=["Right-hand bat", "Left-hand bat"]),
            col("Bowling_Style", "Bowling Style", "text"),
            col("Team_Id", "Team", "int", fk={"table": "TEAMS", "value": "Team_Id", "display": "Team_Name"}),
        ],
        "list_sql": """
            SELECT p.*, t.Team_Name AS _Team_Name
            FROM PLAYERS p
            LEFT JOIN TEAMS t ON p.Team_Id = t.Team_Id
            ORDER BY p.Player_Id
        """,
    },
    "COACHES": {
        "label": "Coaches",
        "group": "core",
        "pk": ["Coach_Id"],
        "columns": [
            col("Coach_Id", "Coach ID", "int", required=False, auto_pk=True),
            col("Coach_Name", "Coach Name", "text", required=True),
            col("Experience_Yrs", "Experience (Yrs)", "int"),
        ],
        "list_sql": "SELECT * FROM COACHES ORDER BY Coach_Id",
    },
    "VENUES": {
        "label": "Venues",
        "group": "core",
        "pk": ["Venue_Id"],
        "columns": [
            col("Venue_Id", "Venue ID", "int", required=False, auto_pk=True),
            col("Stadium_Name", "Stadium Name", "text", required=True),
            col("City", "City", "text"),
            col("Country", "Country", "text"),
        ],
        "list_sql": "SELECT * FROM VENUES ORDER BY Venue_Id",
    },
    "TOURNAMENT": {
        "label": "Tournaments",
        "group": "core",
        "pk": ["Tournament_Id"],
        "columns": [
            col("Tournament_Id", "Tournament ID", "int", required=False, auto_pk=True),
            col("Tournament_Name", "Tournament Name", "text", required=True),
            col("Year", "Year", "int"),
            col("Sponsor", "Sponsor", "text"),
        ],
        "list_sql": "SELECT * FROM TOURNAMENT ORDER BY Tournament_Id",
    },
    "SERIES": {
        "label": "Series",
        "group": "core",
        "pk": ["Series_Id"],
        "columns": [
            col("Series_Id", "Series ID", "int", required=False, auto_pk=True),
            col("Series_Name", "Series Name", "text", required=True),
            col("Series_Type", "Series Type", "select", options=["Test", "ODI", "T20I", "T20"]),
            col("Tournament_Id", "Tournament", "int", fk={"table": "TOURNAMENT", "value": "Tournament_Id", "display": "Tournament_Name"}),
        ],
        "list_sql": """
            SELECT s.*, tr.Tournament_Name AS _Tournament_Name
            FROM SERIES s
            LEFT JOIN TOURNAMENT tr ON s.Tournament_Id = tr.Tournament_Id
            ORDER BY s.Series_Id
        """,
    },
    "MATCHES": {
        "label": "Matches",
        "group": "stats",
        "pk": ["Match_Id"],
        "columns": [
            col("Match_Id", "Match ID", "int", required=False, auto_pk=True),
            col("Match_Date", "Match Date", "date"),
            col("Match_Type", "Match Type", "select", options=["Test", "ODI", "T20I", "T20"]),
            col("Result_Status", "Result Status", "text"),
            col("Venue_Id", "Venue", "int", fk={"table": "VENUES", "value": "Venue_Id", "display": "Stadium_Name"}),
        ],
        "list_sql": """
            SELECT m.*, v.Stadium_Name || COALESCE(' (' || v.City || ')', '') AS _Venue_Name
            FROM MATCHES m
            LEFT JOIN VENUES v ON m.Venue_Id = v.Venue_Id
            ORDER BY m.Match_Id
        """,
    },
    "INNINGS": {
        "label": "Innings",
        "group": "stats",
        "pk": ["Innings_Id"],
        "columns": [
            col("Innings_Id", "Innings ID", "int", required=False, auto_pk=True),
            col("Match_Id", "Match", "int", required=True, fk={"table": "MATCHES", "value": "Match_Id", "display": "Match_Label"}),
            col("Innings_No", "Innings No", "int", required=True),
            col("Total_Score", "Total Score", "int"),
        ],
        "list_sql": """
            SELECT i.*, m.Match_Type || ' (' || COALESCE(m.Match_Date, '') || ')' AS _Match_Info
            FROM INNINGS i
            LEFT JOIN MATCHES m ON i.Match_Id = m.Match_Id
            ORDER BY i.Innings_Id
        """,
    },
    "BATTING_STATS": {
        "label": "Batting Stats",
        "group": "stats",
        "pk": ["Batting_Stat_Id"],
        "columns": [
            col("Batting_Stat_Id", "Stat ID", "int", required=False, auto_pk=True),
            col("Player_Id", "Player", "int", required=True, fk={"table": "PLAYERS", "value": "Player_Id", "display": "Player_Name"}),
            col("Match_Id", "Match", "int", required=True, fk={"table": "MATCHES", "value": "Match_Id", "display": "Match_Label"}),
            col("Runs_Scored", "Runs", "int"),
            col("Balls_Faced", "Balls", "int"),
            col("Fours", "4s", "int"),
            col("Sixes", "6s", "int"),
            col("Strike_Rate", "Strike Rate", "float"),
            col("Dismissal_Type", "Dismissal", "select", options=["Not Out", "Caught", "Bowled", "LBW", "Run Out", "Stumped", "Hit Wicket"]),
        ],
        "list_sql": """
            SELECT b.*, p.Player_Name AS _Player_Name,
                   m.Match_Type || ' #' || m.Match_Id AS _Match_Label
            FROM BATTING_STATS b
            LEFT JOIN PLAYERS p ON b.Player_Id = p.Player_Id
            LEFT JOIN MATCHES m ON b.Match_Id = m.Match_Id
            ORDER BY b.Batting_Stat_Id
        """,
    },
    "BOWLING_STATS": {
        "label": "Bowling Stats",
        "group": "stats",
        "pk": ["Bowling_Stat_Id"],
        "columns": [
            col("Bowling_Stat_Id", "Stat ID", "int", required=False, auto_pk=True),
            col("Player_Id", "Player", "int", required=True, fk={"table": "PLAYERS", "value": "Player_Id", "display": "Player_Name"}),
            col("Match_Id", "Match", "int", required=True, fk={"table": "MATCHES", "value": "Match_Id", "display": "Match_Label"}),
            col("Innings_Id", "Innings", "int", fk={"table": "INNINGS", "value": "Innings_Id", "display": "Innings_Label"}),
            col("Overs_Bowled", "Overs", "float"),
            col("Maidens_Over", "Maidens", "int"),
            col("Runs_Conceded", "Runs Conceded", "int"),
            col("Wickets_Taken", "Wickets", "int"),
        ],
        "list_sql": """
            SELECT bw.*, p.Player_Name AS _Player_Name,
                   m.Match_Type || ' #' || m.Match_Id AS _Match_Label
            FROM BOWLING_STATS bw
            LEFT JOIN PLAYERS p ON bw.Player_Id = p.Player_Id
            LEFT JOIN MATCHES m ON bw.Match_Id = m.Match_Id
            ORDER BY bw.Bowling_Stat_Id
        """,
    },
    "FIELDING_STATS": {
        "label": "Fielding Stats",
        "group": "stats",
        "pk": ["Fielding_Stat_Id"],
        "columns": [
            col("Fielding_Stat_Id", "Stat ID", "int", required=False, auto_pk=True),
            col("Player_Id", "Player", "int", required=True, fk={"table": "PLAYERS", "value": "Player_Id", "display": "Player_Name"}),
            col("Match_Id", "Match", "int", required=True, fk={"table": "MATCHES", "value": "Match_Id", "display": "Match_Label"}),
            col("Innings_Id", "Innings", "int", fk={"table": "INNINGS", "value": "Innings_Id", "display": "Innings_Label"}),
            col("Catches", "Catches", "int"),
            col("Stumpings", "Stumpings", "int"),
            col("Run_Outs", "Run Outs", "int"),
        ],
        "list_sql": """
            SELECT f.*, p.Player_Name AS _Player_Name,
                   m.Match_Type || ' #' || m.Match_Id AS _Match_Label
            FROM FIELDING_STATS f
            LEFT JOIN PLAYERS p ON f.Player_Id = p.Player_Id
            LEFT JOIN MATCHES m ON f.Match_Id = m.Match_Id
            ORDER BY f.Fielding_Stat_Id
        """,
    },
    "TEAM_MATCHES": {
        "label": "Team Matches",
        "group": "relations",
        "pk": ["Team_Id", "Match_Id"],
        "columns": [
            col("Team_Id", "Team", "int", required=True, fk={"table": "TEAMS", "value": "Team_Id", "display": "Team_Name"}),
            col("Match_Id", "Match", "int", required=True, fk={"table": "MATCHES", "value": "Match_Id", "display": "Match_Label"}),
        ],
        "list_sql": """
            SELECT tm.*, t.Team_Name AS _Team_Name,
                   m.Match_Type || ' (' || COALESCE(m.Match_Date, '') || ') - ' || COALESCE(m.Result_Status, '') AS _Match_Info
            FROM TEAM_MATCHES tm
            LEFT JOIN TEAMS t ON tm.Team_Id = t.Team_Id
            LEFT JOIN MATCHES m ON tm.Match_Id = m.Match_Id
            ORDER BY tm.Match_Id, tm.Team_Id
        """,
    },
    "PLAYER_SERIES": {
        "label": "Player Series",
        "group": "relations",
        "pk": ["Player_Id", "Series_Id"],
        "columns": [
            col("Player_Id", "Player", "int", required=True, fk={"table": "PLAYERS", "value": "Player_Id", "display": "Player_Name"}),
            col("Series_Id", "Series", "int", required=True, fk={"table": "SERIES", "value": "Series_Id", "display": "Series_Name"}),
        ],
        "list_sql": """
            SELECT ps.*, p.Player_Name AS _Player_Name, s.Series_Name AS _Series_Name
            FROM PLAYER_SERIES ps
            LEFT JOIN PLAYERS p ON ps.Player_Id = p.Player_Id
            LEFT JOIN SERIES s ON ps.Series_Id = s.Series_Id
            ORDER BY ps.Series_Id, ps.Player_Id
        """,
    },
    "PLAYER_MATCHES": {
        "label": "Player Matches",
        "group": "relations",
        "pk": ["Player_Id", "Match_Id"],
        "columns": [
            col("Player_Id", "Player", "int", required=True, fk={"table": "PLAYERS", "value": "Player_Id", "display": "Player_Name"}),
            col("Match_Id", "Match", "int", required=True, fk={"table": "MATCHES", "value": "Match_Id", "display": "Match_Label"}),
        ],
        "list_sql": """
            SELECT pm.*, p.Player_Name AS _Player_Name,
                   m.Match_Type || ' (' || COALESCE(m.Match_Date, '') || ')' AS _Match_Info
            FROM PLAYER_MATCHES pm
            LEFT JOIN PLAYERS p ON pm.Player_Id = p.Player_Id
            LEFT JOIN MATCHES m ON pm.Match_Id = m.Match_Id
            ORDER BY pm.Match_Id, pm.Player_Id
        """,
    },
}


def get_conn():
    """Open a SQLite connection with foreign keys enabled and dict-like rows."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(force_reset=False):
    """Initialize SQLite schema and seed data if DB is missing or reset is requested."""
    if force_reset and DB_PATH.exists():
        DB_PATH.unlink()

    needs_seed = not DB_PATH.exists()
    with get_conn() as conn:
        if not needs_seed:
            row = conn.execute(
                "SELECT count(*) AS cnt FROM sqlite_master WHERE type='table' AND name='TEAMS'"
            ).fetchone()
            needs_seed = row["cnt"] == 0

        if needs_seed:
            conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
            conn.executescript(SEED_PATH.read_text(encoding="utf-8"))
            conn.commit()


def build_lookups(conn):
    """Fetch readable ID->label options for all foreign-key dropdowns."""
    return {
        "COACHES": [
            {"value": r["Coach_Id"], "label": f"#{r['Coach_Id']} - {r['Coach_Name']}"}
            for r in conn.execute("SELECT Coach_Id, Coach_Name FROM COACHES ORDER BY Coach_Id")
        ],
        "TEAMS": [
            {"value": r["Team_Id"], "label": f"#{r['Team_Id']} - {r['Team_Name']}"}
            for r in conn.execute("SELECT Team_Id, Team_Name FROM TEAMS ORDER BY Team_Id")
        ],
        "PLAYERS": [
            {"value": r["Player_Id"], "label": f"#{r['Player_Id']} - {r['Player_Name']}"}
            for r in conn.execute("SELECT Player_Id, Player_Name FROM PLAYERS ORDER BY Player_Id")
        ],
        "TOURNAMENT": [
            {"value": r["Tournament_Id"], "label": f"#{r['Tournament_Id']} - {r['Tournament_Name']} ({r['Year'] or ''})"}
            for r in conn.execute("SELECT Tournament_Id, Tournament_Name, Year FROM TOURNAMENT ORDER BY Tournament_Id")
        ],
        "SERIES": [
            {"value": r["Series_Id"], "label": f"#{r['Series_Id']} - {r['Series_Name']}"}
            for r in conn.execute("SELECT Series_Id, Series_Name FROM SERIES ORDER BY Series_Id")
        ],
        "VENUES": [
            {"value": r["Venue_Id"], "label": f"#{r['Venue_Id']} - {r['Stadium_Name']}, {r['City'] or ''}"}
            for r in conn.execute("SELECT Venue_Id, Stadium_Name, City FROM VENUES ORDER BY Venue_Id")
        ],
        "MATCHES": [
            {"value": r["Match_Id"], "label": f"#{r['Match_Id']} - {r['Match_Type'] or 'Match'} ({r['Match_Date'] or 'TBD'})"}
            for r in conn.execute("SELECT Match_Id, Match_Type, Match_Date FROM MATCHES ORDER BY Match_Id")
        ],
        "INNINGS": [
            {"value": r["Innings_Id"], "label": f"#{r['Innings_Id']} - Match #{r['Match_Id']} Inn {r['Innings_No']} ({r['Total_Score'] or 0})"}
            for r in conn.execute("SELECT Innings_Id, Match_Id, Innings_No, Total_Score FROM INNINGS ORDER BY Innings_Id")
        ],
    }


def coerce_value(val, col_type):
    """Convert incoming JSON payload value to the expected Python/SQLite type."""
    if val is None or val == "":
        return None
    if col_type == "int":
        return int(val)
    if col_type == "float":
        return float(val)
    return str(val).strip()


def prepare_row_payload(table_name, data, is_create, conn):
    """Validate and normalize request body values against the table definition."""
    cfg = TABLE_CONFIG[table_name]
    parsed = {}
    for c in cfg["columns"]:
        name = c["name"]
        if name not in data:
            if is_create and c["required"]:
                raise ValueError(f"Missing required field: {c['label']} ({name})")
            continue

        try:
            value = coerce_value(data[name], c["type"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid value for {c['label']}: {data[name]}") from exc

        if c["required"] and value is None:
            raise ValueError(f"{c['label']} is required.")
        parsed[name] = value

    # Auto-assign sequential ID for single-PK tables when omitted on create
    if is_create and len(cfg["pk"]) == 1:
        pk_col = cfg["pk"][0]
        if parsed.get(pk_col) is None:
            row = conn.execute(f"SELECT COALESCE(MAX({pk_col}), 0) + 1 AS next_id FROM {table_name}").fetchone()
            parsed[pk_col] = row["next_id"]

    # Default numeric stat counters to 0 on create when left blank
    stat_zero_defaults = {
        "BATTING_STATS": ["Runs_Scored", "Balls_Faced", "Fours", "Sixes"],
        "BOWLING_STATS": ["Overs_Bowled", "Maidens_Over", "Runs_Conceded", "Wickets_Taken"],
        "FIELDING_STATS": ["Catches", "Stumpings", "Run_Outs"],
    }
    if is_create and table_name in stat_zero_defaults:
        for field in stat_zero_defaults[table_name]:
            if parsed.get(field) is None:
                parsed[field] = 0.0 if field == "Overs_Bowled" else 0

    # Derive batting Strike Rate automatically if omitted
    if table_name == "BATTING_STATS" and parsed.get("Strike_Rate") is None:
        runs = parsed.get("Runs_Scored") or 0
        balls = parsed.get("Balls_Faced") or 0
        parsed["Strike_Rate"] = round((runs / balls) * 100, 2) if balls > 0 else 0.0

    # Keep TEAMS.Coach_Name synced if Coach_Id is provided and Coach_Name was left blank
    if table_name == "TEAMS" and parsed.get("Coach_Id") is not None and not parsed.get("Coach_Name"):
        coach = conn.execute("SELECT Coach_Name FROM COACHES WHERE Coach_Id = ?", (parsed["Coach_Id"],)).fetchone()
        if coach:
            parsed["Coach_Name"] = coach["Coach_Name"]

    return parsed


def parse_pk_values(table_name, raw_pk):
    """Parse single or comma-separated composite primary key from URL path."""
    pk_cols = TABLE_CONFIG[table_name]["pk"]
    parts = [unquote(p) for p in raw_pk.split(",")]
    if len(parts) != len(pk_cols):
        raise ValueError(f"Expected {len(pk_cols)} primary key value(s), got {len(parts)}.")
    col_map = {c["name"]: c for c in TABLE_CONFIG[table_name]["columns"]}
    return [coerce_value(val, col_map[col_name]["type"]) for col_name, val in zip(pk_cols, parts)]


def get_summary_data(conn):
    """Assemble overview dashboard metrics and leaderboards."""
    counts = {}
    for tbl in ["TEAMS", "PLAYERS", "MATCHES", "VENUES", "TOURNAMENT", "SERIES", "COACHES", "INNINGS"]:
        counts[tbl] = conn.execute(f"SELECT COUNT(*) AS cnt FROM {tbl}").fetchone()["cnt"]

    top_batters = [
        dict(r)
        for r in conn.execute(
            """
            SELECT p.Player_Id, p.Player_Name, t.Team_Name,
                   SUM(b.Runs_Scored) AS Total_Runs,
                   SUM(b.Sixes) AS Total_Sixes,
                   ROUND(AVG(b.Strike_Rate), 2) AS Avg_SR
            FROM BATTING_STATS b
            INNER JOIN PLAYERS p ON b.Player_Id = p.Player_Id
            LEFT JOIN TEAMS t ON p.Team_Id = t.Team_Id
            GROUP BY p.Player_Id, p.Player_Name, t.Team_Name
            ORDER BY Total_Runs DESC
            LIMIT 5
            """
        )
    ]

    top_bowlers = [
        dict(r)
        for r in conn.execute(
            """
            SELECT p.Player_Id, p.Player_Name, t.Team_Name,
                   SUM(bw.Wickets_Taken) AS Total_Wickets,
                   SUM(bw.Runs_Conceded) AS Runs_Conceded,
                   SUM(bw.Maidens_Over) AS Maidens
            FROM BOWLING_STATS bw
            INNER JOIN PLAYERS p ON bw.Player_Id = p.Player_Id
            LEFT JOIN TEAMS t ON p.Team_Id = t.Team_Id
            GROUP BY p.Player_Id, p.Player_Name, t.Team_Name
            ORDER BY Total_Wickets DESC
            LIMIT 5
            """
        )
    ]

    recent_matches = [
        dict(r)
        for r in conn.execute(
            """
            SELECT m.Match_Id, m.Match_Date, m.Match_Type, m.Result_Status,
                   v.Stadium_Name, v.City, v.Country,
                   GROUP_CONCAT(t.Team_Name, ' vs ') AS Teams_Playing
            FROM MATCHES m
            LEFT JOIN VENUES v ON m.Venue_Id = v.Venue_Id
            LEFT JOIN TEAM_MATCHES tm ON m.Match_Id = tm.Match_Id
            LEFT JOIN TEAMS t ON tm.Team_Id = t.Team_Id
            GROUP BY m.Match_Id
            ORDER BY m.Match_Date DESC, m.Match_Id DESC
            LIMIT 6
            """
        )
    ]

    # Internally run Python basics, iterators/generators, 2D NumPy CSV matrix analysis,
    # OOP polymorphic squad evaluation, threaded leaderboards, and concurrent match scoring
    # so all analytics & CSV artifacts stay updated alongside the SQLite summary.
    cricket_analytics.build_full_analytics_report(DB_PATH)

    return {
        "counts": counts,
        "top_batters": top_batters,
        "top_bowlers": top_bowlers,
        "recent_matches": recent_matches,
    }


class CricketRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Keep terminal output concise
        pass

    def send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_cors_headers()
        self.end_headers()

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def serve_static(self, rel_path):
        target = "index.html" if rel_path in ("", "/") else rel_path.lstrip("/")
        file_path = (PUBLIC_DIR / target).resolve()
        if PUBLIC_DIR not in file_path.parents or not file_path.is_file():
            self.send_json(404, {"error": "File not found"})
            return

        mime, _ = mimetypes.guess_type(str(file_path))
        content_type = mime or "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript", "application/json"):
            content_type = f"{content_type}; charset=utf-8"
        content = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if not path.startswith("/api/"):
            return self.serve_static(path)

        try:
            with get_conn() as conn:
                if path == "/api/health":
                    return self.send_json(200, {"status": "ok", "database": DB_PATH.name})

                if path == "/api/schema":
                    schema_meta = {
                        name: {"label": cfg["label"], "group": cfg["group"], "pk": cfg["pk"], "columns": cfg["columns"]}
                        for name, cfg in TABLE_CONFIG.items()
                    }
                    return self.send_json(200, {"tables": schema_meta, "lookups": build_lookups(conn)})

                if path == "/api/summary":
                    return self.send_json(200, get_summary_data(conn))

                if path.startswith("/api/tables/"):
                    table_name = path.split("/api/tables/", 1)[1].strip("/").upper()
                    if table_name not in TABLE_CONFIG:
                        return self.send_json(404, {"error": f"Unknown table: {table_name}"})

                    cfg = TABLE_CONFIG[table_name]
                    rows = [dict(r) for r in conn.execute(cfg["list_sql"]).fetchall()]
                    query = qs.get("q", [""])[0].strip().lower()
                    if query:
                        rows = [
                            row
                            for row in rows
                            if any(query in str(v).lower() for v in row.values() if v is not None)
                        ]
                    return self.send_json(
                        200,
                        {
                            "table": table_name,
                            "label": cfg["label"],
                            "pk": cfg["pk"],
                            "columns": cfg["columns"],
                            "rows": rows,
                            "lookups": build_lookups(conn),
                        },
                    )

                return self.send_json(404, {"error": "Endpoint not found"})
        except cricket_analytics.CricketDataError as exc:
            return self.send_json(400, {"error": str(exc)})
        except sqlite3.Error as exc:
            return self.send_json(500, {"error": f"Database error: {exc}"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self.read_json_body()
        except json.JSONDecodeError:
            return self.send_json(400, {"error": "Invalid JSON request body."})

        if path == "/api/reset":
            init_db(force_reset=True)
            nosql_store.reset_nosql()
            nosql_store.log_activity("RESET", "ALL", {"source": "api"})
            return self.send_json(200, {"message": "SQLite & TinyDB NoSQL databases reset to initial demo data."})

        if path.startswith("/api/tables/"):
            table_name = path.split("/api/tables/", 1)[1].strip("/").upper()
            if table_name not in TABLE_CONFIG:
                return self.send_json(404, {"error": f"Unknown table: {table_name}"})
            try:
                with get_conn() as conn:
                    payload = prepare_row_payload(table_name, body, is_create=True, conn=conn)
                    cols = list(payload.keys())
                    placeholders = ", ".join(["?"] * len(cols))
                    sql = f"INSERT INTO {table_name} ({', '.join(cols)}) VALUES ({placeholders})"
                    conn.execute(sql, [payload[c] for c in cols])
                    conn.commit()
                    nosql_store.log_activity("INSERT", table_name, payload)
                    if table_name == "BATTING_STATS":
                        cricket_analytics.export_batting_csv(DB_PATH)
                    return self.send_json(201, {"message": f"Added record to {TABLE_CONFIG[table_name]['label']}.", "row": payload})
            except ValueError as exc:
                return self.send_json(400, {"error": str(exc)})
            except sqlite3.IntegrityError as exc:
                return self.send_json(409, {"error": f"Constraint violation: {exc}"})
            except sqlite3.Error as exc:
                return self.send_json(500, {"error": f"Database error: {exc}"})

        return self.send_json(404, {"error": "Endpoint not found"})

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if not path.startswith("/api/tables/"):
            return self.send_json(404, {"error": "Endpoint not found"})

        remainder = path.split("/api/tables/", 1)[1].strip("/")
        if "/" not in remainder:
            return self.send_json(400, {"error": "Primary key required in URL path."})

        table_part, raw_pk = remainder.split("/", 1)
        table_name = table_part.upper()
        if table_name not in TABLE_CONFIG:
            return self.send_json(404, {"error": f"Unknown table: {table_name}"})

        try:
            body = self.read_json_body()
        except json.JSONDecodeError:
            return self.send_json(400, {"error": "Invalid JSON request body."})

        try:
            pk_cols = TABLE_CONFIG[table_name]["pk"]
            pk_vals = parse_pk_values(table_name, raw_pk)
            with get_conn() as conn:
                payload = prepare_row_payload(table_name, body, is_create=False, conn=conn)
                if not payload:
                    return self.send_json(400, {"error": "No fields supplied to update."})
                set_clause = ", ".join(f"{c} = ?" for c in payload.keys())
                where_clause = " AND ".join(f"{pk} = ?" for pk in pk_cols)
                sql = f"UPDATE {table_name} SET {set_clause} WHERE {where_clause}"
                cur = conn.execute(sql, list(payload.values()) + pk_vals)
                if cur.rowcount == 0:
                    return self.send_json(404, {"error": "Record not found."})
                conn.commit()
                nosql_store.log_activity("UPDATE", table_name, {"pk": pk_vals, "fields": payload})
                if table_name == "BATTING_STATS":
                    cricket_analytics.export_batting_csv(DB_PATH)
                return self.send_json(200, {"message": f"Updated record in {TABLE_CONFIG[table_name]['label']}."})
        except ValueError as exc:
            return self.send_json(400, {"error": str(exc)})
        except sqlite3.IntegrityError as exc:
            return self.send_json(409, {"error": f"Constraint violation: {exc}"})
        except cricket_analytics.CricketDataError as exc:
            return self.send_json(400, {"error": str(exc)})
        except sqlite3.Error as exc:
            return self.send_json(500, {"error": f"Database error: {exc}"})

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if not path.startswith("/api/tables/"):
            return self.send_json(404, {"error": "Endpoint not found"})

        remainder = path.split("/api/tables/", 1)[1].strip("/")
        if "/" not in remainder:
            return self.send_json(400, {"error": "Primary key required in URL path."})

        table_part, raw_pk = remainder.split("/", 1)
        table_name = table_part.upper()
        if table_name not in TABLE_CONFIG:
            return self.send_json(404, {"error": f"Unknown table: {table_name}"})

        try:
            pk_cols = TABLE_CONFIG[table_name]["pk"]
            pk_vals = parse_pk_values(table_name, raw_pk)
            where_clause = " AND ".join(f"{pk} = ?" for pk in pk_cols)
            with get_conn() as conn:
                cur = conn.execute(f"DELETE FROM {table_name} WHERE {where_clause}", pk_vals)
                if cur.rowcount == 0:
                    return self.send_json(404, {"error": "Record not found."})
                conn.commit()
                nosql_store.log_activity("DELETE", table_name, {"pk": pk_vals})
                if table_name == "BATTING_STATS":
                    cricket_analytics.export_batting_csv(DB_PATH)
                return self.send_json(200, {"message": f"Deleted record from {TABLE_CONFIG[table_name]['label']}."})
        except ValueError as exc:
            return self.send_json(400, {"error": str(exc)})
        except sqlite3.IntegrityError as exc:
            return self.send_json(409, {"error": f"Cannot delete record referenced by other data: {exc}"})
        except cricket_analytics.CricketDataError as exc:
            return self.send_json(400, {"error": str(exc)})
        except sqlite3.Error as exc:
            return self.send_json(500, {"error": f"Database error: {exc}"})


def main():
    parser = argparse.ArgumentParser(description="Cricket Management SQLite + TinyDB Server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host address")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")), help="HTTP port")
    parser.add_argument("--reset-db", action="store_true", help="Reset SQLite and NoSQL seed data on startup")
    parser.add_argument("--export-csv", action="store_true", help="Export batting_stats.csv and exit")
    args = parser.parse_args()

    init_db(force_reset=args.reset_db)
    if args.reset_db:
        nosql_store.reset_nosql()
    else:
        nosql_store._get_db()
    cricket_analytics.export_batting_csv(DB_PATH)
    if args.export_csv:
        print(f"Exported batting stats CSV to {cricket_analytics.BATTING_CSV_PATH}")
        return

    server = ThreadingHTTPServer((args.host, args.port), CricketRequestHandler)
    print(f"Cricket DBMS server running at http://{args.host}:{args.port} (SQLite: {DB_PATH.name}, NoSQL: {nosql_store.NOSQL_PATH.name})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

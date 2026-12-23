"""Cricket Analytics & OOP Lab Engine covering Python basics, CLI/exceptions,
iterators/generators, 2D NumPy CSV matrix analysis, OOP (class, inheritance,
polymorphism, abstraction), threading, ThreadPoolExecutor concurrency, and SQLite.
"""

import argparse
import concurrent.futures
import csv
import sqlite3
import threading
import time
from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "cricket_management.db"
DATA_DIR = BASE_DIR / "data"
BATTING_CSV_PATH = DATA_DIR / "batting_stats.csv"

# Topic 1: Tuple (immutable supported cricket formats)
MATCH_FORMATS = ("Test", "ODI", "T20I", "T20")


# Topic 2: Custom Exception for structured error handling
class CricketDataError(Exception):
    """Raised when cricket analytics data or CSV input is invalid or missing."""


# Topic 1: Pure helper functions
def safe_strike_rate(runs, balls):
    """Compute batting strike rate with safe zero-division handling."""
    if balls <= 0:
        return 0.0
    return round((runs / balls) * 100.0, 2)


def safe_economy(runs_conceded, overs):
    """Compute bowling economy rate safely."""
    if overs <= 0:
        return 0.0
    return round(runs_conceded / overs, 2)


def _get_sql_conn(db_path=DB_PATH):
    """Topic 11: SQLite database connectivity helper."""
    if not Path(db_path).exists():
        raise CricketDataError(f"SQLite database not found at {db_path}")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# Topic 1: Tuple, Dictionary, Set, and Function showcase
def compute_python_basics_summary(db_path=DB_PATH):
    """Demonstrate Tuples, Dictionaries, Sets, and Functions on live cricket data."""
    with _get_sql_conn(db_path) as conn:
        players = conn.execute(
            """
            SELECT p.Player_Id, p.Player_Name, p.Nationality, p.Role, t.Team_Name
            FROM PLAYERS p
            LEFT JOIN TEAMS t ON p.Team_Id = t.Team_Id
            ORDER BY p.Player_Id
            """
        ).fetchall()
        batters = {r["Player_Name"] for r in conn.execute(
            "SELECT DISTINCT p.Player_Name FROM BATTING_STATS b JOIN PLAYERS p ON b.Player_Id = p.Player_Id"
        )}
        bowlers = {r["Player_Name"] for r in conn.execute(
            "SELECT DISTINCT p.Player_Name FROM BOWLING_STATS bw JOIN PLAYERS p ON bw.Player_Id = p.Player_Id"
        )}

    # Tuple list of (Player_Id, Player_Name, Team_Name)
    player_tuples = [
        (r["Player_Id"], r["Player_Name"], r["Team_Name"] or "Unassigned")
        for r in players
    ]

    # Dictionary counting players per Role
    role_counts = {}
    for r in players:
        role = r["Role"] or "Unspecified"
        role_counts[role] = role_counts.get(role, 0) + 1

    # Sets and set operations
    nationalities = sorted({r["Nationality"] for r in players if r["Nationality"]})
    all_round_contributors = sorted(batters & bowlers)
    pure_batters = sorted(batters - bowlers)
    pure_bowlers = sorted(bowlers - batters)

    return {
        "match_formats_tuple": list(MATCH_FORMATS),
        "sample_player_tuples": player_tuples[:5],
        "role_counts_dict": role_counts,
        "unique_nationalities_set": nationalities,
        "batters_and_bowlers_intersection": all_round_contributors,
        "batting_only_difference": pure_batters,
        "bowling_only_difference": pure_bowlers,
    }


# Topic 3: Custom Iterator and Generators
class MatchScheduleIterator:
    """Custom iterator yielding match fixtures one record at a time."""

    def __init__(self, match_rows):
        self._rows = list(match_rows)
        self._index = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._index >= len(self._rows):
            raise StopIteration
        row = self._rows[self._index]
        self._index += 1
        return (
            f"Match #{row['Match_Id']} ({row['Match_Type'] or 'Match'}) "
            f"on {row['Match_Date'] or 'TBD'} - {row['Result_Status'] or 'Scheduled'}"
        )


def batting_milestone_generator(batting_rows, min_runs=50):
    """Generator yielding 50+ / 100+ batting milestones lazily."""
    for row in batting_rows:
        runs = row["Runs_Scored"] or 0
        if runs >= min_runs:
            tier = "Century" if runs >= 100 else "Half-Century"
            yield {
                "player": row["Player_Name"],
                "match_id": row["Match_Id"],
                "runs": runs,
                "balls": row["Balls_Faced"] or 0,
                "milestone": tier,
            }


def compute_iterators_and_generators(db_path=DB_PATH):
    """Collect iterator and generator outputs for display."""
    with _get_sql_conn(db_path) as conn:
        matches = conn.execute(
            "SELECT Match_Id, Match_Date, Match_Type, Result_Status FROM MATCHES ORDER BY Match_Id"
        ).fetchall()
        batting = conn.execute(
            """
            SELECT p.Player_Name, b.Match_Id, b.Runs_Scored, b.Balls_Faced
            FROM BATTING_STATS b
            JOIN PLAYERS p ON b.Player_Id = p.Player_Id
            ORDER BY b.Runs_Scored DESC
            """
        ).fetchall()

    schedule_stream = list(MatchScheduleIterator(matches))
    milestones = list(batting_milestone_generator(batting, min_runs=50))
    return {
        "iterator_match_stream": schedule_stream,
        "generator_milestones": milestones,
    }


# Topic 4 & 5: Export CSV + 2D NumPy Array Operations & Vectorized Matrix Analysis
def export_batting_csv(db_path=DB_PATH, csv_path=BATTING_CSV_PATH):
    """Sync BATTING_STATS from SQLite into a CSV file for 2D NumPy processing."""
    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with _get_sql_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT b.Player_Id, b.Match_Id,
                   COALESCE(b.Runs_Scored, 0) AS Runs_Scored,
                   COALESCE(b.Balls_Faced, 0) AS Balls_Faced,
                   COALESCE(b.Fours, 0) AS Fours,
                   COALESCE(b.Sixes, 0) AS Sixes,
                   p.Player_Name
            FROM BATTING_STATS b
            JOIN PLAYERS p ON b.Player_Id = p.Player_Id
            ORDER BY b.Batting_Stat_Id
            """
        ).fetchall()

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Player_Id", "Match_Id", "Runs_Scored", "Balls_Faced", "Fours", "Sixes"])
        for r in rows:
            writer.writerow([r["Player_Id"], r["Match_Id"], r["Runs_Scored"], r["Balls_Faced"], r["Fours"], r["Sixes"]])

    return csv_path, [r["Player_Name"] for r in rows]


def analyze_batting_with_numpy(db_path=DB_PATH, csv_path=BATTING_CSV_PATH):
    """Load 2D NumPy array from CSV and run vectorized matrix operations."""
    csv_file, player_names = export_batting_csv(db_path=db_path, csv_path=csv_path)
    try:
        data_2d = np.genfromtxt(csv_file, delimiter=",", skip_header=1, dtype=float)
    except OSError as exc:
        raise CricketDataError(f"Unable to read CSV file {csv_file}: {exc}") from exc

    if data_2d.size == 0:
        raise CricketDataError("No batting rows available for NumPy analysis.")
    if data_2d.ndim == 1:
        data_2d = data_2d.reshape(1, -1)

    # 2D matrix slicing: columns [Runs, Balls, Fours, Sixes]
    stats_matrix = data_2d[:, 2:6]
    runs = stats_matrix[:, 0]
    balls = stats_matrix[:, 1]
    fours = stats_matrix[:, 2]
    sixes = stats_matrix[:, 3]

    # Vectorized arithmetic (no Python loops)
    boundary_runs = fours * 4.0 + sixes * 6.0
    boundary_pct = np.where(runs > 0, (boundary_runs / np.maximum(runs, 1.0)) * 100.0, 0.0)
    strike_rates = np.where(balls > 0, (runs / np.maximum(balls, 1.0)) * 100.0, 0.0)

    # Matrix multiplication (dot product) for weighted Batting Impact Score
    weights = np.array([1.0, -0.15, 0.5, 1.5])
    impact_scores = stats_matrix @ weights

    # Boolean masking: 50+ run innings
    fifty_plus_mask = runs >= 50
    top_indices = np.argsort(impact_scores)[::-1][:5]

    corr_matrix = (
        np.corrcoef(stats_matrix, rowvar=False)
        if stats_matrix.shape[0] > 1
        else np.eye(4)
    )
    corr_matrix = np.nan_to_num(corr_matrix, nan=0.0)

    top_performances = [
        {
            "player": player_names[idx] if idx < len(player_names) else f"Player #{int(data_2d[idx, 0])}",
            "match_id": int(data_2d[idx, 1]),
            "runs": int(runs[idx]),
            "strike_rate": round(float(strike_rates[idx]), 2),
            "boundary_pct": round(float(boundary_pct[idx]), 1),
            "impact_score": round(float(impact_scores[idx]), 2),
        }
        for idx in top_indices
    ]

    return {
        "csv_file": str(csv_file.name),
        "matrix_shape": list(data_2d.shape),
        "total_runs": int(np.sum(runs)),
        "mean_runs": round(float(np.mean(runs)), 2),
        "std_runs": round(float(np.std(runs)), 2),
        "max_runs": int(np.max(runs)),
        "mean_strike_rate": round(float(np.mean(strike_rates)), 2),
        "mean_boundary_pct": round(float(np.mean(boundary_pct)), 2),
        "fifty_plus_innings_count": int(np.sum(fifty_plus_mask)),
        "impact_weights": weights.tolist(),
        "correlation_runs_vs_sixes": round(float(corr_matrix[0, 3]), 3),
        "top_impact_innings": top_performances,
    }


# Topic 6, 7, 8: Class & Constructor, Inheritance, Polymorphism & Data Abstraction
class AbstractMatchEntity(ABC):
    """Topic 8 (Data Abstraction): Abstract base class defining player evaluation contract."""

    @abstractmethod
    def performance_index(self):
        """Return a numeric performance rating for the player."""

    @abstractmethod
    def role_summary(self):
        """Return a concise role-specific performance summary."""


class CricketPerson(AbstractMatchEntity):
    """Topic 6 (Class & Constructor): Base participant with shared attributes."""

    def __init__(self, player_id, name, team_name, runs=0, wickets=0, catches=0):
        self.player_id = player_id
        self.name = name
        self.team_name = team_name or "Unassigned"
        self.runs = runs
        self.wickets = wickets
        self.catches = catches

    def performance_index(self):
        return round(self.runs * 0.5 + self.wickets * 15.0 + self.catches * 5.0, 2)

    def role_summary(self):
        return f"{self.runs} runs, {self.wickets} wkts, {self.catches} catches"


class BatsmanProfile(CricketPerson):
    """Topic 7 & 8 (Inheritance & Polymorphism): Batsman specialization."""

    def __init__(self, player_id, name, team_name, runs=0, wickets=0, catches=0, sixes=0):
        super().__init__(player_id, name, team_name, runs, wickets, catches)
        self.sixes = sixes

    def performance_index(self):
        return round(self.runs * 1.0 + self.sixes * 3.0 + self.catches * 4.0, 2)

    def role_summary(self):
        return f"Specialist Batsman: {self.runs} runs ({self.sixes} sixes)"


class BowlerProfile(CricketPerson):
    """Topic 7 & 8 (Inheritance & Polymorphism): Bowler specialization."""

    def __init__(self, player_id, name, team_name, runs=0, wickets=0, catches=0, maidens=0):
        super().__init__(player_id, name, team_name, runs, wickets, catches)
        self.maidens = maidens

    def performance_index(self):
        return round(self.wickets * 25.0 + self.maidens * 5.0 + self.runs * 0.25, 2)

    def role_summary(self):
        return f"Strike Bowler: {self.wickets} wickets ({self.maidens} maidens)"


class AllRounderProfile(CricketPerson):
    """Topic 7 & 8 (Inheritance & Polymorphism): All-Rounder specialization."""

    def __init__(self, player_id, name, team_name, runs=0, wickets=0, catches=0):
        super().__init__(player_id, name, team_name, runs, wickets, catches)

    def performance_index(self):
        return round(self.runs * 0.8 + self.wickets * 20.0 + self.catches * 5.0, 2)

    def role_summary(self):
        return f"All-Rounder: {self.runs} runs & {self.wickets} wickets"


def evaluate_squad_oop(db_path=DB_PATH):
    """Instantiate subclasses polymorphically and compute squad ratings."""
    with _get_sql_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT p.Player_Id, p.Player_Name, p.Role, t.Team_Name,
                   COALESCE((SELECT SUM(Runs_Scored) FROM BATTING_STATS b WHERE b.Player_Id = p.Player_Id), 0) AS Runs,
                   COALESCE((SELECT SUM(Sixes) FROM BATTING_STATS b WHERE b.Player_Id = p.Player_Id), 0) AS Sixes,
                   COALESCE((SELECT SUM(Wickets_Taken) FROM BOWLING_STATS bw WHERE bw.Player_Id = p.Player_Id), 0) AS Wickets,
                   COALESCE((SELECT SUM(Maidens_Over) FROM BOWLING_STATS bw WHERE bw.Player_Id = p.Player_Id), 0) AS Maidens,
                   COALESCE((SELECT SUM(Catches) FROM FIELDING_STATS f WHERE f.Player_Id = p.Player_Id), 0) AS Catches
            FROM PLAYERS p
            LEFT JOIN TEAMS t ON p.Team_Id = t.Team_Id
            ORDER BY p.Player_Id
            """
        ).fetchall()

    profiles = []
    for r in rows:
        role = (r["Role"] or "").lower()
        if "bowler" in role:
            obj = BowlerProfile(r["Player_Id"], r["Player_Name"], r["Team_Name"], r["Runs"], r["Wickets"], r["Catches"], r["Maidens"])
        elif "all" in role:
            obj = AllRounderProfile(r["Player_Id"], r["Player_Name"], r["Team_Name"], r["Runs"], r["Wickets"], r["Catches"])
        else:
            obj = BatsmanProfile(r["Player_Id"], r["Player_Name"], r["Team_Name"], r["Runs"], r["Wickets"], r["Catches"], r["Sixes"])
        profiles.append(obj)

    # Polymorphic evaluation via AbstractMatchEntity contract
    evaluated = [
        {
            "player_id": p.player_id,
            "name": p.name,
            "team": p.team_name,
            "class_name": p.__class__.__name__,
            "performance_index": p.performance_index(),
            "summary": p.role_summary(),
        }
        for p in profiles
    ]
    evaluated.sort(key=lambda item: item["performance_index"], reverse=True)
    return evaluated


# Topic 9: Threads (threading.Thread + threading.Lock)
def run_threaded_leaderboards(db_path=DB_PATH):
    """Run Batting, Bowling, and Fielding leaderboard queries on 3 separate threads with a Lock."""
    results = {}
    lock = threading.Lock()
    start = time.perf_counter()

    def worker(key, sql):
        t_name = threading.current_thread().name
        with _get_sql_conn(db_path) as conn:
            row = conn.execute(sql).fetchone()
            payload = dict(row) if row else {}
        with lock:
            results[key] = {"thread": t_name, "leader": payload}

    tasks = [
        (
            "top_batting",
            """
            SELECT p.Player_Name, SUM(b.Runs_Scored) AS Total_Runs
            FROM BATTING_STATS b JOIN PLAYERS p ON b.Player_Id = p.Player_Id
            GROUP BY p.Player_Id ORDER BY Total_Runs DESC LIMIT 1
            """,
        ),
        (
            "top_bowling",
            """
            SELECT p.Player_Name, SUM(bw.Wickets_Taken) AS Total_Wickets
            FROM BOWLING_STATS bw JOIN PLAYERS p ON bw.Player_Id = p.Player_Id
            GROUP BY p.Player_Id ORDER BY Total_Wickets DESC LIMIT 1
            """,
        ),
        (
            "top_fielding",
            """
            SELECT p.Player_Name, SUM(f.Catches + f.Stumpings + f.Run_Outs) AS Total_Dismissals
            FROM FIELDING_STATS f JOIN PLAYERS p ON f.Player_Id = p.Player_Id
            GROUP BY p.Player_Id ORDER BY Total_Dismissals DESC LIMIT 1
            """,
        ),
    ]

    threads = [
        threading.Thread(target=worker, args=(k, sql), name=f"CricketWorker-{k}")
        for k, sql in tasks
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
    return {"elapsed_ms": elapsed_ms, "thread_results": results}


# Topic 10: Concurrency (concurrent.futures.ThreadPoolExecutor)
def run_concurrent_match_scoring(db_path=DB_PATH):
    """Analyze every match's aggregate runs and wickets concurrently using ThreadPoolExecutor."""
    start = time.perf_counter()
    with _get_sql_conn(db_path) as conn:
        match_ids = [r["Match_Id"] for r in conn.execute("SELECT Match_Id FROM MATCHES ORDER BY Match_Id")]

    def score_match(match_id):
        with _get_sql_conn(db_path) as conn:
            m = conn.execute(
                "SELECT Match_Id, Match_Type, Result_Status FROM MATCHES WHERE Match_Id = ?",
                (match_id,),
            ).fetchone()
            bat_runs = conn.execute(
                "SELECT COALESCE(SUM(Runs_Scored), 0) FROM BATTING_STATS WHERE Match_Id = ?",
                (match_id,),
            ).fetchone()[0]
            wkts = conn.execute(
                "SELECT COALESCE(SUM(Wickets_Taken), 0) FROM BOWLING_STATS WHERE Match_Id = ?",
                (match_id,),
            ).fetchone()[0]
        return {
            "match_id": m["Match_Id"],
            "format": m["Match_Type"] or "-",
            "result": m["Result_Status"] or "-",
            "total_batting_runs": bat_runs,
            "total_wickets": wkts,
            "worker_thread": threading.current_thread().name,
        }

    scored = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix="MatchPool") as pool:
        futures = [pool.submit(score_match, mid) for mid in match_ids]
        for fut in concurrent.futures.as_completed(futures):
            scored.append(fut.result())

    scored.sort(key=lambda x: x["match_id"])
    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
    return {"elapsed_ms": elapsed_ms, "matches": scored}


def build_full_analytics_report(db_path=DB_PATH):
    """Aggregate all Python/NumPy/OOP/Threading/Concurrency outputs into one payload."""
    return {
        "python_basics": compute_python_basics_summary(db_path),
        "iterators_generators": compute_iterators_and_generators(db_path),
        "numpy_analysis": analyze_batting_with_numpy(db_path),
        "oop_squad": evaluate_squad_oop(db_path),
        "threading": run_threaded_leaderboards(db_path),
        "concurrency": run_concurrent_match_scoring(db_path),
    }


def main():
    parser = argparse.ArgumentParser(description="Cricket Analytics & Python Lab Runner")
    parser.add_argument(
        "--action",
        choices=["all", "basics", "iterators", "numpy", "oop", "threads", "concurrency"],
        default="all",
        help="Select which analytics section to run",
    )
    parser.add_argument("--db", default=str(DB_PATH), help="Path to SQLite database")
    args = parser.parse_args()

    try:
        db = Path(args.db)
        dispatch = {
            "basics": compute_python_basics_summary,
            "iterators": compute_iterators_and_generators,
            "numpy": analyze_batting_with_numpy,
            "oop": evaluate_squad_oop,
            "threads": run_threaded_leaderboards,
            "concurrency": run_concurrent_match_scoring,
            "all": build_full_analytics_report,
        }
        output = dispatch[args.action](db)
    except CricketDataError as exc:
        print(f"Cricket Data Error: {exc}")
        raise SystemExit(1) from exc
    except Exception as exc:
        print(f"Unexpected Error: {exc}")
        raise SystemExit(1) from exc
    else:
        import json
        print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()

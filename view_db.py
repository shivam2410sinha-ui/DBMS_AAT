import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "cricket_management.db"


def print_table(conn, table_name):
    cur = conn.execute(f"SELECT * FROM {table_name}")
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    print(f"\n=== {table_name} ({len(rows)} rows) ===")
    if not rows:
        print("(empty)")
        return
    print(" | ".join(cols))
    print("-" * 60)
    for r in rows:
        print(" | ".join(str(v) if v is not None else "-" for v in r))


def main():
    if not DB_PATH.exists():
        print(f"Database not found at {DB_PATH}. Run `python server.py` first.")
        sys.exit(1)

    with sqlite3.connect(DB_PATH) as conn:
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
        ]
        target = sys.argv[1].upper() if len(sys.argv) > 1 else None
        if target:
            if target not in tables:
                print(f"Unknown table '{target}'. Available: {', '.join(tables)}")
                sys.exit(1)
            print_table(conn, target)
        else:
            for tbl in tables:
                print_table(conn, tbl)


if __name__ == "__main__":
    main()

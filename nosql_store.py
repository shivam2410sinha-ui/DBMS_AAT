"""TinyDB NoSQL Document Store for Cricket Scouting Notes, Pitch Reports,
and Match Commentary (Topic 12: NoSQL Connectivity using Python).
"""

from datetime import datetime
from pathlib import Path
from tinydb import Query, TinyDB

BASE_DIR = Path(__file__).resolve().parent
NOSQL_PATH = BASE_DIR / "pavilion_log.json"

DEFAULT_NOSQL_DOCS = [
    {
        "title": "Wankhede Evening Pitch Report",
        "category": "Pitch Report",
        "match_id": 501,
        "player_name": "",
        "notes": "True bounce early on with seam movement under lights; chasing favored due to dew.",
        "tags": ["mumbai", "pace", "dew", "odi"],
        "metrics": {"expected_par_score": 295, "spin_rating": "6/10"},
        "created_at": "2025-01-15",
    },
    {
        "title": "Jasprit Bumrah Death-Overs Scouting",
        "category": "Scouting Note",
        "match_id": 501,
        "player_name": "Jasprit Bumrah",
        "notes": "Consistent yorker execution in overs 41-50; slower bouncer effective into the pitch.",
        "tags": ["india", "yorker", "death-overs"],
        "metrics": {"dot_ball_pct": 48.5, "avg_speed_kph": 141.2},
        "created_at": "2025-01-16",
    },
    {
        "title": "Ahmedabad Test Turning Point",
        "category": "Match Highlight",
        "match_id": 502,
        "player_name": "Ravindra Jadeja",
        "notes": "6-wicket fourth-innings spell exploiting rough outside off stump sealed a 112-run win.",
        "tags": ["test", "spin", "match-winner"],
        "metrics": {"wickets": 6, "maidens": 6},
        "created_at": "2025-01-22",
    },
]


def _get_db(db_path=NOSQL_PATH):
    first_init = not Path(db_path).exists()
    db = TinyDB(db_path, indent=2)
    if first_init and len(db) == 0:
        for doc in DEFAULT_NOSQL_DOCS:
            db.insert(doc)
    return db


def list_notes(search="", category="", db_path=NOSQL_PATH):
    """Return all NoSQL documents (with doc_id) optionally filtered by text or category."""
    db = _get_db(db_path)
    try:
        if category:
            Note = Query()
            docs = db.search(Note.category == category)
        else:
            docs = db.all()

        items = []
        q = search.strip().lower()
        for doc in docs:
            entry = dict(doc)
            entry["doc_id"] = doc.doc_id
            if q:
                haystack = " ".join(
                    [
                        str(entry.get("title", "")),
                        str(entry.get("category", "")),
                        str(entry.get("player_name", "")),
                        str(entry.get("notes", "")),
                        " ".join(entry.get("tags", [])),
                    ]
                ).lower()
                if q not in haystack:
                    continue
            items.append(entry)
        items.sort(key=lambda d: d["doc_id"], reverse=True)
        return items
    finally:
        db.close()


def create_note(payload, db_path=NOSQL_PATH):
    """Insert a flexible JSON document into TinyDB."""
    title = str(payload.get("title", "")).strip()
    notes = str(payload.get("notes", "")).strip()
    if not title or not notes:
        raise ValueError("Title and Notes are required.")

    raw_tags = payload.get("tags", [])
    if isinstance(raw_tags, str):
        tags = [t.strip().lower() for t in raw_tags.split(",") if t.strip()]
    else:
        tags = [str(t).strip().lower() for t in raw_tags if str(t).strip()]

    match_val = payload.get("match_id")
    match_id = int(match_val) if str(match_val).strip().isdigit() else None

    doc = {
        "title": title,
        "category": str(payload.get("category") or "Scouting Note").strip(),
        "match_id": match_id,
        "player_name": str(payload.get("player_name") or "").strip(),
        "notes": notes,
        "tags": tags,
        "metrics": payload.get("metrics") if isinstance(payload.get("metrics"), dict) else {},
        "created_at": str(payload.get("created_at") or datetime.now().strftime("%Y-%m-%d")),
    }

    db = _get_db(db_path)
    try:
        doc_id = db.insert(doc)
        return {**doc, "doc_id": doc_id}
    finally:
        db.close()


def delete_note(doc_id, db_path=NOSQL_PATH):
    """Delete a NoSQL document by TinyDB doc_id."""
    db = _get_db(db_path)
    try:
        removed = db.remove(doc_ids=[int(doc_id)])
        return len(removed) > 0
    finally:
        db.close()


def log_activity(action, table_name, details=None, db_path=NOSQL_PATH):
    """Record a CRUD or system activity document in TinyDB (NoSQL audit log)."""
    db = _get_db(db_path)
    try:
        doc_id = db.insert(
            {
                "category": "Activity Log",
                "action": action,
                "table": table_name,
                "details": details or {},
                "timestamp": datetime.now().isoformat(timespec="seconds"),
            }
        )
        return doc_id
    finally:
        db.close()


def reset_nosql(db_path=NOSQL_PATH):
    """Reset TinyDB store to default cricket scouting documents."""
    db = TinyDB(db_path, indent=2)
    try:
        db.truncate()
        for doc in DEFAULT_NOSQL_DOCS:
            db.insert(doc)
    finally:
        db.close()

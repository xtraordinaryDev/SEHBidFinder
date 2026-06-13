"""SQLite storage for bid listings with content-hash deduplication."""

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "bids.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    site         TEXT NOT NULL,
    title        TEXT NOT NULL,
    agency       TEXT,
    due_date     TEXT,
    url          TEXT,
    description  TEXT,
    content_hash TEXT NOT NULL UNIQUE,
    first_seen   TEXT NOT NULL
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(SCHEMA)
    return conn


def content_hash(site: str, title: str) -> str:
    return hashlib.sha256(f"{site}|{title}".encode("utf-8")).hexdigest()


def insert_if_new(site: str, listings: list) -> list:
    """Insert listings not already in the DB; return only the newly added ones."""
    new_listings = []
    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        for listing in listings:
            h = content_hash(site, listing["title"])
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO listings
                    (site, title, agency, due_date, url, description,
                     content_hash, first_seen)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    site,
                    listing["title"],
                    listing.get("agency"),
                    listing.get("due_date"),
                    listing.get("url"),
                    listing.get("description"),
                    h,
                    now,
                ),
            )
            if cur.rowcount:
                new_listings.append({**listing, "site": site, "first_seen": now})

    return new_listings


def fetch_listings(since_iso: str | None = None, sites: list | None = None) -> list:
    """Return listings (newest first), optionally filtered by first_seen and site."""
    query = "SELECT * FROM listings"
    clauses, params = [], []

    if since_iso:
        clauses.append("first_seen >= ?")
        params.append(since_iso)
    if sites:
        placeholders = ",".join("?" * len(sites))
        clauses.append(f"site IN ({placeholders})")
        params.extend(sites)

    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY first_seen DESC"

    with get_connection() as conn:
        return [dict(row) for row in conn.execute(query, params).fetchall()]


def all_sites_in_db() -> list:
    with get_connection() as conn:
        rows = conn.execute("SELECT DISTINCT site FROM listings ORDER BY site")
        return [row["site"] for row in rows.fetchall()]

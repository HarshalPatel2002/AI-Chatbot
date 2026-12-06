"""One-off migration: convert old pickled conversations (thread_blobs) to the JSON format (thread_data).

SECURITY: unpickling executes code embedded in the data. Only run this on a database you created yourself.

    python scripts/migrate_pickle_history.py --i-trust-this-database [path/to/chatbot.db]
"""
import argparse
import pickle
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chat_storage import storage_service as ss  # noqa: E402


def migrate(conn: sqlite3.Connection) -> tuple[int, int]:
    """Return (migrated, failed)."""
    ss._ensure_schema(conn)
    has_old = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='thread_blobs'").fetchone()
    if not has_old:
        return 0, 0
    migrated = failed = 0
    for thread_id, blob in conn.execute("SELECT thread_id, messages_blob FROM thread_blobs").fetchall():
        try:
            messages = pickle.loads(blob) if blob else []
            conn.execute(
                "INSERT OR REPLACE INTO thread_data (thread_id, messages_json) VALUES (?, ?)",
                (thread_id, ss.dumps_messages(messages)),
            )
            migrated += 1
        except Exception as exc:
            failed += 1
            print(f"  ! thread {thread_id}: {type(exc).__name__}", file=sys.stderr)
    conn.commit()
    return migrated, failed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("db", nargs="?", default=str(ss.DB_FILE))
    parser.add_argument("--i-trust-this-database", action="store_true", required=True)
    args = parser.parse_args()
    conn = sqlite3.connect(args.db)
    migrated, failed = migrate(conn)
    conn.close()
    print(f"Migrated {migrated} thread(s); {failed} failed. The old thread_blobs table was left untouched.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

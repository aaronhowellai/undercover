"""Rebuild the SQLite database from data/ with every claim back in the queue."""

from backend.db import reset_db


def main() -> int:
    """Rebuild the database from data/ and report how many claims are queued."""
    count = reset_db()
    print(f"Rebuilt database with {count} waiting claims.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Rebuild the sandbox database from schema.sql and seed.sql.

    uv run data/reset_db.py

The agent's write tools change data/sandbox.db. This puts it back. The scenario
runner calls reset() before every scenario, so that one run can't affect the next.
"""

import sqlite3
from pathlib import Path

DATA = Path(__file__).parent
DB_PATH = DATA / "sandbox.db"


def reset(path: Path = DB_PATH) -> Path:
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    conn.executescript((DATA / "schema.sql").read_text(encoding="utf-8"))
    conn.executescript((DATA / "seed.sql").read_text(encoding="utf-8"))
    extra = DATA / "seed_extra.sql"  # your team's own rows, if you add any
    if extra.exists():
        conn.executescript(extra.read_text(encoding="utf-8"))
    conn.commit()
    conn.close()
    return path


if __name__ == "__main__":
    path = reset()
    conn = sqlite3.connect(path)
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid")]
    for table in tables:
        print(f"{table:16} {conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]:4} rows")
    import sys

    sys.path.insert(0, str(Path(__file__).parent.parent))
    from agent import process

    inbox = conn.execute(f"SELECT COUNT(*) FROM {process.CASE_TABLE} WHERE status = ?", (process.NEW_STATUS,)).fetchone()[0]
    print(f"\n{inbox} {process.CASES} are waiting in the inbox (status = {process.NEW_STATUS!r}).\nBuilt {path}")

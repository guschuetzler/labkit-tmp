"""Look at the sandbox without an agent.

    uv run -m data.look                  # the inbox
    uv run -m data.look ID               # everything about one case, exactly as the agent's lookup tool returns it
    uv run -m data.look actions          # what has been done since the last reset

This is what you use to work out the right answer for a scenario by hand.
"""

import sqlite3
import sys

from agent import process, tools

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if not what:
        print(getattr(tools, process.INBOX_TOOL).invoke({}))
    elif what == "actions":
        rows = sqlite3.connect(tools.DB_PATH).execute(f"SELECT * FROM {process.ACTION_TABLE} ORDER BY 1").fetchall()
        print("\n".join(" | ".join(str(v) for v in row[1:]) for row in rows) or "Nothing has been done since the last reset.")
    else:
        print(getattr(tools, process.LOOKUP_TOOL).invoke({process.ID_ARG: what}))

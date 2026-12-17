"""Check that the team repo is ready.

    uv run check_setup.py              # everything, including the model
    uv run check_setup.py --no-model   # Lab 5: nothing here needs a model yet

Fix the first FAIL and run it again until every line says PASS.
"""

import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
failed = False


def check(name: str, hint: str, fn) -> None:
    global failed
    if failed:
        print(f"SKIP {name}")
        return
    try:
        detail = fn()
        print(f"PASS {name}" + (f" ({detail})" if detail else ""))
    except Exception as error:
        failed = True
        print(f"FAIL {name}: {error}")
        print(f"     -> {hint}")


def packages():
    from importlib.metadata import version

    import langchain  # noqa: F401
    import langgraph  # noqa: F401
    import numpy  # noqa: F401

    return f"langchain {version('langchain')}, Python {sys.version_info.major}.{sys.version_info.minor}"


def sandbox():
    import sqlite3

    from data.reset_db import reset

    from agent import process

    conn = sqlite3.connect(reset())
    inbox = conn.execute(f"SELECT COUNT(*) FROM {process.CASE_TABLE} WHERE status = ?", (process.NEW_STATUS,)).fetchone()[0]
    conn.close()
    if inbox != process.INBOX_SIZE:
        raise RuntimeError(f"expected {process.INBOX_SIZE} {process.CASES} in the inbox, found {inbox}")
    return f"{process.NAME}: {inbox} {process.CASES} in the inbox"


def process_model():
    from agent import process

    for name in (f"{process.MODEL}.bpmn", f"{process.MODEL}.svg", f"{process.MODEL}.md", "annotation-sheet.csv", "volumes.md"):
        if not (ROOT / "process" / name).exists():
            raise RuntimeError(f"process/{name} is missing")
    return "process/"


def knowledge():
    from knowledge.search import keyword_search, load_chunks

    chunks = load_chunks()
    if not keyword_search("policy", k=1, chunks=chunks):
        raise RuntimeError("keyword search found nothing")
    return f"{len(chunks)} sections in knowledge/docs"


def env_file():
    if not (ROOT / ".env").exists():
        raise RuntimeError("there is no .env file")
    from agent import config

    return f"{config.PROVIDER}:{config.MODEL}"


def model_answers():
    from agent import config

    if config.PROVIDER == "ollama":
        try:
            with urllib.request.urlopen(f"{config.OLLAMA_BASE_URL}/api/tags", timeout=5) as response:
                names = [m["name"] for m in json.loads(response.read())["models"]]
        except OSError as error:
            raise RuntimeError(f"Ollama isn't answering at {config.OLLAMA_BASE_URL} ({error})")
        if not any(n == config.MODEL or n.startswith(config.MODEL + ":") for n in names):
            raise RuntimeError(f"Ollama doesn't have {config.MODEL}. It has: {', '.join(names) or 'no models'}")
    from agent.model import make_model

    reply = make_model().invoke("Reply with the single word: ready")
    return f"{config.MODEL} replied {str(reply.content).strip()[:20]!r}"


check("packages installed", "Run `uv sync` in this folder.", packages)
check("sandbox database builds", "Run `uv run data/reset_db.py` and read the error.", sandbox)
check("process model files", "Pull the latest version of the repo.", process_model)
check("knowledge documents", "Pull the latest version of the repo.", knowledge)
if "--no-model" not in sys.argv:
    check(".env file", "Copy .env.example to .env (it is ignored by git).", env_file)
    check("model answers", "Start Ollama and run `ollama pull` with the MODEL in your .env, or check the API key if PROVIDER=openai.", model_answers)

print("\nSomething needs fixing. See the first FAIL above." if failed else "\nReady.")
sys.exit(1 if failed else 0)

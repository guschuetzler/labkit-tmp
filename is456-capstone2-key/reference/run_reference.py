"""Instructor only: build a finished copy of the team repo and run it with the rule-based stand-in model.

    uv run --project ../../is456-capstone2-invoices python run_reference.py [--all] [--gate] [--mistakes] [-- runner args]
    PROCESS=returns uv run --project ../../is456-capstone2-returns python run_reference.py --all

Copies the starter (../../is456-capstone2-invoices, or -returns with PROCESS=returns) to a scratch folder, applies the Lab 6 write tools,
writes the reference scenarios, swaps the model for RulesModel and calls the
normal scenario runner. Nothing here loads a real model.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
PROCESS = os.environ.get("PROCESS", "invoices")
STARTER = HERE.parent.parent / f"is456-capstone2-{PROCESS}"
MODS = HERE if PROCESS == "invoices" else HERE.parent / PROCESS / "reference"  # the process's own answers
sys.path.insert(0, str(MODS))


def build(work: Path, everything: bool) -> None:
    shutil.copytree(STARTER, work, ignore=shutil.ignore_patterns(".venv", ".git", "traces", "__pycache__", "sandbox.db", "runs.csv", "index"), dirs_exist_ok=True)
    (work / "traces").mkdir(exist_ok=True)
    import make_scenarios
    import write_tools

    write_tools.apply(work / "agent" / "tools.py")
    for old in (work / "scenarios").glob("S-*.json"):
        old.unlink()
    make_scenarios.main(work / "scenarios", everything)


if __name__ == "__main__":
    flags = [a for a in sys.argv[1:] if a in ("--all", "--gate", "--mistakes", "--keep")]
    rest = [a for a in sys.argv[1:] if a not in flags and a != "--"]
    work = Path(os.environ.get("REFERENCE_DIR") or tempfile.mkdtemp(prefix="capstone2-ref-"))
    build(work, "--all" in flags)
    os.chdir(work)
    sys.path.insert(0, str(work))

    import agent.agent as agent_module
    import agent.model as model_module
    from stub_model import RulesModel

    import stub_model
    from agent import process

    mistakes = stub_model.MISTAKES3 if "--mistakes" in flags else {}
    model_module.make_model = lambda **_: RulesModel(mistakes=mistakes)
    agent_module.make_model = model_module.make_model
    if "--gate" in flags:
        agent_module.GATED_TOOLS = {process.IRREVERSIBLE_TOOL: True}

    import run_scenarios

    sys.argv = ["run_scenarios.py", *rest]
    print(f"(reference copy in {work})")
    run_scenarios.main()

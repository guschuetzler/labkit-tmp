"""Run one numbered job from the local-model kit on a lab machine, and zip what it produced.

This is for machines with no git: it runs from the unzipped bundle that make_bundle.py builds.

    uv run run.py            # list the jobs
    uv run run.py 0          # two-minute check with no model: does the kit work on this machine at all?
    uv run run.py 3          # run job 3
    uv run run.py 3 5        # run job 3, then job 5

Each job ends with one zip next to this file: is456-results-<machine>-job<N>-<time>.zip.
Send that back. It holds the summary, the logs, the traces and everything printed on screen.

Uses only the standard library. The kit itself runs inside the starter's own environment.
"""

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
# In the bundle this file sits at the top, beside the four folders. In the academy repo it sits in local-kit.
CODE = HERE if (HERE / "is456-academy").exists() else HERE.parent.parent
KIT = CODE / "is456-academy" / "local-kit"
EMBED = "embeddinggemma"
GRID = "default,steps,rules"

# (what it answers, process, kit step, chat model, prompts, rough minutes on a lab machine)
JOBS = {
    1: ("Lab 6, invoices: qwen3:1.7b with three prompts", "invoices", "lab6", "qwen3:1.7b", GRID, "20 to 30"),
    2: ("Lab 6, invoices: bonsai-2:2b with three prompts", "invoices", "lab6", "bonsai-2:2b", GRID, "20 to 50"),
    3: ("Labs 6 to 9, invoices: qwen3:1.7b told the order to work in", "invoices", "all", "qwen3:1.7b", "steps", "60 to 90"),
    4: ("Labs 6 to 9, returns: qwen3:1.7b told the order to work in", "returns", "all", "qwen3:1.7b", "steps", "60 to 90"),
    5: ("Lab 6, returns: qwen3:1.7b with three prompts", "returns", "lab6", "qwen3:1.7b", GRID, "20 to 30"),
    6: ("Lab 6, returns: bonsai-2:2b with three prompts", "returns", "lab6", "bonsai-2:2b", GRID, "20 to 50"),
    7: ("Labs 6 to 9, invoices: bonsai-2:2b with the starter's prompt", "invoices", "all", "bonsai-2:2b", "default", "30 to 70"),
    8: ("Labs 6 to 9, returns: bonsai-2:2b with the starter's prompt", "returns", "all", "bonsai-2:2b", "default", "30 to 70"),
    9: ("Lab 6, invoices: granite4.2:3b with the starter's prompt", "invoices", "lab6", "granite4.2:3b", "default", "25 to 35"),
    10: ("Lab 6, invoices: granite4.2:3b given the rules (15 of 15 on a GPU)", "invoices", "lab6", "granite4.2:3b", "rules", "60"),
    11: ("Lab 6, invoices: lfm3:1.7b with three prompts (not tried yet)", "invoices", "lab6", "lfm3:1.7b", GRID, "20 to 30"),
    12: ("Lab 6, invoices: qwen3:4b given the rules", "invoices", "lab6", "qwen3:4b", "rules", "30 to 40"),
    13: ("Lab 6, invoices: bonsai-2:4b with two prompts (not tried yet)", "invoices", "lab6", "bonsai-2:4b", "default,steps", "40 to 120"),
}


def say(text: str = "") -> None:
    print(text, flush=True)


def stay_awake() -> None:
    """Ask Windows not to sleep while this runs. Does nothing anywhere else."""
    try:
        import ctypes

        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    except Exception:
        pass


def tee(command: list[str], cwd: Path, log, env: dict) -> int:
    """Run a command, show what it prints, and keep a copy."""
    log.write(f"\n$ {' '.join(command)}\n")
    log.flush()
    try:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    except OSError as error:
        line = f"Could not start {command[0]}: {error}\n"
        print(line, end="", flush=True)
        log.write(line)
        return 127
    for line in process.stdout:
        try:
            print(line, end="", flush=True)
        except UnicodeEncodeError:  # an old console that can't show a character: the log still has it
            print(line.encode("ascii", "replace").decode(), end="", flush=True)
        log.write(line)
    process.wait()
    log.write(f"[exit {process.returncode}]\n")
    log.flush()
    return process.returncode


def run_job(number: int, stub: bool, quick: bool) -> Path:
    if number == 0:
        what, process, step, model, prompts, minutes = "Check: every step with a stand-in for the model. Loads nothing.", "invoices", "all", "qwen3:1.7b", "steps", "2"
        stub = quick = True
    else:
        what, process, step, model, prompts, minutes = JOBS[number]
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    host = "".join(c if c.isalnum() or c in "-." else "_" for c in socket.gethostname())
    log_path = HERE / f"is456-console-{host}-job{number}-{stamp}.log"
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
    started = time.time()
    before = {p.name for p in (KIT / "results").glob("*")} if (KIT / "results").exists() else set()

    with open(log_path, "w", encoding="utf-8") as log:
        header = [f"Job {number}: {what}", f"Machine: {socket.gethostname()}", f"Started: {datetime.now().isoformat(timespec='seconds')}", f"Rough time on a lab machine: {minutes} minutes", ""]
        say("\n".join(["", "=" * 70, *header]))
        log.write("\n".join(header) + "\n")

        ready, code = True, 0
        if not stub:
            needed = [model] + ([EMBED] if step == "all" else [])
            for name in needed:
                say(f"-- ollama pull {name} (quick if it's already here)")
                if tee(["ollama", "pull", name], HERE, log, env) != 0:
                    say(f"!! Could not get {name}. Is Ollama installed and running? Open the Ollama app, then run this again.")
                    ready = False
                    break
        if ready:
            command = ["uv", "run", "--project", str(CODE / f"is456-capstone2-{process}"), "python", "kit.py", step, "--process", process, "--models", model, "--prompts", prompts]
            command += (["--stub"] if stub else []) + (["--quick"] if quick else [])
            code = tee(command, KIT, log, env)
            if code != 0:
                say(f"!! The kit stopped with exit code {code}. The zip below still has everything it printed.")
            if not stub:
                tee(["ollama", "ps"], HERE, log, env)  # how the model was loaded: CPU or GPU, and the context size
        log.flush()
        crashed = [line.split()[1] for line in log_path.read_text(encoding="utf-8").splitlines() if line.startswith("!! ") and " crashed: " in line]
        made = sorted(p for p in (KIT / "results").glob("*") if p.name not in before) if (KIT / "results").exists() else []
        for folder in made:  # a command that failed inside a step is written in the summary, not printed
            if (folder / "summary.md").exists():
                text = (folder / "summary.md").read_text(encoding="utf-8")
                crashed += [f"{word} (see summary.md)" for word in ("run_scenarios exited", "index build failed") if word in text]
        verdict = "!! Did not run: see above." if not ready else f"!! Something failed: {', '.join(crashed)}" if crashed else "!! The kit stopped early." if code != 0 or not made else "Every step ran."
        say(verdict)
        log.write(verdict + "\n")
        footer = f"\nJob {number} took {round((time.time() - started) / 60, 1)} minutes.\n"
        say(footer)
        log.write(footer)

    zip_path = HERE / f"is456-results-{host}-job{number}-{stamp}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in made:
            (folder / "job.txt").write_text(f"Job {number}: {what}\nprocess {process}, step {step}, model {model}, prompts {prompts}{', stub' if stub else ''}{', quick' if quick else ''}\n", encoding="utf-8")
            shutil.copy(log_path, folder / "console.log")
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    z.write(path, path.relative_to(KIT / "results"))
        if not made:  # nothing was written: the console log is the whole story
            z.write(log_path, log_path.name)
    log_path.unlink()
    return zip_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("jobs", nargs="*", type=int, help="job numbers; none lists them")
    parser.add_argument("--stub", action="store_true", help="no model: tests this script and the kit")
    parser.add_argument("--quick", action="store_true", help="3 scenarios, 2 attacks, 1 run each")
    args = parser.parse_args()

    if not args.jobs:
        say("Jobs. Run one with: uv run run.py NUMBER\n")
        say("   0  Check: every step with a stand-in for the model. Loads nothing. About 2 minutes.")
        for number, (what, *_rest, minutes) in JOBS.items():
            say(f"  {number:2d}  {what}. Roughly {minutes} minutes.")
        return
    unknown = [n for n in args.jobs if n != 0 and n not in JOBS]
    if unknown:
        raise SystemExit(f"No job numbered {unknown}. Run with no number to see the list.")
    if not (KIT / "kit.py").exists():
        raise SystemExit(f"Can't find {KIT / 'kit.py'}. Run this from the unzipped is456-kit folder.")

    stay_awake()
    zips = [run_job(n, args.stub, args.quick) for n in args.jobs]
    say("=" * 70)
    say("Done. Send back:")
    for path in zips:
        say(f"  {path}")
    say("")
    say("Then delete this whole folder from the machine: it holds the answer key, and so do the zips.")


if __name__ == "__main__":
    main()

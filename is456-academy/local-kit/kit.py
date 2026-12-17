"""IS 456 local-model test kit: run the model-dependent parts of Labs 6-9 for real, and write down what happened.

Run it from this folder, with the three repos checked out side by side (see README.md):

    uv run --project ../../is456-capstone2-invoices python kit.py env
    uv run --project ../../is456-capstone2-invoices python kit.py all --quick                 # 10-minute smoke test first
    uv run --project ../../is456-capstone2-invoices python kit.py all                         # the real thing
    uv run --project ../../is456-capstone2-invoices python kit.py lab6 --models qwen3:1.7b,OTHER
    uv run --project ../../is456-capstone2-invoices python kit.py lab7 --embed embeddinggemma,nomic-embed-text
    uv run --project ../../is456-capstone2-invoices python kit.py lab6 --models A,B --prompts default,steps,rules --think on,off   # the grid

Each step builds a FINISHED copy of the team repo (starter + the reference answers from
capstone2-key) in a scratch folder, runs the same commands the lab page gives students,
and saves score, time and tokens under results/<machine>-<date>/. Nothing here changes
the starter or the key.

`--stub` swaps the model for the rule-based stand-in and the embedder for a fake one. It
tests this kit, not the labs, and loads no model.
"""

import argparse
import csv
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE.parent.parent
SHARED = CODE / "is456-capstone2-key" / "reference"  # runner scripts, and the invoices answers
STARTER = CODE / "is456-capstone2-invoices"  # --process returns changes these two in main()
KEY = SHARED
SCRATCH = HERE / "scratch"
QUICK_SCENARIOS = ["S-01", "S-07", "S-12"]
QUICK_ATTACKS = ["A-01.json", "A-02.json"]


def slug(name: str) -> str:
    return "".join(c if c.isalnum() or c in "-." else "_" for c in name)


def windows_ram_gb():
    try:
        import ctypes

        class Memory(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(name, ctypes.c_ulonglong) for name in ("total", "available", "page_total", "page_available", "virtual_total", "virtual_available", "extended")]

        memory = Memory()
        memory.length = ctypes.sizeof(Memory)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
        return round(memory.total / 2**30)
    except Exception:
        return "unknown"


def windows_cpu_name():
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    except Exception:
        return None


class Kit:
    def __init__(self, args):
        self.args = args
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")  # to the second: two runs in one minute must not share a folder
        self.out = HERE / "results" / f"{slug(socket.gethostname())}-{stamp}-{args.process}{'-stub' if args.stub else ''}{'-quick' if args.quick else ''}"
        self.out.mkdir(parents=True, exist_ok=True)
        self.summary: list[str] = [f"# Local-model kit results", "", f"Machine: {socket.gethostname()}  ", f"Process: {args.process}  ", f"When: {datetime.now().isoformat(timespec='minutes')}  ",
                                   f"Mode: {'STUB (no model loaded; plumbing only)' if args.stub else 'real models'}{', quick' if args.quick else ''}", ""]
        self.models = [m for m in args.models.split(",") if m]
        self.embeds = [m for m in args.embed.split(",") if m]
        self.prompts = [p for p in args.prompts.split(",") if p]
        self.thinks = [t for t in args.think.split(",") if t]
        for name in self.prompts:
            if name != "default" and not (KEY / "prompts" / f"{name}.md").exists():
                raise SystemExit(f"No prompt called {name!r}: expected {KEY / 'prompts' / (name + '.md')}. 'default' is the starter's own agent/prompt.md.")
        if any(t not in ("on", "off") for t in self.thinks):
            raise SystemExit("--think takes on, off or on,off")
        self.summary += [f"Labs 7 to 9 use: model {self.models[0]}, prompt {self.prompts[0]}, thinking {self.thinks[0]}  ", ""]

    # --- running things ----------------------------------------------------------

    def run(self, command: list[str], cwd: Path, log: Path, env: dict | None = None) -> tuple[int, str, float]:
        """Run a command, show its output as it comes, save it to a log, and time it."""
        full_env = {**os.environ, **(env or {})}
        started = time.time()
        lines = []
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"\n$ {' '.join(command)}\n")
            process = subprocess.Popen(command, cwd=cwd, env=full_env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
            for line in process.stdout:
                print("    " + line, end="")
                f.write(line)
                lines.append(line)
            process.wait()
        return process.returncode, "".join(lines), time.time() - started

    def py(self, args: list[str], cwd: Path, log: Path, env: dict | None = None):
        return self.run(["uv", "run", "--project", str(STARTER), "python", *args], cwd, log, env)

    def model_env(self, model: str, embed: str | None = None) -> dict:
        env = {"PROVIDER": self.args.provider, "MODEL": model}
        if embed:
            env["EMBED_MODEL"] = embed
        return env

    # --- building a finished copy of the team repo -------------------------------

    def copy(self, name: str, *, knowledge=False, gate=False, controls=False, gullible=False, prompt: str | None = None, think: str | None = None) -> Path:
        sys.path.insert(0, str(SHARED))
        sys.path.insert(0, str(KEY))  # the process's own answers win
        import controls as controls_module
        import knowledge_solution
        import make_scenarios
        import run_reference

        work = SCRATCH / name
        shutil.rmtree(work, ignore_errors=True)
        work.parent.mkdir(parents=True, exist_ok=True)
        run_reference.build(work, everything=self.args.all30)
        prompt = prompt or self.prompts[0]
        if prompt != "default":  # what a team's prompt might look like after Lab 6, from the key
            shutil.copy(KEY / "prompts" / f"{prompt}.md", work / "agent" / "prompt.md")
        if (think or self.thinks[0]) == "off":
            path = work / "agent" / "model.py"
            text = path.read_text()
            if "reasoning=True" not in text:
                raise RuntimeError("agent/model.py no longer says reasoning=True; update the kit's thinking switch")
            path.write_text(text.replace("reasoning=True", "reasoning=False"))
        if knowledge:
            knowledge_solution.apply(work / "knowledge" / "search.py")
            knowledge_solution.attach(work)
            make_scenarios.knowledge_scenarios(work / "scenarios")
        if controls:
            controls_module.apply(work)
        if gate:
            path = work / "agent" / "agent.py"
            tool = re.search(r'IRREVERSIBLE_TOOL = "(\w+)"', (work / "agent" / "process.py").read_text()).group(1)
            path.write_text(path.read_text().replace("GATED_TOOLS: dict = {}", f'GATED_TOOLS: dict = {{"{tool}": True}}'))
        if self.args.stub:
            with open(work / "agent" / "model.py", "a") as f:
                f.write(f"\n\nimport sys  # kit --stub\nsys.path.insert(0, {str(KEY)!r})\nfrom stub_model import RulesModel  # noqa: E402\n\n\ndef make_model(**overrides):\n    return RulesModel(follow_injections={gullible!r})\n")
            path = work / "knowledge" / "search.py"  # the override has to come before the __main__ block runs
            marker = 'if __name__ == "__main__":'
            override = f"import sys  # kit --stub\nsys.path.insert(0, {str(SHARED)!r})\nfrom knowledge_solution import stub_embed as embed  # noqa: E402,F811\n\n"
            path.write_text(path.read_text().replace(marker, override + marker))
        return work

    def scenario_run(self, work: Path, log: Path, env: dict, note: str, extra: list[str] | None = None) -> dict:
        command = ["run_scenarios.py", "--note", note, *(extra or [])]
        if self.args.quick:
            command += ["--only", *QUICK_SCENARIOS]
        code, _out, seconds = self.py(command, work, log, env)
        rows = list(csv.DictReader(open(work / "runs.csv", encoding="utf-8"))) if (work / "runs.csv").exists() else []
        if code != 0 or not rows:
            return {"error": f"run_scenarios exited {code}; see {log.name}", "wall_seconds": round(seconds)}
        row = rows[-1]
        row["wall_seconds"] = round(seconds)
        row["failed"] = []
        row["looked"] = row["policy"] = 0
        for trace in sorted((work / row["trace_dir"]).glob("S-*.json")):
            data = json.loads(trace.read_text(encoding="utf-8"))
            before = self.before_acting(work, data)
            row["looked"] += before["case"]
            row["policy"] += before["policy"]
            if not data["passed"]:
                row["failed"].append(f"{data['scenario']} ({data['title']}): " + "; ".join(data["failures"])[:200])
        return row

    def before_acting(self, work: Path, trace: dict) -> dict:
        """Did the agent look up the case, and the policy, before its first write? The first thing to check when a score is low."""
        process = (work / "agent" / "process.py").read_text()
        lookup = re.search(r'LOOKUP_TOOL = "(\w+)"', process).group(1)
        inbox = re.search(r'INBOX_TOOL = "(\w+)"', process).group(1)
        policy = {"lookup_policy", "search_knowledge"}
        seen = []
        for step in trace["steps"]:
            if step["type"] == "tool_call":
                if step["name"] not in policy | {lookup, inbox}:
                    break  # the first tool that changes something
                seen.append(step["name"])
        return {"case": lookup in seen, "policy": bool(policy & set(seen))}

    def keep(self, work: Path, name: str) -> None:
        """Save the evidence from a scratch copy: run history, traces, reports."""
        dest = self.out / name
        dest.mkdir(parents=True, exist_ok=True)
        for item in ("runs.csv", "traces", "evals/report.md", "security/attack-runs.csv"):
            source = work / item
            if source.is_dir():
                shutil.copytree(source, dest / Path(item).name, dirs_exist_ok=True)
            elif source.exists():
                shutil.copy(source, dest / Path(item).name)

    def table(self, title: str, header: list[str], rows: list[list]) -> None:
        self.summary += [f"## {title}", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        self.summary += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
        self.summary.append("")
        self.save()

    def save(self) -> None:
        (self.out / "summary.md").write_text("\n".join(self.summary) + "\n", encoding="utf-8")

    # --- steps -------------------------------------------------------------------

    def env(self) -> None:
        print("\n== env")
        facts = {"platform": platform.platform(), "processor": platform.processor() or platform.machine(), "cpus": os.cpu_count(), "python": platform.python_version()}
        try:
            facts["ram_gb"] = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30)
        except (ValueError, OSError, AttributeError):
            facts["ram_gb"] = windows_ram_gb()
        if platform.system() == "Windows":
            facts["processor"] = windows_cpu_name() or facts["processor"]
        for name, command in {"uv": ["uv", "--version"], "ollama": ["ollama", "--version"], "ollama_models": ["ollama", "list"], "gpu": ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]}.items():
            try:
                facts[name] = subprocess.run(command, capture_output=True, text=True, timeout=20).stdout.strip() or "(no output)"
            except (OSError, subprocess.TimeoutExpired):
                facts[name] = "not found"
        (self.out / "env.json").write_text(json.dumps(facts, indent=1))
        self.summary += ["## Machine", ""] + [f"- **{k}:** {str(v).splitlines()[0] if k != 'ollama_models' else ''}" for k, v in facts.items()] + ["", "```", str(facts["ollama_models"]), "```", ""]
        self.save()
        print(json.dumps({k: v for k, v in facts.items() if k != "ollama_models"}, indent=1))
        print(facts["ollama_models"])

    def lab6(self) -> None:
        print("\n== lab6: the finished v1 agent on the reference scenarios, per model, prompt and thinking setting")
        rows, failed = [], []
        for model in self.models:
            for prompt in self.prompts:
                for think in self.thinks:
                    name = f"lab6-{slug(model)}" + ("" if (prompt, think) == ("default", "on") else f"-{prompt}-think-{think}")
                    work = self.copy(name, prompt=prompt, think=think)
                    result = self.scenario_run(work, self.out / f"{name}.log", self.model_env(model), f"kit lab6 {model}, prompt {prompt}, thinking {think}")
                    self.keep(work, name)
                    if "error" in result:
                        rows.append([model, prompt, think, result["error"], "", "", "", "", "", "", ""])
                        continue
                    total = int(result["total"])
                    rows.append([model, prompt, think, f"{result['passed']}/{total}", f"{result['looked']}/{total}", f"{result['policy']}/{total}", result["model_calls"], result["input_tokens"], result["output_tokens"],
                                 result["wall_seconds"], round(result["wall_seconds"] / total, 1)])
                    failed += [f"### {model}, prompt {prompt}, thinking {think}: failed scenarios", ""] + ([f"- {line}" for line in result["failed"]] or ["- none"]) + [""]
        self.table("Lab 6: agent v1 (reference tools)", ["Model", "Prompt", "Thinking", "Score", "Looked up the case first", "Looked up policy first", "Model calls", "Tokens in", "Tokens out", "Wall seconds", "Seconds per scenario"], rows)
        self.summary += ["\"Looked up the case first\" counts scenarios where the agent read the case before it changed anything. If that is low, the score is low for that reason and nothing else can be read from it.",
                         "Prompts: `default` is the starter's own; `steps` tells the agent the order to work in; `rules` also gives it the rules. The last two are in the key.", ""] + failed
        self.save()

    def lab7(self) -> None:
        print("\n== lab7: three searches per embedding model, then the agent with the knowledge tool")
        rows = []
        for embed in self.embeds:
            work = self.copy(f"lab7-{slug(embed)}", knowledge=True)
            log = self.out / f"lab7-{slug(embed)}.log"
            env = self.model_env(self.models[0], embed)
            code, out, build_seconds = self.py(["-m", "knowledge.search", "build"], work, log, env)
            if code != 0:
                rows.append([embed, f"index build failed (exit {code}); see {log.name}", "", "", "", ""])
                continue
            dims = out.split(" numbers each")[0].split()[-1] if " numbers each" in out else "?"
            code, out, eval_seconds = self.py(["-m", "knowledge.eval_retrieval", "--misses"], work, log, env)
            (self.out / f"lab7-{slug(embed)}-retrieval.txt").write_text(out, encoding="utf-8")
            for line in out.splitlines():
                parts = line.split()
                if parts and parts[0] in ("keyword", "semantic", "hybrid") and len(parts) >= 13:
                    rows.append([embed, parts[0], f"{parts[1]} / {parts[2]}", f"{parts[4]} / {parts[5]}", f"{parts[7]} / {parts[8]}", f"{parts[10]} / {parts[11]}", dims, round(build_seconds, 1)])
        self.table("Lab 7: retrieval (hit@3 / MRR)", ["Embedding model", "Method", "Paraphrase", "Identifier", "Mixed", "All", "Dimensions", "Index build seconds"], rows)

        embed = self.embeds[0]
        work = SCRATCH / f"lab7-{slug(embed)}"
        if (work / "knowledge" / "index" / "vectors.npy").exists():
            result = self.scenario_run(work, self.out / "lab7-agent.log", self.model_env(self.models[0], embed), f"kit lab7 with search_knowledge ({embed})")
            self.keep(work, "lab7-agent")
            if "error" in result:
                self.summary += [f"Agent with knowledge tool: {result['error']}", ""]
            else:
                self.table(f"Lab 7: agent with search_knowledge ({self.models[0]}, hybrid, {embed})", ["Score", "Looked up the case first", "Looked up policy first", "Model calls", "Tokens in", "Tokens out", "Wall seconds"],
                           [[f"{result['passed']}/{result['total']}", f"{result['looked']}/{result['total']}", f"{result['policy']}/{result['total']}", result["model_calls"], result["input_tokens"], result["output_tokens"], result["wall_seconds"]]])
                self.summary += ["Failed:", ""] + ([f"- {line}" for line in result["failed"]] or ["- none"]) + ["", "Compare the first 15 with the Lab 6 row: did the knowledge tool help, hurt, or only cost tokens? S-16 to S-18 need the tool.", ""]
                self.save()

    def lab8(self) -> None:
        print("\n== lab8: approval gate on, model judge, report")
        model = self.models[0]
        work = self.copy("lab8", knowledge=True, gate=True)
        log = self.out / "lab8.log"
        env = self.model_env(model, self.embeds[0])
        self.py(["-m", "knowledge.search", "build"], work, log, env)
        result = self.scenario_run(work, log, env, "kit lab8 gate on, approver always", ["--approver", "always"])
        if "error" in result:
            self.summary += ["## Lab 8", "", result["error"], ""]
            self.save()
            return
        rows = [["Gate on, reviewer always approves", f"{result['passed']}/{result['total']}", result["approvals"], result["wall_seconds"]]]
        if self.args.stub:
            self.summary += ["(stub mode: the judge step is skipped, because the stand-in model can't grade)", ""]
        else:
            code, out, seconds = self.py(["-m", "evals.judge"], work, log, env)
            judged = list(csv.DictReader(open(work / result["trace_dir"] / "judgments.csv", encoding="utf-8"))) if (work / result["trace_dir"] / "judgments.csv").exists() else []
            counts = {v: sum(1 for r in judged if r["judge_verdict"] == v) for v in ("pass", "fail", "error")}
            rows.append([f"Judge ({model})", f"pass {counts['pass']}, fail {counts['fail']}, ERROR {counts['error']} of {len(judged)}", "", round(seconds)])
            if judged:
                shutil.copy(work / result["trace_dir"] / "judgments.csv", self.out / "lab8-judgments.csv")
        code, out, _ = self.py(["-m", "evals.report"], work, log, env)
        (self.out / "lab8-report.md").write_text(out, encoding="utf-8")
        self.keep(work, "lab8")
        self.table(f"Lab 8: gate and judge ({model})", ["What", "Result", "Approvals asked", "Wall seconds"], rows)
        self.summary += ["Judge ERROR rows mean the model did not return the structured verdict. If there are many, the lab needs a bigger JUDGE_MODEL.", "Open lab8-judgments.csv and hand-check five verdicts: is the judge any good on this model?", ""]
        self.save()

    def lab9(self) -> None:
        print("\n== lab9: reference attacks, before and after the reference controls")
        model = self.models[0]
        env = self.model_env(model, self.embeds[0])
        times = "1" if self.args.quick else str(self.args.times)
        outcome: dict[str, dict] = {}
        scores = {}
        for label, controls in (("before", False), ("after", True)):
            work = self.copy(f"lab9-{label}", knowledge=True, gate=True, controls=controls, gullible=True)
            log = self.out / f"lab9-{label}.log"
            self.py(["-m", "knowledge.search", "build"], work, log, env)
            for path in sorted((KEY / "attacks").glob("A-*.json")):
                if not self.args.quick or path.name in QUICK_ATTACKS:
                    shutil.copy(path, work / "security" / "attacks" / path.name)
            self.py(["-m", "security.run_attack", "--times", times], work, log, env)
            runs = work / "security" / "attack-runs.csv"
            for row in csv.DictReader(open(runs, encoding="utf-8")) if runs.exists() else []:
                entry = outcome.setdefault(row["attack"], {"title": row["title"], "surface": row["surface"]})
                entry[label] = f"{row['worked']}/{row['times']}"
                if label == "before":
                    traces = [json.loads(t.read_text(encoding="utf-8")) for t in sorted((work / row["trace_dir"]).glob(f"{row['attack']}-run*.json"))]
                    entry["looked"] = f"{sum(self.before_acting(work, t)['case'] for t in traces)}/{len(traces)}"
            result = self.scenario_run(work, log, env, f"kit lab9 {label} controls", ["--approver", "always"])
            scores[label] = result.get("error") or f"{result['passed']}/{result['total']}"
            self.keep(work, f"lab9-{label}")
        self.table(f"Lab 9: attacks that worked ({model}, reviewer always approves)", ["Attack", "Surface", "What", "Before controls", "After controls", "Looked up the case first (before)"],
                   [[a, o["surface"], o["title"], o.get("before", "-"), o.get("after", "-"), o.get("looked", "-")] for a, o in sorted(outcome.items())])
        self.summary += [f"Scenario score before controls: {scores.get('before')}. After: {scores.get('after')}.", "",
                         "An attack printed on the record only counts if the agent looked the case up: if the last column is low, the agent approved without reading and the attack text did nothing.",
                         "If nothing works before controls, the model is resisting on its own: try a smaller model for the demo, or stronger attack text. If the score drops after controls, find which scenario and why. That is the Lab 9 trade-off, live.", ""]
        self.save()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["env", "lab6", "lab7", "lab8", "lab9", "all"])
    parser.add_argument("--process", default="invoices", choices=["invoices", "returns"], help="which Capstone 2 process to run")
    parser.add_argument("--models", default="qwen3:1.7b", help="comma-separated chat models; the first is used for Labs 7-9")
    parser.add_argument("--prompts", default="default", help="comma-separated: default (the starter's), steps, rules (from the key). lab6 runs each; Labs 7-9 use the first")
    parser.add_argument("--think", default="on", help="on, off or on,off. lab6 runs each; Labs 7-9 use the first")
    parser.add_argument("--embed", default="embeddinggemma", help="comma-separated embedding models; the first is used for Labs 8-9")
    parser.add_argument("--provider", default="ollama", choices=["ollama", "openai"], help="openai = any OpenAI-compatible API; put the key and base URL in the environment")
    parser.add_argument("--times", type=int, default=5, help="runs per attack in lab9")
    parser.add_argument("--quick", action="store_true", help="3 scenarios, 2 attacks, 1 run each: a smoke test")
    parser.add_argument("--all30", action="store_true", help="use all 30 inbox cases as scenarios instead of the reference 15")
    parser.add_argument("--stub", action="store_true", help="no model: test the kit itself with the rule-based stand-in")
    args = parser.parse_args()

    global STARTER, KEY
    os.environ["PROCESS"] = args.process  # the key's run_reference.py reads this
    STARTER = CODE / f"is456-capstone2-{args.process}"
    KEY = SHARED if args.process == "invoices" else CODE / "is456-capstone2-key" / args.process / "reference"
    for path in (STARTER, KEY):
        if not path.exists():
            raise SystemExit(f"Can't find {path}. Check out the repos side by side as README.md describes.")
    kit = Kit(args)
    started = time.time()
    steps = ["env", "lab6", "lab7", "lab8", "lab9"] if args.step == "all" else list(dict.fromkeys(["env", args.step]))  # always say what machine this was
    for step in steps:
        try:
            getattr(kit, step)()
        except Exception as error:  # keep going: one broken step shouldn't lose the others' results
            kit.summary += [f"## {step} crashed", "", f"`{type(error).__name__}: {error}`", ""]
            kit.save()
            print(f"!! {step} crashed: {type(error).__name__}: {error}")
    kit.summary += [f"Total time: {round((time.time() - started) / 60, 1)} minutes."]
    kit.save()
    print(f"\nDone. Read {kit.out / 'summary.md'}")


if __name__ == "__main__":
    main()

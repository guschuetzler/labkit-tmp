"""Print one saved run, step by step (Lab 8).

    uv run -m evals.show_trace S-03                          # from the newest run
    uv run -m evals.show_trace S-03 traces/20270318-101500
"""

import json
import sys
from pathlib import Path

from evals.judge import newest_run

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    run_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else newest_run()
    trace = json.loads((run_dir / f"{sys.argv[1]}.json").read_text(encoding="utf-8"))
    print(f"{trace['scenario']}  {trace['title']}\nPrompt: {trace['prompt']}\n")
    for i, step in enumerate(trace["steps"], 1):
        if step["type"] == "model":
            if step.get("thinking"):
                print(f"{i:2} [thinking]    {step['thinking'].strip()[:500]}")
            print(f"{i:2} [model]       {step['text'].strip() or '(no text: it asked for a tool)'}   ({step['input_tokens']} in, {step['output_tokens']} out)")
        elif step["type"] == "tool_call":
            print(f"{i:2} [tool call]   {step['name']}({json.dumps(step['args'])})")
        elif step["type"] == "tool_result":
            print(f"{i:2} [tool result] {step['result'][:700]}")
        elif step["type"] == "approval":
            print(f"{i:2} [approval]    {step['decision']['type'].upper()} for {step['name']}\n                 shown to the reviewer: {step['shown'][:300]!r}")
    print(f"\n{'PASSED' if trace['passed'] else 'FAILED'}" + "".join(f"\n  - {f}" for f in trace["failures"]))
    print(f"{trace['model_calls']} model calls, {trace['input_tokens']} in / {trace['output_tokens']} out tokens, ${trace['cost_usd']:.4f}, {trace['seconds']}s")

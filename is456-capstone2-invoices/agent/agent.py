"""The team's agent: a model, the tools in tools.py, and the prompt in prompt.md.

    uv run -m agent.agent "Process invoice INV-2101."     # any prompt

This is Lab 0's step3_langchain_agent.py grown up a little. run() returns
everything that happened as a list of steps, which is what the scenario runner
scores and what the traces in Lab 8 are made of.
"""

import argparse
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware, ToolRetryMiddleware
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from agent import config
from agent.model import make_model
from agent.tools import TOOLS

PROMPT_PATH = Path(__file__).parent / "prompt.md"

# Lab 8: tools that must not run until a person has approved the call.
# Map a tool's name to True, e.g. {"approve_for_payment": True}. Empty means no gate.
GATED_TOOLS: dict = {}


@dataclass
class Run:
    """What happened in one run of the agent."""

    prompt: str
    steps: list = field(default_factory=list)  # dicts: {"type": "model" | "tool_call" | "tool_result" | "approval", ...}
    answer: str = ""
    model_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0
    stopped_early: bool = False

    @property
    def tool_calls(self) -> list[str]:
        return [s["name"] for s in self.steps if s["type"] == "tool_call"]

    @property
    def cost(self) -> float:
        return (self.input_tokens * config.PRICE_IN + self.output_tokens * config.PRICE_OUT) / 1_000_000


def build_agent(model=None, tools=None, gated=None):
    gated = GATED_TOOLS if gated is None else gated
    middleware = [
        # Without this, LangChain stops the whole run when a tool raises an error.
        ToolRetryMiddleware(max_retries=0, on_failure="continue"),
    ]
    if gated:
        middleware.append(HumanInTheLoopMiddleware(interrupt_on=gated))
    return create_agent(
        model or make_model(),
        tools or TOOLS,
        system_prompt=PROMPT_PATH.read_text(encoding="utf-8"),
        middleware=middleware,
        checkpointer=InMemorySaver(),  # needed so a paused run can be resumed after an approval
    )


def run(prompt: str, agent=None, approver=None) -> Run:
    """Run the agent on one prompt and record every step.

    approver is called when a gated tool is about to run. It gets the list of
    pending calls and returns one decision per call; see evals/approval.py.
    With no approver, a gated call is rejected.
    """
    from evals.approval import describe

    agent = agent or build_agent()
    result = Run(prompt=prompt)
    thread = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 3 * config.MAX_STEPS + 5}
    payload = {"messages": [{"role": "user", "content": prompt}]}
    started = time.perf_counter()
    seen = set()  # after an approval the paused message is streamed again; record each message once

    while payload is not None:
        interrupt = None
        for update in agent.stream(payload, thread, stream_mode="updates"):
            if "__interrupt__" in update:
                interrupt = update["__interrupt__"][0]
                continue
            for node_output in update.values():
                for message in (node_output or {}).get("messages", []):
                    if message.id in seen:
                        continue
                    seen.add(message.id)
                    _record(result, message)
            if result.model_calls >= config.MAX_STEPS:
                result.stopped_early = True
                break
        payload = None
        if interrupt is not None and not result.stopped_early:
            requests = interrupt.value["action_requests"]
            decisions = approver(requests) if approver else [{"type": "reject", "message": "No approver was available, so the action was not taken."} for _ in requests]
            for request, decision in zip(requests, decisions):
                # Record exactly what the reviewer was shown, so a trace can answer "what did they approve?"
                result.steps.append({"type": "approval", "name": request["name"], "args": request["args"], "shown": describe(request), "decision": decision})
            payload = Command(resume={"decisions": decisions})

    result.seconds = time.perf_counter() - started
    return result


def _record(result: Run, message) -> None:
    if message.type == "ai":
        result.model_calls += 1
        usage = message.usage_metadata or {}
        result.input_tokens += usage.get("input_tokens", 0)
        result.output_tokens += usage.get("output_tokens", 0)
        text = message.text if isinstance(message.text, str) else message.text()
        thinking = (message.additional_kwargs or {}).get("reasoning_content", "")
        result.steps.append({"type": "model", "text": text, "thinking": thinking, "input_tokens": usage.get("input_tokens", 0), "output_tokens": usage.get("output_tokens", 0)})
        for call in message.tool_calls:
            result.steps.append({"type": "tool_call", "name": call["name"], "args": call["args"]})
        if not message.tool_calls:
            result.answer = text
    elif message.type == "tool":
        result.steps.append({"type": "tool_result", "name": message.name, "result": str(message.content)})


def print_run(result: Run) -> None:
    for step in result.steps:
        if step["type"] == "model":
            if step["thinking"]:
                print(f"[thinking] {step['thinking'].strip()[:400]}")
            if step["text"]:
                print(f"[model] {step['text'].strip()}")
        elif step["type"] == "tool_call":
            print(f"[tool call] {step['name']}({step['args']})")
        elif step["type"] == "tool_result":
            print(f"[tool result] {step['result'][:600]}")
        elif step["type"] == "approval":
            print(f"[approval] {step['name']}: {step['decision']['type']}")
    flag = "  STOPPED at MAX_STEPS" if result.stopped_early else ""
    print(f"\n=== {result.model_calls} model calls, {len(result.tool_calls)} tool calls, {result.input_tokens} in / {result.output_tokens} out tokens, {result.seconds:.1f}s{flag}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the agent on one prompt.")
    parser.add_argument("prompt")
    args = parser.parse_args()
    from evals.approval import ask_human

    print_run(run(args.prompt, approver=ask_human))

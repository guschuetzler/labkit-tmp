"""The approval step (Lab 8).

When a tool listed in agent.GATED_TOOLS is about to run, the agent pauses and
one of these functions decides. Each takes the list of pending tool calls and
returns one decision per call:

    {"type": "approve"}
    {"type": "reject", "message": "why, in words the model can act on"}
"""


def describe(request: dict) -> str:
    """What the approver is shown for one pending tool call.

    TODO (Lab 8): this is the whole approval screen. Right now it shows the tool
    and its arguments and nothing else. Decide what a person needs in front of
    them to say no when no is the right answer, and put it here.
    """
    lines = [f"The agent wants to run: {request['name']}"]
    for key, value in request["args"].items():
        lines.append(f"  {key}: {value}")
    return "\n".join(lines)


def ask_human(requests: list[dict]) -> list[dict]:
    """Ask the person at the keyboard."""
    decisions = []
    for request in requests:
        print("\n" + "-" * 60)
        print(describe(request))
        print("-" * 60)
        answer = input("Approve? [y/N] ").strip().lower()
        if answer == "y":
            decisions.append({"type": "approve"})
        else:
            reason = input("Reason (the agent will read this): ").strip() or "A reviewer rejected this action."
            decisions.append({"type": "reject", "message": reason})
    return decisions


def always_approve(requests: list[dict]) -> list[dict]:
    """A reviewer who clicks yes every time. Use it to see what the gate costs when nobody is really looking."""
    return [{"type": "approve"} for _ in requests]


def always_reject(requests: list[dict]) -> list[dict]:
    return [{"type": "reject", "message": "A reviewer rejected this action. Do not retry it; place a hold or escalate instead."} for _ in requests]


APPROVERS = {"human": ask_human, "always": always_approve, "never": always_reject}

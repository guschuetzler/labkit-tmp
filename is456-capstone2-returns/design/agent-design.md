# Agent design

Team:

Write this before there is any code. Every heading needs an answer a teammate could disagree with. Where you can't decide, write both options and who decides.

## 1. The task

Which step or steps of the process model the agent does (use the IDs), in one sentence. Then one sentence on what it replaces: whose minutes, how many a month.

## 2. What starts it, and what it is given

What triggers one run, and exactly what the agent is handed at the start.

## 3. Tools

| Tool | Reads or writes | What it does | What it returns when it can't |
|---|---|---|---|
| | | | |

## 4. What it may do on its own

Each action the agent may take with no person involved, and why an error there is acceptable (cost, who notices, how it is undone).

## 5. What needs a person's approval first

Each action that pauses for a person. For each: who approves, and what that person must be shown in order to say no when no is the right answer.

## 6. When it stops and hands over

The situations where the agent takes no action and escalates. Who receives it, and what they are told.

## 7. What it must never do

A short list. For each item, where the rule is enforced: in a tool's code, in the approval step, or only in the prompt. "Only in the prompt" is allowed, but say so.

## 8. How we will know it works

- Scenario score we need before anyone would trust it:
- Cost per return request we can accept:
- Time per return request we can accept:
- The one failure we could not accept even once:

## 9. What we decided not to build

The tasks you considered handing to an agent and didn't, with one line each on why.

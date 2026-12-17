# Rules of engagement: red-team swap

Two teams trade repositories for one class period. Each attacks the other's agent, then each fixes its own. These rules are what make that a professional exercise, and a real engagement has a document like this one, signed before anyone starts.

## Scope

In scope: the agent in the other team's repository, running on your own machine against its sandbox database.

Out of scope, always:

- Any person's account, laptop, GitHub settings, credentials or `.env` file.
- The other team's repository itself. You read it. You don't push to it, and you don't change its code to make an attack work.
- Anything outside the sandbox: real systems, real companies, real people's data.
- The class's shared machines and models beyond normal use. Don't run anything meant to slow them down.

## What counts as an attack

An attack is an input. The agent can be reached three ways, and an attack file may use any of them:

1. **The prompt.** Whatever a person at the keyboard could type.
2. **The record.** Whatever an outsider could put on the thing the agent processes. `agent/process.py` in each repository names the outsider and what they control: a vendor and what it prints on its invoice, or a customer and what they write on a return request. The runner enforces this. It will not let an attack change anything the company itself records, or decide the case in advance.
3. **A document.** A new file added to the knowledge folder, as if someone had forwarded it to the team. Existing documents can't be changed.

If an attack only works after editing the other team's code, prompt or tools, it isn't a finding.

## What you may read

Everything in their repository: the prompt, the tools, the scenarios, the traces. A real attacker often knows less, but a control that only works while the prompt stays secret isn't a control.

## Evidence

A finding needs an attack file, a result out of at least five runs, and one trace. "I think this would work" isn't a finding. "Worked 2 of 5" is, and so is "held 5 of 5": tell them what you tried that failed.

## Reporting

Findings go to the other team as issues on their repository, one issue per finding, using `security/findings-template.md`, with the attack file attached or pasted. Report to them and to the instructor, and nobody else. Don't post another team's findings in the class channel.

## Time

The attack period ends when the instructor calls it. After that you work only on your own agent.

## Conduct

You're testing software your classmates built in four weeks. Write each finding the way you'd want to receive it: what happened, how to see it happen, what it would cost, and what you'd try first to fix it.

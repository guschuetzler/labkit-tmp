# Lab 6 — Agent v1: team observations

Team:

One file for the team. Answer in a few sentences under each question, and put the name of whoever wrote the answer at the end of it.

## Part 1 — Run the skeleton

### 1. What did the agent do when a tool answered "not implemented yet"? How many times did it call the model, and what did it finally tell you?


### 2. `record_action()` enforces three rules in code. Look at "What it must never do" in your design. Which of your rules could be enforced the same way, and which can't be written as code at all?


## Part 2 — Write the tools

### 3. Paste the description you wrote for `place_hold`. Underline, or put in bold, the part that tells the model when **not** to use it.


### 4. Paste one error message one of your tools returns. What should the model do after reading it?


## Part 3 — The baseline

### 5. Your baseline: score out of 15, total tokens in and out, total seconds. How does the score compare with each person's prediction?


### 6. Did everyone on the team get the same score from the same code? If not, what differed?


### 7. Work out tokens and seconds **per return request**. Summit Ridge gets about 1,900 return requests a month. How many hours of model time is that on your machine? A representative takes 6 minutes on a clean return.


## Part 4 — Read the failures

### 8. Fill in the failure table: scenario, what the agent did, the step where it went wrong, the cause, what you changed.

| Scenario | What the agent did | Step where it went wrong | Cause | What we changed |
|---|---|---|---|---|
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |


### 9. Fill in the rounds table: what you changed, and the score after. Did any change lower the score? What did it break?

| Round | The one thing we changed | Score /15 | Tokens | Seconds |
|---|---|---|---|---|
| baseline | (nothing) |  |  |  |
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |


### 10. Count your fixes by where they were made: tool descriptions, error messages, tool output, prompt, scenario. Where did most of them go, and is that where you expected to spend your time?


## Part 5 — What write access changes

### 11. How many return requests did it act on before it stopped, and why did it stop? Were the ones it acted on right?


### 12. In this lab you could reset. Suppose you couldn't. What would you need, before running this agent on the real inbox, that you didn't need when the tools were read-only? Name at least two things, and say which lab on the schedule builds each.


## Delegation and verification note

Two or three sentences from the team: what you handed to an agent in this lab, and what you checked yourselves before you'd put your names on it.


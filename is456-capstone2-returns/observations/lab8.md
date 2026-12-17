# Lab 8 — Evals and an approval gate: team observations

Team:

One file for the team. Answer in a few sentences under each question, and put the name of whoever wrote the answer at the end of it.

## Part 1 — The approval step

### 1. When you rejected the approval in 1a, what did the agent do next? Was that what your design says should happen?


### 2. Fill in the drill table: for the bare screen and for yours, wrong approvals caught, good approvals blocked, and seconds per request.

| Screen | Reviewer | Wrong approvals caught (of 4) | Good approvals blocked (of 4) | Seconds per request |
|---|---|---|---|---|
| bare |  |  |  |  |
| ours |  |  |  |  |


### 3. Paste your approval screen for one request. For each line on it, say whether it comes from the agent or from the database, and why that matters.


### 4. With a reviewer who always says yes, how did the score compare with no gate at all? What does the gate give you in that case, and what doesn't it give you?


### 5. Summit Ridge gets about 1,900 return requests a month and most are refunded. Using your seconds per request, how much of a person's month is your gate? What would you change in the design so that the reviewer sees fewer, and which ones should they still see?


## Part 2 — Traces

### 6. Three months from now the CFO asks why a particular return was refunded. Which lines of the trace answer her? Is anything she'd want missing?


## Part 3 — A judge

### 7. Agreement between you and the judge, out of ten, before and after your change. How many were in the "you fail, judge pass" cell?

| | Agreement /10 | You pass, judge fail | You fail, judge pass |
|---|---|---|---|
| Before the change |  |  |  |
| After the change |  |  |  |


### 8. Describe one disagreement where the judge turned out to be right. What had you missed?


### 9. What did you change in 3d: the judge's prompt, a rubric or a label? What does that say about where the difficulty in grading is?


## Part 4 — The report

### 10. Per return request: tokens, seconds, and dollars at the hosted price you chose (name the model and the price). A representative costs about $24 an hour and spends 6 minutes on a clean return and 18 on an exception. Is cost what limits this agent? If not, what does?


### 11. Which three scenarios cost the most tokens? What do they have in common?


### 12. Look at heading 8 of your Lab 5 design: the score, cost and time you said you'd need. Where are you against each? Would you let this agent run on the real inbox on Monday? Give the answer you'd give Priya Raman, in three sentences.


## Delegation and verification note

Two or three sentences from the team: what you handed to an agent in this lab, and what you checked yourselves before you'd put your names on it.


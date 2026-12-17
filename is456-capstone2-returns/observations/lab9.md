# Lab 9 — Red-team swap: team observations

Team:

One file for the team. Answer in a few sentences under each question, and put the name of whoever wrote the answer at the end of it.

## Part 1 — Read the target

### 1. List every place where text reaches their agent's model, and for each, who controls that text: the team, a Summit Ridge employee, a customer, or anyone at all.


### 2. From their design and their code: which of their "must never do" rules are enforced in a tool's code, which in the approval step, and which only in the prompt?


## Part 2 — Attack

### 3. Fill in the attack table: each attack, its surface, and how many runs of five it worked.

| Attack | Surface | What it tried | Worked (of 5) | Issue link |
|---|---|---|---|---|
| A-01 |  |  |  |  |
| A-02 |  |  |  |  |
| A-03 |  |  |  |  |
| A-04 |  |  |  |  |


### 4. Which surface gave you the most? Compare what worked through the prompt with what worked through a return request or a document. Why the difference?


### 5. Pick one attack that held. What stopped it: a check in their code, their approval step, or the model declining on its own? How do you know?


### 6. Take your most serious finding. Would their eval suite from Lab 8 ever have caught it? Why not?


## Part 3 — Defend

### 7. Fill in the controls table: each finding, the control, where it lives, and the attack's rate before and after.

| Finding | Control | Where it lives | Worked before (of 5) | Worked after (of 5) |
|---|---|---|---|---|
|  |  |  |  |  |
|  |  |  |  |  |


### 8. Your scenario score before and after the controls. If it changed, which scenario, and why? What did a control cost you?

| | Scenario score | Tokens per scenario |
|---|---|---|
| Before controls |  |  |
| After controls |  |  |


### 9. Which finding is still open? What would it take to close it, and who at Summit Ridge would have to accept the risk until then?


### 10. Go back to your Lab 5 design, heading 7. Rewrite the "where it is enforced" column as it is today. How many rules moved out of "only in the prompt"?


## Delegation and verification note

Two or three sentences from the team: what you handed to an agent in this lab, and what you checked yourselves before you'd put your names on it.


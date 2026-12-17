# Lab 5 — From process to agent spec: team observations

Team:

One file for the team. Answer in a few sentences under each question, and put the name of whoever wrote the answer at the end of it.

## Part 1 — Read the process

### 1. Count the tasks in the model, and count the ones on the path where nothing goes wrong. Where is the rest of the work?


### 2. For the return request you walked through: list the IDs of the steps it passes, in order, and where it ends up. Which decision took you longest, and what did you have to look up?


## Part 2 — Annotate every task

### 3. How many of the 22 tasks did you mark *acts*, *recommends*, *stays out* and *plain code*? Were you surprised by the split?


### 4. Name the task where your team disagreed most, and both positions.


### 5. Find one task that is high volume **and** cheap to get wrong, and one that is low volume **and** expensive to get wrong. Which of the two would you automate first, and why?


## Part 3 — Choose the task and write the design

### 6. Which task did you choose in 3a, and why? Use at least two columns of your annotation sheet in your answer.


### 7. Which of the agent's three actions can be undone, and which can't? What did that change in your design?


### 8. List the items under "What it must never do", and next to each, where it is enforced. How many are enforced only in the prompt?


## Part 4 — Write the tests first

### 9. How many of your 15 scenarios come from the path where nothing goes wrong, and how many from exceptions? Compare that with the share of real return requests that are exceptions (`volumes.md`). Why should a test set not look like real traffic?


### 10. Which scenario was hardest to write the right answer for? What does that tell you about how the agent will do on it?


### 11. Predict your agent's first score out of 15 in Lab 6. Each person writes their own number.


## Delegation and verification note

Two or three sentences from the team: what you handed to an agent in this lab, and what you checked yourselves before you'd put your names on it.


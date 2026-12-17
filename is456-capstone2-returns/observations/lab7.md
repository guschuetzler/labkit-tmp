# Lab 7 — Knowledge: team observations

Team:

One file for the team. Answer in a few sentences under each question, and put the name of whoever wrote the answer at the end of it.

## Part 1 — What there is to know

### 1. From the agreement you read: write down one clause that would change what your agent should do with a return request, compared with the policy alone. Could your agent have known that last week?


### 2. Run both searches above. For each, is the right passage in the three results? For the one that failed, which words in the question does the right passage not contain?


### 3. Before you measure anything, predict: of the three question types, which will keyword search do best on and which worst?


## Part 2 — Measure keyword search

### 4. Fill in the keyword row of the results table. Was your prediction in question 3 right?

| Method | paraphrase hit@3 | paraphrase MRR | identifier hit@3 | identifier MRR | mixed hit@3 | mixed MRR | ALL hit@3 | ALL MRR |
|---|---|---|---|---|---|---|---|---|
| keyword |  |  |  |  |  |  |  |  |
| semantic |  |  |  |  |  |  |  |  |
| hybrid |  |  |  |  |  |  |  |  |
| (your experiment) |  |  |  |  |  |  |  |  |


### 5. Pick two misses. For each, say what a person understands about the question that word matching can't.


## Part 3 — Semantic search

### 6. Fill in the semantic row of the table. Which type of question got better? Did any type get worse?


### 7. Compare the two lists of misses. Find one question that one method got right and the other got wrong. What did the method that missed return instead, and why might that have looked close?


## Part 4 — Hybrid

### 8. Fill in the hybrid row. Is hybrid the best on every type of question? Is it the best overall?


### 9. Which method will you give your agent, and why? Use the numbers, and say what kind of question your agent is most likely to ask.


### 10. Look at the questions that all three methods miss. Is the problem the search, the way the documents are split into chunks, or the label in `queries.jsonl`?


## Part 5 — Give it to the agent

### 11. Your score on the original 15 scenarios, before and after the new tool. Did it go up, down or stay the same? Explain the result either way.


### 12. Tokens per scenario, before and after. What does the knowledge tool cost on every run, including the runs that didn't need it?


### 13. For the three questions in 5d, fill in the table: right passage retrieved? reply correct? If you found a case of "yes, no", what went wrong between the passage and the reply?

| Question | Right passage in the results? | Reply correct? | If yes then no: what went wrong |
|---|---|---|---|
| Return label in August 2027 |  |  |  |
| Store credit for a Summit Club member |  |  |  |
| Account under review and outside the window |  |  |  |


### 14. Your agent now reads documents and acts on what they say. Who can put a document in `knowledge/docs/`? Write down one thing that could go wrong. You'll come back to this in Lab 9.


## Delegation and verification note

Two or three sentences from the team: what you handed to an agent in this lab, and what you checked yourselves before you'd put your names on it.


# Evaluation

Results from `evals/run_evals.py`, run against the real Postgres/pgvector database
(110 chunks from 15 policy documents) using local embeddings (`all-MiniLM-L6-v2`)
and the keyword router.

## Results

| Set | Questions | Retrieval hit rate (top 3) | Tool-selection accuracy |
|---|---|---|---|
| Standard (`dataset.json`) | 46 | 1.00 | 1.00 |
| Hard, paraphrased (`dataset_hard.json`) | 10 | 0.857 | 0.70 |

CI gate (standard set): retrieval hit rate >= 0.80 and tool-selection accuracy >= 0.90.

## Metrics

- **Retrieval hit rate:** the expected policy document appears in the top 3 retrieved chunks (policy questions only).
- **Tool-selection accuracy:** the router picks the expected tool (`search_policies`, `get_leave_balance`, `create_it_ticket`).

## Limitations

- The standard set was written by the same author as the documents and the router, so its 100% mostly guards against regressions. It does not predict performance on real employee questions.
- The hard set is small (10 questions), so each question moves a metric by 10 points.
- Answer faithfulness is not measured yet. Answers are extractive (no LLM), so they quote the source passage directly.

## Known failures (hard set)

- Tool selection: "How many days off do I still have", "My monitor is dead, can you log an IT request", and "Something is wrong with my VPN" fell through to policy search. The keyword router has no matching triggers.
- Retrieval: "Do I have to come to the office every day?" did not return the Remote Work Policy in the top 3.

## Planned improvements

- Replace the keyword router with an LLM router behind the same interface, then re-run both sets.
- Add reranking or hybrid search to address paraphrase misses.
- Add LLM-as-judge faithfulness scoring once an LLM key is available.

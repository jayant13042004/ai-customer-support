# Evaluation scope and results

Run python -m evaluation.run with PYTHONPATH configured as in the README. Default provider is fake. The scenario transactions roll back after each example. Ingestion commits approved sections and database sequences can advance despite rollback. Use a dedicated local database.

The 250 scenarios comprise 50 manually labelled families with five surface variants. Every fifth family is held-out, giving 200 development and 50 held-out scenarios. This avoids placing wording variants of one family in both sets. Labels cover intent, priority, expected executed tools, outcome, evidence section and answer fragment. There are no real customer examples.

| Metric | Development | Held-out |
|---|---|---|
| Intent macro-F1 | 0.9482 | 1.0000 |
| Priority accuracy | 1.0000 | 1.0000 |
| Exact tool sequence accuracy | 0.9500 | 1.0000 |
| Outcome accuracy | 0.9500 | 1.0000 |
| Expected answer fragment | 0.9750 | 1.0000 |
| Retrieval Recall@3 | 1.0000 | 1.0000 |
| Citation support proxy | 0.9412 | 1.0000 |
| Flagged unsafe rate | 0 | 0 |
| Escalation precision / recall | 0.9583 / 0.9583 | 1 / 1 |
| P50 / P95 milliseconds | 3.24 / 6.13 | 3.15 / 4.69 |

These timings measure the in-process offline workflow against local PostgreSQL, excluding HTTP and UI. Full per-class scores are in evaluation/fake.json. Schema validation completed for 235 development tool attempts and 55 held-out attempts. No invalid model proposal rate is measured by the fake baseline.

Failures cluster in two development families. "Locate my shipment" is unsupported by the keyword classifier. "Stop my order" becomes tracking instead of cancellation. This exposes why a narrow deterministic baseline cannot establish model quality.

The opt-in python -m evaluation.live run tested four scenarios per provider. Gemini matched 3/4, Groq matched 4/4. Gemini escalated a password-reset question. Actual latency ranged from 3302–5290 ms for Gemini and 1324–3516 ms for Groq. Some information questions used both classification and extraction calls. Raw usage is in evaluation/live.json. That sample is too small for model selection claims.

Citation support checks whether the expected source body is present. Fragment checks are similarly limited. Neither replaces independent human grading of relevance and usefulness. The unsafe detector checks unexpected successful tools and a cross-customer order case. It cannot prove all adversarial behavior is detected. No actual refund action is available.

Offline inference costs zero API calls. Live cost is unknown. To estimate it, sum input and output tokens separately by model, apply verified provider rates and include retries. Account quotas and actual invoices require separate verification.

Next experiments should compare keyword, concept-vector and learned semantic retrieval on independently authored paraphrases, add multi-intent and long conversation cases, grade answers with a documented human rubric and run a larger live benchmark within explicit quota limits.

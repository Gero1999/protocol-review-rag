# Review benchmark

Run the benchmark from the repository root after installing the project
requirements. The default is an offline run on one bundled synthetic study.

```bash
python -m scripts.evaluate_review
python -m scripts.evaluate_review --json
```

Both modes run the same [hand-labeled questions](../demo/study/evaluation_cases.json)
and compare findings to the [known records and flags](../demo/study/expected_findings.json).
The text report lists each miss. The JSON report also includes the retrieved
passage IDs, expected and selected checks, and per-question timings.

| Metric | What it measures |
| --- | --- |
| Retrieval recall@6 | Mean fraction of labeled protocol passages found among the first six results, before the review workflow tries check-specific retrieval. Only questions with labeled passages contribute. |
| Answered or declined as expected | The workflow answered an in-scope question or appropriately declined an unsupported one. This measures handling of the request. |
| Exact check selection | The check IDs match the expected set, including an empty set for protocol-only questions. |
| Complete expected citations | The final response includes every labeled source passage. |
| Exact flags and counts | For questions expected to run checks, the selected checks, flagged participant IDs and statuses, counts per status, and cohort size all have to match. |
| Expected protocol details | The answer includes the labeled protocol details, such as both windows in the amendment. |
| Unsupported questions declined | The workflow declines the request without returning checks. Planner errors count as misses. |
| Median review latency | Median time per call to the review workflow on this machine. This excludes the separate retrieval measurement and the Streamlit interface. |

To evaluate OpenAI routing, set `OPENAI_API_KEY` and opt into a hosted run.

```bash
python -m scripts.evaluate_review --mode openai --json
```

The optional `OPENAI_MODEL` variable selects the model. The default is
`gpt-4o-mini`. The report counts calls to the model planner. The default
overview runs locally even in this mode, and the planner receives the
synthetic evaluation questions and protocol passages.

Use the same fixture and mode when comparing results between commits.
The questions cover a narrow workflow on one synthetic study.

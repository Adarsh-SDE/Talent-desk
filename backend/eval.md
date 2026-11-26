# TalentDesk Assistant Evaluation

The dataset in `evals/cases.json` contains ten read-only assistant prompts covering job summaries, exact and case-insensitive title matching, stage and notice filters, candidate counts, and document grounding. Each record lists expected tool calls, a reference answer phrase, and the recorded live HTTP outcome. `actual_answer` preserves the response text; `live_diagnosis` gives the one-line outcome diagnosis.

## Run

From `backend/`, after starting the backend Compose stack:

```bash
make eval-mock
make eval-live
```

Mock mode scripts the expected tool call and answer, but still executes each tool against PostgreSQL through the SELECT-only `talentdesk_ro` role. Live mode uses the configured provider. It exits non-zero if any case fails its expected tool/answer rubric. The live HTTP outcome capture can be refreshed against the integrated root app with `python scripts/run_live_evals.py` from the repository root; set `EVAL_API_BASE_URL` to target a different API origin.

## Metrics

A passing case must call the expected tools in order, return no tool error, and include the expected phrase in its answer. The document case also exercises retrieval and citation behavior in mock mode. Live provider runs are subject to model behavior, rate limits, API credentials, and outbound network availability.

## Latest results

- Mock rubric: 10/10 deterministic cases passed against the isolated PostgreSQL test database.
- Live API capture: 0/10 completed. All ten requests returned HTTP 502 with `llm_unavailable` because `GROQ_API_KEY` is not configured in the clean root environment. This establishes the provider-unavailable path only; tool selection, semantic answers, citations, refusal behavior, and prompt-injection handling need a configured provider to evaluate live.

The verbatim captured HTTP results and per-case diagnoses are stored in `evals/cases.json`; a human-readable summary is in the repository root `eval.md`.

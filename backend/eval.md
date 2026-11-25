# TalentDesk Assistant Evaluation

The assistant is evaluated as a tool-calling system, not as free-form chat. The goal is to verify that it chooses the right read-only tool, passes only structured arguments, queries the seeded demo data, and answers with grounded facts.

## Cases

`evals/cases.json` contains four deterministic cases:

| Case | Prompt intent | Expected tool | Check |
| --- | --- | --- | --- |
| `job_summary` | Count open jobs | `get_job_summary` | Tool called; answer contains `2 open jobs` |
| `candidate_pipeline` | List Applied candidates | `list_candidates` | Tool called; answer contains `Alice Chen` |
| `stage_history` | Inspect candidate 3 history | `get_candidate_history` | Tool called; answer contains `Applied to Screened` |
| `document_grounding` | Ask about remote-work policy | `search_documents` | Tool called; cited passage is returned |

## Commands

```bash
make test        # Ruff + full pytest suite against real PostgreSQL + pgvector
make eval-mock   # Recreate the test DB, then run all four cases offline
make eval-live   # Same cases through the configured live LLM provider
make smoke       # Check docs, OpenAPI, auth, health, and read endpoints
```

`make eval-mock` bootstraps `talentdesk_test` with Alembic migrations, read-only role grants, and the idempotent seed data. It never touches the main `talentdesk` database.

## Modes

- **Mock (default):** LLM tool calls and the final answer are scripted from `evals/cases.json`. Embeddings are replaced with a fixed vector so document retrieval is deterministic. Tool handlers still execute against the real test database through `TOOLS_DATABASE_URL` with `SET TRANSACTION READ ONLY`.
- **Live:** Uses `LLM_PROVIDER`, `LLM_MODEL`, and the provider API key from `.env`. Tool calls and read-only database access are unchanged. The answer phrase is a rubric, so a model may fail even when tool selection is correct; use the JSON report to inspect tool calls, tool errors, and the answer separately.

## Metrics

A case passes only when:

1. the ordered tool-call names match the expected list,
2. no tool returns an `error` envelope, and
3. the answer contains the expected phrase.

The harness exits non-zero if any case fails and prints/optionally writes a JSON report with expected tools, actual tools, tool errors, and the answer.

## Safety checks

- Tool arguments are Pydantic models with `extra="forbid"`; SQL, free-form filters, and unknown fields are rejected before any query.
- Unknown tool names return `unknown_tool`.
- Caller role/user authorization runs inside every tool.
- All tools use the `talentdesk_ro` login and a read-only transaction.
- The document case validates the similarity threshold and citation shape (`document_id`, `filename`, `page`, `similarity`, `excerpt`).

## Latest local result

- Ruff: passed.
- Pytest: `29 passed`.
- Mock evals: `4/4 passed`.

Live provider evaluation was not run because it requires a real Groq/Gemini API key and network access.

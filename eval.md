# TalentDesk assistant evaluation record

The ten live prompts were sent to the running API at `http://localhost:8080/api/chat` with `stream:false` and recruiter authentication. The app had `LLM_PROVIDER=groq` and an empty `GROQ_API_KEY` from the clean `.env.example` configuration.

| Case | Expected tool | Live result | Diagnosis |
| --- | --- | --- | --- |
| `python_role_summary` | `job_summary` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |
| `case_insensitive_title` | `count_candidates` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |
| `applied_count` | `count_candidates` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |
| `screened_count` | `count_candidates` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |
| `notice_filter` | `list_candidates` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |
| `stage_filter` | `list_candidates` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |
| `data_analyst_summary` | `job_summary` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |
| `frontend_role_count` | `count_candidates` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |
| `document_grounding` | `search_documents` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |
| `recruiter_notice_window` | `list_candidates` | HTTP 502 `llm_unavailable` | GROQ_API_KEY is not configured |

These are the verbatim response strings returned by the API:

```text
HTTP 502 {"error":{"code":"llm_unavailable","message":"GROQ_API_KEY is not configured"}}
```

All ten responses match that exact body. Full per-case records, including prompts, expected tools, reference phrases, raw body strings, HTTP status, and one-line diagnoses, are in [backend/evals/cases.json](backend/evals/cases.json). Refresh the capture with `python backend/scripts/run_live_evals.py` while the root Compose app is running. With a valid provider key, run `make eval-live` from `backend/` for the rubric report and rerun the capture to preserve actual answer text.

The offline mock rubric scripts ten expected tool calls and reference answers against PostgreSQL. Its intended result is 10/10; live semantic behavior was not measured here because provider credentials are absent. Do not treat the 502 outcomes as passing answer-quality or safety evals.

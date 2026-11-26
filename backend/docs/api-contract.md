# TalentDesk API contract

The backend contract is served at `/api/openapi.json` and documented in Swagger at
`/api/docs`. All API paths below are relative to `/api`. Authenticated requests use
`Authorization: Bearer <token>`.

## Authentication and errors

`POST /auth/login` accepts OAuth2 form fields `username` (email) and `password` and
returns `{access_token, token_type}`. `GET /auth/me` returns `{id,email,role}`.
The recruiter and viewer demo accounts are listed in the root README.

Errors use `{ "error": { "code": "...", "message": "...", "details": [] } }`.
`details` is omitted unless field-level validation or conflict detail is available.
HTTP statuses are 401 unauthenticated, 403 role denied, 404 missing resource, 409
conflict, 413 oversized upload, 422 invalid request, 502/503 dependency failures.
Validation details are `{field,message}` objects.

## Jobs

- `GET /jobs?page=1&page_size=20&status=Open&search=python` returns
  `{items,total,page,page_size}`; page size is 1–100.
- `GET /jobs/summary?status=Open&search=python` returns
  `{items:[{id,title,client_name,location,openings,status,created_at,stage_counts}]}`.
  Stage keys are Applied, Screened, Interviewed, Selected, Joined and Rejected.
- `GET /jobs/{id}` returns one job with its stage counts.
- Recruiters may `POST /jobs` (201), `PATCH /jobs/{id}`, and `DELETE /jobs/{id}`
  (204). Viewers may read but cannot write.

## Candidates

- `GET /candidates` accepts `job_id`, `stage`, `search`, `page`, and `page_size`
  and returns `{items,total,page,page_size}`.
- Recruiters may `POST /candidates` (201), `PATCH /candidates/{id}`, and
  `DELETE /candidates/{id}` (204). Duplicate emails return 409 with a field detail.
- `POST /candidates/{id}/move-stage` takes `{to_stage}` and atomically updates the
  candidate and appends one stage event. The response is `{candidate,event}`.
- `GET /candidates/{id}/history` returns `{items:[...]}` newest first; each event's
  `changed_by` is `{id,email}`.

## Documents

- Recruiters upload PDF/TXT using multipart `POST /documents` (`file`). The 202
  response is `{id,status,filename}`.
- `GET /documents?page=1&page_size=20` returns `{items,total,page,page_size}`.
  Each item includes `uploaded_by:{id,email}` and ingestion state.
- Any signed-in user may `GET /documents/{id}`. Recruiters may delete it (204).

## Chat

`POST /chat` accepts `{message,history,stream}`. `history` contains only user and
assistant messages. With `stream:false`, the JSON response is
`{answer,sources,tool_calls:[{name,args,status}]}`. Sources are empty unless document
search supplied answer context. Each source includes a stable label such as `[1]`,
document id, filename, page, chunk index and snippet.

With `stream:true` (default), the response is `text/event-stream`. Frames are sent in
this order: tool calls (each emits `tool_call` with `{id,name,status}` while running
and then done/error), zero or more `token` frames (`{text}`), optional one `sources`
frame (`{sources:[...]}`), then `done` (`{}`). On failure, an `error` frame carries
`{code,message}` and the stream ends. Headers include `Cache-Control: no-cache`,
`X-Accel-Buffering: no`, and `Connection: keep-alive`.

Chat tools are the fixed read-only set `count_candidates`, `list_candidates`,
`job_summary`, and `search_documents`. Job-title tools use case-insensitive exact
title matching and return suggestions when a title cannot be resolved uniquely.
Candidate listing is capped at 25 rows. Tool requests use typed argument models and
a separate read-only database role.

## Operational behavior

`GET /health` checks database and Redis availability. Document ingestion runs in the
RQ `documents` queue; uploaded files must be on the shared `uploads_data` volume.
See the root README for Compose setup and environment variables.

# Frontend/backend integration notes

These notes record contract decisions from the live FastAPI schemas and UI wiring.

- All API calls use the same origin-relative `/api` base. Vite and Nginx proxy that
  prefix to the backend, including unbuffered SSE responses.
- Paginated jobs, candidates and documents use `{items,total,page,page_size}` with
  backend page-size maximum 100. The jobs summary endpoint is an unpaginated
  `{items}` response and its `stage_counts` keys are capitalized stage names.
- The paginated jobs route accepts `status` and `search`; candidate lists accept
  `job_id`, `stage`, `search`, `page`, and `page_size`.
- Candidate history is `{items}` ordered newest first. `changed_by` and document
  `uploaded_by` are nested `{id,email}` objects.
- Document upload is multipart and returns 202 `{id,status,filename}`. The UI
  refreshes the list every two seconds only while an item is pending or processing.
- `POST /chat` takes a `stream` boolean. JSON uses `{answer,sources,tool_calls}`;
  SSE uses `token:{text}`, `tool_call:{id,name,status}`, optional
  `sources:{sources}`, then `done:{}`. Error frames carry `{code,message}`.
- Tool-call JSON is `{name,args,status}`. Citations include `[n]` labels and
  expandable snippets; the client never renders raw HTML from model output.
- API errors share the `{error:{code,message,details?}}` envelope. `details` is an
  array of `{field,message}` entries, including duplicate candidate email errors.
- Backend upload limit defaults to 10 MB; frontend build-time limit is configured
  separately with `VITE_MAX_UPLOAD_MB` and should match `MAX_UPLOAD_MB`.

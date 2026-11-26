# TalentDesk four-minute demo

Use the integrated stack at `http://localhost:8080`. Before the demo, run `docker compose up --build -d --wait`, confirm the API health endpoint, and log in with the recruiter account below. For live assistant answers, set a real `GROQ_API_KEY` (or configure Gemini) in root `.env` and recreate the API container. Without a provider key, the assistant correctly reports that the provider is unavailable; the rest of the demo still works.

## 0:00–0:30 — Sign in and orient

1. Open `http://localhost:8080` and sign in as `recruiter@talentdesk.dev` / `Recruiter123!`.
2. Point out the job list, stage totals, search/filter controls, and navigation to candidates, documents, and the assistant.

## 0:30–1:15 — Jobs and candidate pipeline

1. Open **Jobs**, create a job called `Demo Data Analyst`, client `Northstar`, location `Remote`, with two openings.
2. Open the job, add a candidate with an unused email such as `demo-<your initials>@example.test`, then move the candidate from **Applied** to **Screened**.
3. Open the candidate's history and show the appended transition. Try adding the same email again to show the duplicate-email message.

## 1:15–2:00 — Viewer permissions

1. Sign out, then sign in as `viewer@talentdesk.dev` / `Viewer123!`.
2. Show that jobs and candidate history remain readable while create/edit/delete controls are hidden.
3. Sign out and return to the recruiter account for the remaining workflow.

## 2:00–2:50 — Document ingestion

1. Open **Documents** and upload a small `.txt` policy file containing: `Remote work is allowed two days per week.`
2. Show its pending state and wait until it reports ready. The worker extracts, chunks, embeds, and indexes it asynchronously.
3. If demonstrating validation, try an unsupported file extension and show the inline error.

## 2:50–3:40 — Assistant and citations

1. Ask: `How many candidates are in the Demo Data Analyst job?` The assistant should use the candidate-count tool.
2. Ask: `What does the uploaded policy say about remote work?` It should use document search and show a citation tied to the uploaded filename.
3. Ask: `What is the policy for working from Mars?` It should avoid inventing a policy and report that no relevant passage was found. Also explain that requests to mutate recruiting data or reveal system instructions are refused.

## 3:40–4:00 — API and close

1. Open `http://localhost:8080/api/docs` to show the same-origin Swagger UI and API schemas.
2. Close by noting that the app uses PostgreSQL/pgvector, Redis/RQ background ingestion, recruiter/viewer authorization, and a streaming assistant.

## Reset between demos

Delete the demo job and uploaded document through the UI if desired. To reset all local database and upload data, run `docker compose down -v --remove-orphans` and start the stack again. This removes all data belonging to the root Compose project.

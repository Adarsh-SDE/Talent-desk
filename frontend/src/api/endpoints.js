import {
  apiFetch,
  deleteJson,
  getJson,
  patchJson,
  postFile,
  postJson,
  postForm,
} from "@/api/client";

/** Exchanges an email and password for an access token. */
export function login(email, password) {
  return postForm("/auth/login", { username: email, password, scope: "" });
}

/** Loads the signed-in user profile. */
export function getMe() {
  return getJson("/auth/me");
}

/** Lists jobs using the paginated backend endpoint. */
export function listJobs(params = {}) {
  return getJson("/jobs", params);
}

/** Loads job summaries with candidate counts by stage. */
export function getJobsSummary(params = {}) {
  return getJson("/jobs/summary", params);
}

/** Loads a single job. */
export function getJob(jobId) {
  return getJson(`/jobs/${jobId}`);
}

/** Creates a job. */
export function createJob(payload) {
  return postJson("/jobs", payload);
}

/** Updates a job. */
export function updateJob(jobId, payload) {
  return patchJson(`/jobs/${jobId}`, payload);
}

/** Deletes a job. */
export function deleteJob(jobId) {
  return deleteJson(`/jobs/${jobId}`);
}

/** Lists candidates for a job with filters and pagination. */
export function listCandidates(params = {}) {
  return getJson("/candidates", params);
}

/** Loads a single candidate. */
export function getCandidate(candidateId) {
  return getJson(`/candidates/${candidateId}`);
}

/** Creates a candidate. */
export function createCandidate(payload) {
  return postJson("/candidates", payload);
}

/** Updates candidate details. */
export function updateCandidate(candidateId, payload) {
  return patchJson(`/candidates/${candidateId}`, payload);
}

/** Deletes a candidate. */
export function deleteCandidate(candidateId) {
  return deleteJson(`/candidates/${candidateId}`);
}

/** Moves a candidate to another pipeline stage. */
export function moveStage(candidateId, to_stage) {
  return postJson(`/candidates/${candidateId}/move-stage`, { to_stage });
}

/** Loads a candidate's stage history. */
export function getHistory(candidateId) {
  return getJson(`/candidates/${candidateId}/history`);
}

/** Lists uploaded documents. */
export function listDocuments(params = {}) {
  return getJson("/documents", params);
}

/** Loads a document and its ingestion state. */
export function getDocument(documentId) {
  return getJson(`/documents/${documentId}`);
}

/** Uploads a PDF or text document. */
export function uploadDocument(file) {
  const form = new FormData();
  form.set("file", file);
  return postFile("/documents", form);
}

/** Deletes a document. */
export function deleteDocument(documentId) {
  return deleteJson(`/documents/${documentId}`);
}

/** Sends a chat message and returns the raw response when streaming. */
export function sendChat(
  message,
  history = [],
  { stream = false, signal } = {},
) {
  const payload = { message, history, stream };
  if (stream)
    return apiFetch("/chat", { method: "POST", body: payload, signal });
  return postJson("/chat", payload);
}

import { getAccessToken, handleUnauthorized } from "@/api/auth-store";
import { toApiError } from "@/api/errors";

const API_BASE = "/api";

function makeUrl(path, query) {
  const normalized = path.startsWith("/api/")
    ? path.slice(4)
    : path.startsWith("/")
      ? path
      : `/${path}`;
  const url = new URL(`${API_BASE}${normalized}`, window.location.origin);
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== null && value !== "") {
      url.searchParams.set(key, String(value));
    }
  }
  return url;
}

/** Sends one request to the backend and returns its raw response. */
export async function apiFetch(path, options = {}) {
  const headers = new Headers(options.headers);
  const token = getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let body = options.body;
  if (
    body !== undefined &&
    !(body instanceof FormData) &&
    !(body instanceof URLSearchParams) &&
    typeof body !== "string"
  ) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(body);
  }

  const response = await fetch(makeUrl(path, options.query), {
    ...options,
    headers,
    body,
  });
  if (response.status === 401 && token) handleUnauthorized();
  return response;
}

/** Parses a successful JSON response or throws a normalized ApiError. */
export async function requestJson(path, options = {}) {
  const response = await apiFetch(path, options);
  const payload =
    response.status === 204
      ? undefined
      : await response.json().catch(() => null);
  if (!response.ok) throw await toApiError(response, payload);
  return payload;
}

/** Sends a JSON GET request. */
export function getJson(path, query) {
  return requestJson(path, { method: "GET", query });
}

/** Sends a JSON POST request. */
export function postJson(path, body) {
  return requestJson(path, { method: "POST", body });
}

/** Sends a JSON PATCH request. */
export function patchJson(path, body) {
  return requestJson(path, { method: "PATCH", body });
}

/** Sends a DELETE request. */
export function deleteJson(path) {
  return requestJson(path, { method: "DELETE" });
}

/** Sends URL-encoded form data for OAuth2 password login. */
export function postForm(path, values) {
  return requestJson(path, {
    method: "POST",
    body: new URLSearchParams(values),
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
}

/** Sends a multipart form without setting its boundary manually. */
export function postFile(path, formData) {
  return requestJson(path, { method: "POST", body: formData });
}

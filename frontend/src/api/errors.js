/** A normalized HTTP error returned by the TalentDesk API. */
export class ApiError extends Error {
  /**
   * @param {number} status
   * @param {string} code
   * @param {string} message
   * @param {unknown} [details]
   */
  constructor(status, code, message, details) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

/** Converts an unsuccessful HTTP response into the shared ApiError shape. */
export async function toApiError(response, payload) {
  let body = payload;
  if (body === undefined) {
    try {
      body = await response.clone().json();
    } catch {
      body = null;
    }
  }
  const error = body?.error ?? {};
  return new ApiError(
    response.status,
    error.code ?? "request_failed",
    error.message ?? response.statusText ?? "Request failed",
    error.details,
  );
}

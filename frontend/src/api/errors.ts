export type ApiError = {
  status: number;
  code: string;
  message: string;
  details?: unknown;
};

type ErrorPayload = {
  error?: { code?: string; message?: string; details?: unknown };
};

export async function toApiError(
  response: Response,
  responseBody?: unknown,
): Promise<ApiError> {
  let payload = asErrorPayload(responseBody);
  if (!payload) {
    try {
      payload = asErrorPayload(await response.clone().json());
    } catch {
      // Use the generic error text when the server response is not JSON.
    }
  }
  const parsedPayload = payload ?? {};
  return {
    status: response.status,
    code: parsedPayload.error?.code ?? "request_failed",
    message:
      parsedPayload.error?.message ?? response.statusText ?? "Request failed",
    ...(parsedPayload.error?.details === undefined
      ? {}
      : { details: parsedPayload.error.details }),
  };
}

function asErrorPayload(value: unknown): ErrorPayload | undefined {
  if (typeof value !== "object" || value === null || !("error" in value)) {
    return undefined;
  }
  const error = value.error;
  return typeof error === "object" && error !== null
    ? (value as ErrorPayload)
    : undefined;
}

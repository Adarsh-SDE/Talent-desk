import { TOKEN_KEY } from "@/lib/constants";

/** @typedef {() => void} UnauthorizedHandler */

export { TOKEN_KEY };

let accessToken = null;
let unauthorizedHandler = null;
let handledUnauthorized = false;

/** Returns the current in-memory bearer token. */
export function getAccessToken() {
  return accessToken;
}

/** Stores the in-memory token and resets the expired-session guard. */
export function setAccessToken(token) {
  accessToken = token;
  handledUnauthorized = false;
}

/** Registers the single session-expiry callback. */
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

/** Clears expired authentication once for concurrent 401 responses. */
export function handleUnauthorized() {
  if (handledUnauthorized) return;
  handledUnauthorized = true;
  unauthorizedHandler?.();
}

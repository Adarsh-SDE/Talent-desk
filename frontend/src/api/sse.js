/** Parses complete SSE frames and returns the unconsumed tail. */
export function parseSseFrames(buffer) {
  const normalized = buffer.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  const boundary = normalized.lastIndexOf("\n\n");
  if (boundary < 0) return { events: [], remainder: normalized };

  const complete = normalized.slice(0, boundary);
  const remainder = normalized.slice(boundary + 2);
  const events = complete.split("\n\n").flatMap(parseFrame);
  return { events, remainder };
}

function parseFrame(frame) {
  let event = "message";
  const data = [];
  for (const line of frame.split("\n")) {
    if (!line || line.startsWith(":")) continue;
    const colon = line.indexOf(":");
    const field = colon < 0 ? line : line.slice(0, colon);
    let value = colon < 0 ? "" : line.slice(colon + 1);
    if (value.startsWith(" ")) value = value.slice(1);
    if (field === "event") event = value;
    if (field === "data") data.push(value);
  }
  if (!data.length) return [];
  const text = data.join("\n");
  try {
    return [{ event, data: JSON.parse(text), malformed: false }];
  } catch {
    return [{ event, data: text, malformed: true }];
  }
}

/** Reads a streaming response and forwards parsed events to a callback. */
export async function readSseStream(response, onEvent) {
  if (!response.body) throw new Error("The server did not return a stream.");
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let remainder = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      remainder += decoder.decode(value, { stream: true });
      const parsed = parseSseFrames(remainder);
      remainder = parsed.remainder;
      for (const event of parsed.events) onEvent(event);
    }
    remainder += decoder.decode();
    const final = parseSseFrames(`${remainder}\n\n`);
    for (const event of final.events) onEvent(event);
  } finally {
    reader.releaseLock();
  }
}

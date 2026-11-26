import { describe, expect, it, vi } from "vitest";
import { parseSseFrames, readSseStream } from "@/api/sse";

describe("SSE parsing", () => {
  it("keeps incomplete frames and parses complete ones", () => {
    const first = parseSseFrames('event: token\ndata: {"text":"Hello"}\n');
    expect(first.events).toEqual([]);
    const second = parseSseFrames(`${first.remainder}\n`);
    expect(second.events).toEqual([
      { event: "token", data: { text: "Hello" }, malformed: false },
    ]);
  });

  it("supports multiline data, comments and malformed payloads", () => {
    const parsed = parseSseFrames(
      ': keepalive\nevent: sources\ndata: {"sources":\ndata: []}\n\nevent: error\ndata: nope\n\n',
    );
    expect(parsed.events[0]).toEqual({
      event: "sources",
      data: { sources: [] },
      malformed: false,
    });
    expect(parsed.events[1]).toEqual({
      event: "error",
      data: "nope",
      malformed: true,
    });
  });

  it("reads token, tool, source and done events across arbitrary byte chunks", async () => {
    const text =
      'event: token\ndata: {"text":"Hi"}\n\nevent: tool_call\ndata: {"id":"1","name":"job_summary","status":"done"}\n\nevent: done\ndata: {}\n\n';
    const bytes = new TextEncoder().encode(text);
    const response = new Response(
      new ReadableStream({
        start(controller) {
          controller.enqueue(bytes.slice(0, 13));
          controller.enqueue(bytes.slice(13, 45));
          controller.enqueue(bytes.slice(45));
          controller.close();
        },
      }),
    );
    const onEvent = vi.fn();
    await readSseStream(response, onEvent);
    expect(onEvent.mock.calls.map(([event]) => event.event)).toEqual([
      "token",
      "tool_call",
      "done",
    ]);
    expect(onEvent.mock.calls[0][0].data.text).toBe("Hi");
  });
});

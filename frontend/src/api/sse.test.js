import { describe, expect, it, vi } from "vitest";
import { parseSseFrames, readSseStream } from "@/api/sse";
import toolQuestion from "@/test/fixtures/tool-question.sse?raw";
import documentQuestion from "@/test/fixtures/document-question.sse?raw";
import unknownFact from "@/test/fixtures/unknown-fact.sse?raw";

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

  it.each([toolQuestion, documentQuestion, unknownFact])(
    "parses captured provider-error frame and handles a split inside data",
    async (fixture) => {
      const parsed = parseSseFrames(fixture);
      expect(parsed.events).toEqual([
        {
          event: "error",
          data: {
            code: "llm_unavailable",
            message: "GROQ_API_KEY is not configured",
          },
          malformed: false,
        },
      ]);

      const bytes = new TextEncoder().encode(fixture);
      const split = fixture.indexOf("GROQ_API_KEY") + 5;
      const response = new Response(
        new ReadableStream({
          start(controller) {
            controller.enqueue(bytes.slice(0, split));
            controller.enqueue(bytes.slice(split));
            controller.close();
          },
        }),
      );
      const onEvent = vi.fn();
      await readSseStream(response, onEvent);
      expect(onEvent.mock.calls.map(([event]) => event.event)).toEqual([
        "error",
      ]);
      expect(onEvent.mock.calls[0][0].data.code).toBe("llm_unavailable");
    },
  );
});

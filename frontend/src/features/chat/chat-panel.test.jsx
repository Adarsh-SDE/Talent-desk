import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { sendChat } from "@/api/endpoints";
import { ChatPanel } from "@/features/chat/chat-panel";

vi.mock("@/api/endpoints", () => ({ sendChat: vi.fn() }));

const completeStream = new Response(
  [
    'event: tool_call\ndata: {"id":"t1","name":"job_summary","status":"running"}\n\n',
    'event: tool_call\ndata: {"id":"t1","name":"job_summary","status":"done"}\n\n',
    'event: token\ndata: {"text":"Five candidates."}\n\n',
    'event: sources\ndata: {"sources":[{"label":"[1]","document_id":2,"filename":"policy.txt","page":1,"chunk_index":0,"snippet":"Relevant passage"}]}\n\n',
    "event: done\ndata: {}\n\n",
  ].join(""),
  { headers: { "Content-Type": "text/event-stream" } },
);

describe("assistant chat panel", () => {
  beforeEach(() => vi.clearAllMocks());

  it("renders streamed text, tool states and expandable citations", async () => {
    sendChat.mockResolvedValue(completeStream.clone());
    render(<ChatPanel />);
    fireEvent.click(screen.getByRole("button", { name: /assistant/i }));
    fireEvent.change(screen.getByLabelText("Message the hiring assistant"), {
      target: { value: "Summarize the pipeline" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Send message" }));
    expect(await screen.findByText("Five candidates.")).toBeInTheDocument();
    expect(screen.getByText("job_summary · done")).toBeInTheDocument();
    fireEvent.click(screen.getByText("[1] policy.txt · p. 1"));
    expect(await screen.findByText("Relevant passage")).toBeInTheDocument();
  });

  it("offers retry after an API error and retries the last question", async () => {
    sendChat
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            error: {
              code: "llm_unavailable",
              message: "Assistant unavailable",
            },
          }),
          { status: 502, headers: { "Content-Type": "application/json" } },
        ),
      )
      .mockResolvedValueOnce(completeStream.clone());
    render(<ChatPanel />);
    fireEvent.click(screen.getByRole("button", { name: /assistant/i }));
    fireEvent.change(screen.getByLabelText("Message the hiring assistant"), {
      target: { value: "How many candidates?" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Send message" }));
    expect(
      await screen.findByText("Assistant unavailable"),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    await waitFor(() => expect(sendChat).toHaveBeenCalledTimes(2));
    expect(await screen.findByText("Five candidates.")).toBeInTheDocument();
  });

  it("aborts the current request when the user stops a response", async () => {
    let requestSignal;
    sendChat.mockImplementation((_message, _history, { signal }) => {
      requestSignal = signal;
      return new Promise((resolve, reject) =>
        signal.addEventListener("abort", () => {
          const error = new Error("Aborted");
          error.name = "AbortError";
          reject(error);
        }),
      );
    });
    render(<ChatPanel />);
    fireEvent.click(screen.getByRole("button", { name: /assistant/i }));
    fireEvent.change(screen.getByLabelText("Message the hiring assistant"), {
      target: { value: "Tell me about roles" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Send message" }));
    await waitFor(() => expect(sendChat).toHaveBeenCalled());
    fireEvent.click(screen.getByRole("button", { name: "Stop response" }));
    expect(requestSignal.aborted).toBe(true);
  });
});

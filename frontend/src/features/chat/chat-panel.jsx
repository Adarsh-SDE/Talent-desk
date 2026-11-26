import { useEffect, useRef, useState } from "react";
import { Bot, ChevronDown, Plus, Send, Square, Sparkles } from "lucide-react";
import { ApiError, toApiError } from "@/api/errors";
import { readSseStream } from "@/api/sse";
import { sendChat } from "@/api/endpoints";
import { Button } from "@/components/ui/button";

const SUGGESTIONS = [
  "How many candidates are in each stage?",
  "Summarize the Python Developer role",
  "Find the remote work policy",
];

export function ChatPanel() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [, setToolStates] = useState({});
  const [streamError, setStreamError] = useState("");
  const controller = useRef(null);
  const bottom = useRef(null);
  useEffect(() => {
    bottom.current?.scrollIntoView?.({ behavior: "smooth", block: "end" });
  }, [messages, open]);
  useEffect(() => () => controller.current?.abort(), []);

  async function submit(text = draft, historyOverride, retrying = false) {
    const question = text.trim();
    if (!question || busy) return;
    const previous =
      historyOverride ??
      messages.map(({ role, content }) => ({ role, content }));
    if (retrying)
      setMessages([
        ...previous,
        { role: "user", content: question },
        { role: "assistant", content: "", sources: [], tools: [] },
      ]);
    else
      setMessages((current) => [
        ...current,
        { role: "user", content: question },
        { role: "assistant", content: "", sources: [], tools: [] },
      ]);
    setDraft("");
    setBusy(true);
    setStreamError("");
    setToolStates({});
    const aborter = new AbortController();
    controller.current = aborter;
    try {
      const response = await sendChat(question, previous, {
        stream: true,
        signal: aborter.signal,
      });
      if (!response.ok) throw await toApiError(response);
      await readSseStream(response, ({ event, data, malformed }) => {
        if (malformed) {
          setStreamError(
            "The assistant returned a malformed response. Please retry.",
          );
          return;
        }
        if (event === "token")
          setMessages((current) =>
            updateLastAssistant(current, (message) => ({
              ...message,
              content: message.content + (data?.text ?? ""),
            })),
          );
        if (event === "tool_call") {
          setToolStates((current) => ({
            ...current,
            [data?.id ?? data?.name]: data,
          }));
          setMessages((current) =>
            updateLastAssistant(current, (message) => ({
              ...message,
              tools: mergeTool(message.tools, data),
            })),
          );
        }
        if (event === "sources")
          setMessages((current) =>
            updateLastAssistant(current, (message) => ({
              ...message,
              sources: data?.sources ?? [],
            })),
          );
        if (event === "error")
          setStreamError(data?.message ?? "The assistant could not answer.");
      });
    } catch (error) {
      if (error?.name !== "AbortError")
        setStreamError(
          error instanceof ApiError
            ? error.message
            : error.message || "The assistant could not answer.",
        );
    } finally {
      setBusy(false);
      controller.current = null;
    }
  }
  function stop() {
    controller.current?.abort();
    setBusy(false);
  }
  function retry() {
    const userIndex = [...messages]
      .map((message) => message.role)
      .lastIndexOf("user");
    if (userIndex < 0) return;
    const lastQuestion = messages[userIndex].content;
    const previous = messages
      .slice(0, userIndex)
      .map(({ role, content }) => ({ role, content }));
    submit(lastQuestion, previous, true);
  }
  function newChat() {
    stop();
    setMessages([]);
    setStreamError("");
    setToolStates({});
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        aria-controls="assistant-panel"
        className="fixed right-5 bottom-5 z-30 inline-flex h-12 items-center gap-2 rounded-full bg-[#1f604a] px-5 text-sm font-semibold text-white shadow-xl hover:bg-[#174c3a]"
      >
        <Sparkles size={17} /> Assistant
      </button>
      {open && (
        <aside
          id="assistant-panel"
          aria-label="TalentDesk assistant"
          className="fixed inset-x-0 bottom-0 z-40 flex h-[min(760px,92svh)] flex-col border border-stone-200 bg-[#fbfcfa] shadow-2xl sm:inset-x-auto sm:right-5 sm:bottom-[76px] sm:w-[min(440px,calc(100vw-40px))] sm:rounded-3xl"
        >
          <header className="flex items-center justify-between border-b border-stone-200 bg-white px-4 py-3 sm:rounded-t-3xl">
            <div className="flex items-center gap-3">
              <span className="grid size-9 place-items-center rounded-xl bg-emerald-50 text-emerald-800">
                <Bot size={18} />
              </span>
              <div>
                <p className="text-sm font-semibold">Hiring assistant</p>
                <p className="text-[11px] text-stone-500">
                  Answers from your workspace
                </p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                aria-label="New conversation"
                onClick={newChat}
                className="rounded-lg p-2 text-stone-500 hover:bg-stone-100"
              >
                <Plus size={17} />
              </button>
              <button
                type="button"
                aria-label="Collapse assistant"
                onClick={() => setOpen(false)}
                className="rounded-lg p-2 text-stone-500 hover:bg-stone-100"
              >
                <ChevronDown size={18} />
              </button>
            </div>
          </header>
          <div
            className="flex-1 space-y-4 overflow-y-auto p-4"
            aria-live="polite"
          >
            {messages.length === 0 && (
              <div className="pt-8 text-center">
                <span className="mx-auto grid size-12 place-items-center rounded-2xl bg-emerald-50 text-emerald-800">
                  <Sparkles size={21} />
                </span>
                <h2 className="mt-4 text-lg font-semibold">
                  What can I help with?
                </h2>
                <p className="mt-1 text-sm text-stone-500">
                  Ask about candidates, jobs or uploaded documents.
                </p>
                <div className="mt-5 space-y-2">
                  {SUGGESTIONS.map((suggestion) => (
                    <button
                      key={suggestion}
                      disabled={busy}
                      onClick={() => submit(suggestion)}
                      className="block w-full rounded-xl border border-stone-200 bg-white p-3 text-left text-xs text-stone-700 hover:border-emerald-300 hover:bg-emerald-50"
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {messages.map((message, index) => (
              <article
                key={`${index}-${message.role}`}
                className={`max-w-[94%] rounded-2xl px-3.5 py-3 text-sm leading-6 ${message.role === "user" ? "ml-auto bg-[#1f604a] text-white" : "mr-auto border border-stone-200 bg-white text-stone-800"}`}
              >
                {message.role === "assistant" ? (
                  <AssistantText
                    text={
                      message.content ||
                      (busy && index === messages.length - 1 ? "Thinking…" : "")
                    }
                  />
                ) : (
                  <p className="whitespace-pre-wrap">{message.content}</p>
                )}
                {message.tools?.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {message.tools.map((tool) => (
                      <span
                        key={tool.id || tool.name}
                        className="rounded-full bg-stone-100 px-2 py-1 text-[10px] font-medium text-stone-600"
                      >
                        {tool.name} · {tool.status}
                      </span>
                    ))}
                  </div>
                )}
                {message.sources?.length > 0 && (
                  <div className="mt-3 space-y-2">
                    {message.sources.map((source) => (
                      <details
                        key={`${source.document_id}-${source.page}-${source.chunk_index}`}
                        className="rounded-xl border border-emerald-100 bg-emerald-50/60 p-2.5"
                      >
                        <summary className="cursor-pointer text-xs font-semibold text-emerald-900">
                          {source.label} {source.filename} · p. {source.page}
                        </summary>
                        <p className="mt-2 text-xs leading-5 text-stone-600">
                          {source.snippet}
                        </p>
                      </details>
                    ))}
                  </div>
                )}
              </article>
            ))}
            {streamError && (
              <div
                role="alert"
                className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800"
              >
                {streamError}
                <button
                  type="button"
                  onClick={retry}
                  className="ml-2 font-bold underline"
                >
                  Retry
                </button>
              </div>
            )}
            <div ref={bottom} />
          </div>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              submit();
            }}
            className="border-t border-stone-200 bg-white p-3 sm:rounded-b-3xl"
          >
            <label htmlFor="assistant-message" className="sr-only">
              Message the hiring assistant
            </label>
            <div className="flex items-end gap-2">
              <textarea
                id="assistant-message"
                rows={2}
                maxLength={2000}
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    submit();
                  }
                }}
                placeholder="Ask about your hiring data…"
                className="max-h-32 min-h-11 flex-1 resize-y rounded-xl border border-stone-200 px-3 py-2.5 text-sm focus:border-emerald-700 focus:ring-4 focus:ring-emerald-700/10 focus:outline-none"
              />
              <Button
                type={busy ? "button" : "submit"}
                aria-label={busy ? "Stop response" : "Send message"}
                className="size-11 min-h-11 shrink-0 px-0"
                disabled={!busy && !draft.trim()}
                onClick={busy ? stop : undefined}
              >
                {busy ? <Square size={15} /> : <Send size={16} />}
              </Button>
            </div>
            <p className="mt-2 text-[10px] text-stone-400">
              AI responses can be inaccurate. Verify important decisions.
            </p>
          </form>
        </aside>
      )}
    </>
  );
}

function updateLastAssistant(messages, transform) {
  const index = [...messages]
    .map((message) => message.role)
    .lastIndexOf("assistant");
  if (index < 0) return messages;
  const next = [...messages];
  next[index] = transform(next[index]);
  return next;
}
function mergeTool(tools = [], next) {
  const index = tools.findIndex((item) => item.id === next.id);
  if (index < 0) return [...tools, next];
  const result = [...tools];
  result[index] = next;
  return result;
}
function AssistantText({ text }) {
  if (!text) return null;
  return (
    <div className="space-y-2">
      {text.split(/\n{2,}/).map((paragraph, index) => (
        <p key={index} className="whitespace-pre-wrap">
          {paragraph.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((part, partIndex) =>
            part.startsWith("**") && part.endsWith("**") ? (
              <strong key={partIndex}>{part.slice(2, -2)}</strong>
            ) : part.startsWith("`") && part.endsWith("`") ? (
              <code
                key={partIndex}
                className="rounded bg-stone-100 px-1 font-mono text-[0.9em]"
              >
                {part.slice(1, -1)}
              </code>
            ) : (
              part
            ),
          )}
        </p>
      ))}
    </div>
  );
}

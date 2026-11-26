import { describe, expect, it } from "vitest";
import { shouldPollDocuments } from "@/features/documents/polling";

describe("document ingestion polling", () => {
  it("starts polling when any item is pending or processing", () => {
    expect(
      shouldPollDocuments({
        state: {
          data: { items: [{ status: "ready" }, { status: "processing" }] },
        },
      }),
    ).toBe(2000);
    expect(
      shouldPollDocuments({
        state: { data: { items: [{ status: "pending" }] } },
      }),
    ).toBe(2000);
  });

  it("stops polling once no item needs work", () => {
    expect(
      shouldPollDocuments({
        state: { data: { items: [{ status: "ready" }, { status: "failed" }] } },
      }),
    ).toBe(false);
    expect(shouldPollDocuments({ state: { data: undefined } })).toBe(false);
  });
});

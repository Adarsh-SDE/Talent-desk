export const queryKeys = Object.freeze({
  jobs: {
    all: ["jobs"],
    lists: () => ["jobs", "list"],
    list: (params) => ["jobs", "list", params],
    detail: (id) => ["jobs", "detail", id],
    summary: (params) => ["jobs", "summary", params],
  },
  candidates: {
    all: ["candidates"],
    lists: () => ["candidates", "list"],
    list: (params) => ["candidates", "list", params],
    detail: (id) => ["candidates", "detail", id],
    history: (id) => ["candidates", id, "history"],
  },
  documents: {
    all: ["documents"],
    list: (params) => ["documents", params],
  },
});

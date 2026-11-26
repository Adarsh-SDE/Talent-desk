export function shouldPollDocuments(query) {
  return query.state.data?.items?.some((doc) =>
    ["pending", "processing"].includes(doc.status),
  )
    ? 2000
    : false;
}

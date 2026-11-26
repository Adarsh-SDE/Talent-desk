#!/usr/bin/env node
import { readFile } from "node:fs/promises";

const root = new URL("../", import.meta.url);
const openapiUrl = process.argv[2] ?? "http://localhost:8000/api/openapi.json";
const endpointSource = await readFile(new URL("frontend/src/api/endpoints.js", root), "utf8");
const constantsSource = await readFile(new URL("frontend/src/lib/constants.js", root), "utf8");
const response = await fetch(openapiUrl);
if (!response.ok) throw new Error(`OpenAPI fetch failed: HTTP ${response.status} at ${openapiUrl}`);
const openapi = await response.json();

const methods = new Map([
  ["getJson", "get"],
  ["postJson", "post"],
  ["patchJson", "patch"],
  ["deleteJson", "delete"],
  ["postForm", "post"],
  ["postFile", "post"],
  ["apiFetch", "post"],
]);
const usedOperations = [];
const callPattern = /\b(getJson|postJson|patchJson|deleteJson|postForm|postFile|apiFetch)\(\s*(?:`([^`]+)`|"([^"]+)")/g;
for (const match of endpointSource.matchAll(callPattern)) {
  const path = match[2] ?? match[3];
  const openApiPath = `/api${path.replace(/\$\{[^}]+\}/g, "{}").replace(/^\/api(?=\/)/, "")}`
    .replace(/^\/api\/api\//, "/api/");
  usedOperations.push({ method: methods.get(match[1]), path: openApiPath, source: match[1] });
}
const normalize = (path) => path.replace(/\{[^}]+\}/g, "{}");
const missing = usedOperations.filter(({ method, path }) =>
  !Object.entries(openapi.paths ?? {}).some(([specPath, operations]) =>
    normalize(specPath) === normalize(path) && Object.hasOwn(operations, method),
  ),
);
if (usedOperations.length === 0) throw new Error("No endpoint calls found in frontend/src/api/endpoints.js");
if (missing.length) {
  for (const operation of missing) console.error(`Missing OpenAPI operation: ${operation.method.toUpperCase()} ${operation.path}`);
  process.exitCode = 1;
}

const enums = [
  ["CANDIDATE_STAGES", "CandidateStage"],
  ["JOB_STATUSES", "JobStatus"],
  ["USER_ROLES", "UserRole"],
  ["DOCUMENT_STATUSES", "DocumentStatus"],
];
const enumMismatches = [];
for (const [constant, schema] of enums) {
  const declaration = constantsSource.match(new RegExp(`export\\s+const\\s+${constant}\\s*=\\s*Object\\.freeze\\(\\s*\\[([\\s\\S]*?)\\]\\s*\\)`));
  if (!declaration) {
    enumMismatches.push(`${constant}: frontend constant not found`);
    continue;
  }
  const values = [...declaration[1].matchAll(/"([^"]+)"|'([^']+)'/g)].map((m) => m[1] ?? m[2]);
  const expected = openapi.components?.schemas?.[schema]?.enum;
  if (!expected) enumMismatches.push(`${schema}: enum missing from OpenAPI`);
  else if (JSON.stringify(values) !== JSON.stringify(expected)) {
    enumMismatches.push(`${constant} ${JSON.stringify(values)} != ${schema} ${JSON.stringify(expected)}`);
  }
}
for (const mismatch of enumMismatches) console.error(`Enum mismatch: ${mismatch}`);
if (enumMismatches.length) process.exitCode = 1;
if (!process.exitCode) console.log(`Contract OK: ${usedOperations.length} endpoint operations and ${enums.length} enums match ${openapi.info?.version ?? "OpenAPI"}.`);

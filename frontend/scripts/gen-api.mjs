import { execFileSync } from "node:child_process";
import { resolve } from "node:path";

const executable = resolve(
  "node_modules",
  "openapi-typescript",
  "bin",
  "cli.js",
);
const baseUrl = process.env.API_URL ?? "http://localhost:8000";
execFileSync(
  process.execPath,
  [
    executable,
    `${baseUrl.replace(/\/$/, "")}/api/openapi.json`,
    "--output",
    "src/api/schema.d.ts",
  ],
  { stdio: "inherit" },
);

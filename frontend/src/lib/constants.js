export const APP_NAME = "TalentDesk";

export const CANDIDATE_STAGES = Object.freeze([
  "Applied",
  "Screened",
  "Interviewed",
  "Selected",
  "Joined",
  "Rejected",
]);

export const JOB_STATUSES = Object.freeze(["Open", "On hold", "Closed"]);
export const USER_ROLES = Object.freeze(["recruiter", "viewer"]);
export const DOCUMENT_STATUSES = Object.freeze([
  "pending",
  "processing",
  "ready",
  "failed",
]);

export const STAGE_COLORS = Object.freeze({
  Applied: "bg-sky-100 text-sky-800",
  Screened: "bg-blue-100 text-blue-800",
  Interviewed: "bg-cyan-100 text-cyan-800",
  Selected: "bg-sky-200 text-sky-900",
  Joined: "bg-sky-50 text-sky-800",
  Rejected: "bg-rose-100 text-rose-800",
});

export const DEMO_ACCOUNTS = Object.freeze({
  recruiter: Object.freeze({
    email: "recruiter@talentdesk.dev",
    password: "Recruiter123!",
  }),
  viewer: Object.freeze({
    email: "viewer@talentdesk.dev",
    password: "Viewer123!",
  }),
});

export const TOKEN_KEY = "talentdesk.access-token";

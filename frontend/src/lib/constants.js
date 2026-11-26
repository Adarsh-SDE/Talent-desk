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
  Screened: "bg-violet-100 text-violet-800",
  Interviewed: "bg-amber-100 text-amber-800",
  Selected: "bg-emerald-100 text-emerald-800",
  Joined: "bg-green-100 text-green-800",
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

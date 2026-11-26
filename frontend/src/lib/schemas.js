import { z } from "zod";
import { CANDIDATE_STAGES, JOB_STATUSES } from "@/lib/constants";

export const jobSchema = z.object({
  title: z.string().trim().min(1, "Enter a job title.").max(200),
  client_name: z.string().trim().min(1, "Enter a client name.").max(200),
  location: z.string().max(200).default(""),
  openings: z.coerce.number().int().min(1).max(1000),
  status: z.enum(JOB_STATUSES),
});

export const candidateSchema = z.object({
  name: z.string().trim().min(1, "Enter a name.").max(200),
  email: z.email("Enter a valid email address."),
  phone: z.string().max(50).nullable().optional(),
  current_ctc: z.coerce.number().nonnegative().nullable().optional(),
  expected_ctc: z.coerce.number().nonnegative().nullable().optional(),
  notice_days: z.coerce.number().int().min(0).max(365),
  job_id: z.coerce.number().int().positive(),
  stage: z.enum(CANDIDATE_STAGES),
});

export const userResponseSchema = z.object({
  id: z.number().int(),
  email: z.email(),
  role: z.enum(["recruiter", "viewer"]),
});

export const jobSummaryResponseSchema = z.object({
  items: z.array(
    z.object({
      id: z.number().int(),
      title: z.string(),
      client_name: z.string(),
      location: z.string(),
      openings: z.number(),
      status: z.enum(JOB_STATUSES),
      created_at: z.iso.datetime(),
      stage_counts: z.record(z.enum(CANDIDATE_STAGES), z.number()),
    }),
  ),
});

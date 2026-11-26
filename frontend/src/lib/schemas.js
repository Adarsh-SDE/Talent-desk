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

const changedBySchema = z.object({ id: z.number().int(), email: z.email() });
export const stageEventSchema = z.object({
  id: z.number().int(),
  candidate_id: z.number().int(),
  from_stage: z.enum(CANDIDATE_STAGES).nullable(),
  to_stage: z.enum(CANDIDATE_STAGES),
  changed_by: changedBySchema,
  created_at: z.iso.datetime(),
});
export const stageEventListSchema = z.object({
  items: z.array(stageEventSchema),
});
export const documentSchema = z.object({
  id: z.number().int(),
  filename: z.string(),
  status: z.enum(["pending", "processing", "ready", "failed"]),
  error: z.string().nullable(),
  page_count: z.number().int().nullable(),
  created_at: z.iso.datetime(),
  uploaded_by: changedBySchema,
});
export const pageSchema = (itemSchema) =>
  z.object({
    items: z.array(itemSchema),
    total: z.number().int(),
    page: z.number().int(),
    page_size: z.number().int(),
  });
export const chatResponseSchema = z.object({
  answer: z.string(),
  sources: z.array(
    z.object({
      label: z.string(),
      document_id: z.number().int(),
      filename: z.string(),
      page: z.number().int(),
      chunk_index: z.number().int(),
      snippet: z.string(),
    }),
  ),
  tool_calls: z.array(
    z.object({
      name: z.string(),
      args: z.record(z.string(), z.unknown()),
      status: z.enum(["done", "error"]),
    }),
  ),
});

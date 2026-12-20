import { z } from "zod";

export const EventStatusSchema = z.enum([
  "pending",
  "success",
  "failed",
  "blocked",
]);

export const EventTypeSchema = z.enum([
  "execution_started",
  "model_request",
  "model_response",
  "tool_request",
  "tool_result",
  "policy_evaluation",
  "execution_completed",
  "execution_failed",
]);

export const EventRecordSchema = z.object({
  event_id: z.string().uuid(),
  execution_id: z.string().uuid(),
  agent_id: z.string(),
  event_type: EventTypeSchema,
  action: z.string(),
  status: EventStatusSchema,
  model_name: z.string().nullable().optional(),
  duration_ms: z.number().int().nonnegative().nullable().optional(),
  input_tokens: z.number().int().nonnegative().nullable().optional(),
  output_tokens: z.number().int().nonnegative().nullable().optional(),
  metadata: z.record(z.string(), z.unknown()).default({}),
  recorded_at: z.string(),
  schema_version: z.string(),
});

export const ExecutionSummarySchema = z.object({
  execution_id: z.string().uuid(),
  agent_ids: z.array(z.string()),
  event_count: z.number().int().nonnegative(),
  blocked_count: z.number().int().nonnegative(),
  failed_count: z.number().int().nonnegative(),
  first_recorded_at: z.string(),
  last_recorded_at: z.string(),
});

export const ExecutionPageSchema = z.object({
  executions: z.array(ExecutionSummarySchema),
  count: z.number().int().nonnegative(),
  has_more: z.boolean(),
  next_cursor: z.number().int().nullable().optional(),
});

export const TimelinePageSchema = z.object({
  execution_id: z.string().uuid(),
  events: z.array(EventRecordSchema),
  count: z.number().int().nonnegative(),
  has_more: z.boolean(),
  next_cursor: z.number().int().nullable().optional(),
});

export const IntegrityStatusSchema = z.enum([
  "consistent",
  "inconsistent",
  "partial",
  "unprotected",
  "not_found",
]);

export const IntegrityIssueCodeSchema = z.enum([
  "event_hash_mismatch",
  "previous_hash_mismatch",
  "chain_hash_mismatch",
  "invalid_position",
  "missing_integrity",
  "missing_event",
  "execution_mismatch",
  "unsupported_version",
  "invalid_event",
  "invalid_hash",
]);

export const IntegrityIssueSchema = z.object({
  code: IntegrityIssueCodeSchema,
  message: z.string(),
  event_id: z.string().uuid().nullable().optional(),
  position: z.number().int().nullable().optional(),
});

export const IntegrityReportSchema = z.object({
  execution_id: z.string().uuid(),
  status: IntegrityStatusSchema,
  total_events: z.number().int().nonnegative(),
  protected_events: z.number().int().nonnegative(),
  unprotected_events: z.number().int().nonnegative(),
  chain_head: z.string().nullable().optional(),
  merkle_root: z.string().nullable().optional(),
  chain_version: z.string().nullable().optional(),
  issues: z.array(IntegrityIssueSchema).default([]),
});

export type EventRecord = z.infer<typeof EventRecordSchema>;

export type ExecutionSummary = z.infer<
  typeof ExecutionSummarySchema
>;

export type ExecutionPage = z.infer<
  typeof ExecutionPageSchema
>;

export type TimelinePage = z.infer<
  typeof TimelinePageSchema
>;

export type IntegrityReport = z.infer<
  typeof IntegrityReportSchema
>;

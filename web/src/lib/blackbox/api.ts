import "server-only";
import { authenticatedFetch } from "./transport";

import { z } from "zod";

import {
  EventRecordSchema,
  ExecutionPageSchema,
  TimelinePageSchema,
  IntegrityReportSchema,
} from "./schemas";

const BASE_URL = (
  process.env.BLACKBOX_API_URL ??
  "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export class BlackBoxApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "BlackBoxApiError";
  }
}

async function request<T>(
  path: string,
  schema: z.ZodType<T>,
): Promise<T> {
  let response: Response;

  try {
    response = await authenticatedFetch(
      BASE_URL + path,
      {
        method: "GET",
        headers: {
          Accept: "application/json",
        },
        cache: "no-store",
        signal: AbortSignal.timeout(15000),
      },
    );
  } catch {
    throw new BlackBoxApiError(
      "BlackBox backend is unavailable.",
      503,
    );
  }

  if (!response.ok) {
    throw new BlackBoxApiError(
      "Backend request failed.",
      response.status,
    );
  }

  let payload: unknown;

  try {
    payload = await response.json();
  } catch {
    throw new BlackBoxApiError(
      "Invalid backend response.",
      502,
    );
  }

  const result = schema.safeParse(payload);

  if (!result.success) {
    throw new BlackBoxApiError(
      "Backend response failed validation.",
      502,
    );
  }

  return result.data;
}

const UUID = z.string().uuid();

export function listExecutions(
  limit = 20,
  beforeSequence?: number,
) {
  const query = new URLSearchParams({
    limit: String(
      z.number().int().min(1).max(100).parse(limit),
    ),
  });

  if (beforeSequence !== undefined) {
    query.set(
      "before_sequence",
      String(z.number().int().positive().parse(beforeSequence)),
    );
  }

  return request(
    "/api/v1/executions?" + query.toString(),
    ExecutionPageSchema,
  );
}

export function getTimeline(
  executionId: string,
  limit = 100,
  afterSequence = 0,
) {
  const id = UUID.parse(executionId);

  const query = new URLSearchParams({
    limit: String(
      z.number().int().min(1).max(1000).parse(limit),
    ),
    after_sequence: String(
      z.number().int().nonnegative().parse(afterSequence),
    ),
  });

  return request(
    "/api/v1/executions/" + id + "/timeline?" + query,
    TimelinePageSchema,
  );
}

export function getIntegrity(executionId: string) {
  return request(
    "/api/v1/executions/" +
      UUID.parse(executionId) +
      "/integrity",
    IntegrityReportSchema,
  );
}

export function getEvent(eventId: string) {
  return request(
    "/api/v1/events/" + UUID.parse(eventId),
    EventRecordSchema,
  );
}

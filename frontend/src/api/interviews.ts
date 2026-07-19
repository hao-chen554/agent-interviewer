import { apiRequest } from "./client";

import type {
  CreateInterviewInput,
  InterviewSession,
} from "../types/interview";

export function createInterview(
  input: CreateInterviewInput,
): Promise<InterviewSession> {
  return apiRequest<InterviewSession>(
    "/api/v1/interviews",
    {
      method: "POST",
      body: JSON.stringify(input),
    },
  );
}

export function startInterview(
  sessionId: string,
): Promise<InterviewSession> {
  return apiRequest<InterviewSession>(
    `/api/v1/interviews/${sessionId}/start`,
    {
      method: "POST",
    },
  );
}

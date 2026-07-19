import {
    ApiError,
    apiRequest,
    getApiUrl,
} from "./client";

import type {
    CreateInterviewInput,
    InterviewSession,
    InterviewStreamEvent,
    InterviewReport,
    InterviewWorkflowState,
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

export function getInterview(
  sessionId: string,
): Promise<InterviewSession> {
  return apiRequest<InterviewSession>(
    `/api/v1/interviews/${sessionId}`,
  );
}

export function listInterviews(
  limit = 20,
  offset = 0,
): Promise<InterviewSession[]> {
  const searchParams = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });

  return apiRequest<InterviewSession[]>(
    `/api/v1/interviews?${searchParams.toString()}`,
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

interface StreamErrorResponse {
  detail?: string;
}

function parseSseBlock(
  block: string,
): InterviewStreamEvent | null {
  let eventName = "";
  const dataLines: string[] = [];

  for (const line of block.split("\n")) {
    if (line.startsWith("event:")) {
      eventName = line
        .slice("event:".length)
        .trim();
    }

    if (line.startsWith("data:")) {
      dataLines.push(
        line
          .slice("data:".length)
          .trimStart(),
      );
    }
  }

  if (!eventName || dataLines.length === 0) {
    return null;
  }

  const data = JSON.parse(
    dataLines.join("\n"),
  ) as unknown;

  switch (eventName) {
    case "workflow_started":
    case "node_completed":
    case "workflow_completed":
    case "workflow_error":
      return {
        event: eventName,
        data,
      } as InterviewStreamEvent;

    default:
      return null;
  }
}

export async function streamInterviewAnswer(
  sessionId: string,
  answer: string,
  onEvent: (
    event: InterviewStreamEvent,
  ) => void,
  signal?: AbortSignal,
): Promise<void> {
  const response = await fetch(
    getApiUrl(
      `/api/v1/interviews/${sessionId}/answers/stream`,
    ),
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        answer,
      }),
      signal,
    },
  );

  if (!response.ok) {
    let message =
      `请求失败，状态码：${response.status}`;

    try {
      const payload =
        (await response.json()) as StreamErrorResponse;

      if (typeof payload.detail === "string") {
        message = payload.detail;
      }
    } catch {
      // 响应不是 JSON 时使用默认错误信息。
    }

    throw new ApiError(
      response.status,
      message,
    );
  }

  if (!response.body) {
    throw new Error("浏览器无法读取流式响应");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { value, done } =
        await reader.read();

      if (done) {
        break;
      }

      buffer += decoder.decode(
        value,
        {
          stream: true,
        },
      );

      buffer = buffer.replaceAll(
        "\r\n",
        "\n",
      );

      let boundaryIndex =
        buffer.indexOf("\n\n");

      while (boundaryIndex >= 0) {
        const block = buffer.slice(
          0,
          boundaryIndex,
        );

        buffer = buffer.slice(
          boundaryIndex + 2,
        );

        const event = parseSseBlock(block);

        if (event) {
          onEvent(event);
        }

        boundaryIndex =
          buffer.indexOf("\n\n");
      }
    }

    buffer += decoder.decode();

    const finalBlock = buffer.trim();

    if (finalBlock) {
      const event =
        parseSseBlock(finalBlock);

      if (event) {
        onEvent(event);
      }
    }
  } finally {
    reader.releaseLock();
  }
}
export function getInterviewReport(
  sessionId: string,
): Promise<InterviewReport> {
  return apiRequest<InterviewReport>(
    `/api/v1/interviews/${sessionId}/report`,
  );
}

export function getInterviewWorkflowState(
  sessionId: string,
  historyLimit = 20,
): Promise<InterviewWorkflowState> {
  const searchParams = new URLSearchParams({
    history_limit: String(historyLimit),
  });

  return apiRequest<InterviewWorkflowState>(
    `/api/v1/interviews/${sessionId}/workflow-state?${searchParams.toString()}`,
  );
}

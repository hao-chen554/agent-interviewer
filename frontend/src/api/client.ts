const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "";

export function getApiUrl(
  path: string,
): string {
  return `${API_BASE_URL}${path}`;
}

interface ValidationErrorItem {
  msg?: string;
}

interface ErrorResponse {
  detail?: string | ValidationErrorItem[];
}

export class ApiError extends Error {
  readonly status: number;

  constructor(
    status: number,
    message: string,
  ) {
    super(message);

    this.name = "ApiError";
    this.status = status;
  }
}

function readErrorMessage(
  payload: ErrorResponse,
  status: number,
): string {
  if (typeof payload.detail === "string") {
    return payload.detail;
  }

  if (Array.isArray(payload.detail)) {
    const messages = payload.detail
      .map((item) => item.msg)
      .filter(
        (message): message is string =>
          typeof message === "string",
      );

    if (messages.length > 0) {
      return messages.join("；");
    }
  }

  return `请求失败，状态码：${status}`;
}

export async function apiRequest<T>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const response = await fetch(
    getApiUrl(path),
    {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options?.headers,
      },
    },
  );

  if (!response.ok) {
    let payload: ErrorResponse = {};

    try {
      payload =
        (await response.json()) as ErrorResponse;
    } catch {
      // 后端没有返回 JSON 时使用默认错误信息。
    }

    throw new ApiError(
      response.status,
      readErrorMessage(payload, response.status),
    );
  }

  return (await response.json()) as T;
}
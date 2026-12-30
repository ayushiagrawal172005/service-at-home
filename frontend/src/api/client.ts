/** A request failed; the message is safe to show to the user. */
export class ApiError extends Error {
  readonly status: number;
  /** The form field the server blamed, if any. */
  readonly field: string | null;

  constructor(message: string, status: number, field: string | null = null) {
    super(message);
    this.status = status;
    this.field = field;
  }
}

interface ErrorBody {
  error?: { message?: string; field?: string | null };
}

export function getJson<T>(path: string): Promise<T> {
  return send<T>("GET", path);
}

export function postJson<T>(path: string, body?: unknown): Promise<T> {
  return send<T>("POST", path, body);
}

export function putJson<T>(path: string, body: unknown): Promise<T> {
  return send<T>("PUT", path, body);
}

export function deleteJson(path: string): Promise<void> {
  return send<void>("DELETE", path);
}

async function send<T>(
  method: string,
  path: string,
  body?: unknown,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      method,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        // Proves to the server that the request comes from this app (CSRF protection).
        "X-CSRF-Protection": "1",
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(
      "Cannot reach the server. Please check your connection.",
      0,
    );
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  return response.status === 204
    ? (undefined as T)
    : ((await response.json()) as T);
}

async function toApiError(response: Response): Promise<ApiError> {
  const fallback = `The server responded with an error (${response.status}).`;
  try {
    const { error } = (await response.json()) as ErrorBody;
    return new ApiError(
      error?.message ?? fallback,
      response.status,
      error?.field ?? null,
    );
  } catch {
    return new ApiError(fallback, response.status);
  }
}

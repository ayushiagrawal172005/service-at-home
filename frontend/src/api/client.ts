/** A request failed; the message is safe to show to the user. */
export class ApiError extends Error {}

export async function getJson<T>(path: string): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, { headers: { Accept: "application/json" } });
  } catch {
    throw new ApiError(
      "Cannot reach the server. Please check your connection.",
    );
  }
  if (!response.ok) {
    throw new ApiError(
      `The server responded with an error (${response.status}).`,
    );
  }
  return (await response.json()) as T;
}

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { vi } from "vitest";
import { routes } from "../app/routes";

type Reply = () => Response;

const DEFAULT_REPLIES: Record<string, Reply> = {
  "GET /api/health": () => Response.json({ status: "ok", database: "up" }),
  "GET /api/auth/me": () => apiError(401, "You are not logged in."),
};

export function apiError(status: number, message: string, field?: string) {
  return Response.json(
    { error: { message, field: field ?? null } },
    { status },
  );
}

/** Replaces fetch with a fake API; replies are keyed by "METHOD /path". */
export function fakeApi(replies: Record<string, Reply> = {}) {
  const allReplies = { ...DEFAULT_REPLIES, ...replies };
  const fetchMock = vi.fn((path: string, init?: RequestInit) => {
    const reply = allReplies[`${init?.method ?? "GET"} ${path}`];
    return Promise.resolve(reply ? reply() : apiError(404, "Not found"));
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

/** Renders the whole app at a path, as a visitor would see it. */
export function visit(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(
    <QueryClientProvider client={new QueryClient()}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

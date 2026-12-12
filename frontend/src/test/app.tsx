import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { vi } from "vitest";
import { routes } from "../app/routes";

/** Answers one request; it may read what the app sent. */
type Reply = (request?: RequestInit) => Response;

export const AYESHA = {
  id: 1,
  full_name: "Ayesha Khan",
  email: "ayesha@example.com",
  phone: "9876543210",
  city: "Jaipur",
  roles: ["customer"],
};

export function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

export function click(button: string) {
  fireEvent.click(screen.getByRole("button", { name: button }));
}

/** The JSON body the app sent with a request to this path. */
export function sentBody(fetchMock: ReturnType<typeof fakeApi>, path: string) {
  const [, request] = fetchMock.mock.calls.find(
    ([sent, init]) => sent === path && init?.body !== undefined,
  )!;
  return JSON.parse(String(request?.body)) as unknown;
}

const DEFAULT_REPLIES: Record<string, Reply> = {
  "GET /api/health": () => Response.json({ status: "ok", database: "up" }),
  "GET /api/auth/me": () => apiError(401, "You are not logged in."),
  "GET /api/categories": () => Response.json([]),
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
    return Promise.resolve(reply ? reply(init) : apiError(404, "Not found"));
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

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { beforeEach, expect, test, vi } from "vitest";
import { routes } from "./routes";

function visit(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(
    <QueryClientProvider client={new QueryClient()}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() =>
      Promise.resolve(Response.json({ status: "ok", database: "up" })),
    ),
  );
});

test("home page introduces the service", () => {
  visit("/");

  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
    "Trusted professionals",
  );
  expect(
    screen.getByRole("heading", { name: /three simple steps/ }),
  ).toBeInTheDocument();
});

test("unknown pages show a friendly not-found message inside the layout", async () => {
  visit("/no-such-page");

  expect(
    await screen.findByRole("heading", { name: "We couldn't find that page" }),
  ).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Back to home" })).toHaveAttribute(
    "href",
    "/",
  );
  expect(screen.getByRole("navigation", { name: "Main" })).toBeInTheDocument();
});

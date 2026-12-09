import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { ServiceStatus } from "./ServiceStatus";

function renderStatus(fetchResult: Promise<Response>) {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => fetchResult),
  );
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <QueryClientProvider client={queryClient}>
      <ServiceStatus />
    </QueryClientProvider>,
  );
}

test("shows operational when the server and database are up", async () => {
  renderStatus(
    Promise.resolve(Response.json({ status: "ok", database: "up" })),
  );

  expect(
    await screen.findByText("All systems operational"),
  ).toBeInTheDocument();
});

test("shows degraded when the database is down", async () => {
  renderStatus(
    Promise.resolve(Response.json({ status: "degraded", database: "down" })),
  );

  expect(
    await screen.findByText("Some services are degraded"),
  ).toBeInTheDocument();
});

test("shows unavailable when the server cannot be reached", async () => {
  renderStatus(Promise.reject(new TypeError("Failed to fetch")));

  expect(await screen.findByText("Service unavailable")).toBeInTheDocument();
});

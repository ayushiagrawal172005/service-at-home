import { screen } from "@testing-library/react";
import { beforeEach, expect, test } from "vitest";
import { fakeApi, visit } from "../test/app";

beforeEach(() => {
  fakeApi();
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

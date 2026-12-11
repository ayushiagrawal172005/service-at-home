import { screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { apiError, fakeApi, visit } from "../../test/app";

const HOME_REPAIR = {
  id: 2,
  name: "Home Maintenance & Repair",
  slug: "home-maintenance-repair",
  description: "Electricians, plumbers and other everyday fixes.",
  subcategories: [
    {
      id: 3,
      name: "Electricians",
      slug: "electricians",
      description: "",
      subcategories: [],
    },
    {
      id: 4,
      name: "Plumbers",
      slug: "plumbers",
      description: "",
      subcategories: [],
    },
  ],
};

test("the home page lists categories that open their own page", async () => {
  fakeApi({ "GET /api/categories": () => Response.json([HOME_REPAIR]) });
  visit("/");

  const card = await screen.findByRole("link", {
    name: /Home Maintenance & Repair/,
  });

  expect(card).toHaveAttribute("href", "/categories/home-maintenance-repair");
  expect(card).toHaveTextContent("2 services");
});

test("a category page lists the services inside it", async () => {
  fakeApi({
    "GET /api/categories/home-maintenance-repair": () =>
      Response.json(HOME_REPAIR),
  });
  visit("/categories/home-maintenance-repair");

  expect(
    await screen.findByRole("heading", { name: "Home Maintenance & Repair" }),
  ).toBeInTheDocument();
  expect(screen.getByText("Electricians")).toBeInTheDocument();
  expect(screen.getByText("Plumbers")).toBeInTheDocument();
});

test("an unknown category shows the not-found page", async () => {
  fakeApi({
    "GET /api/categories/gardening": () =>
      apiError(404, "There is no such category."),
  });
  visit("/categories/gardening");

  expect(
    await screen.findByText("We couldn't find that page"),
  ).toBeInTheDocument();
});

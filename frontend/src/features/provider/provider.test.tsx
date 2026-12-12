import { screen } from "@testing-library/react";
import { expect, test } from "vitest";
import {
  AYESHA,
  apiError,
  click,
  fakeApi,
  sentBody,
  type,
  visit,
} from "../../test/app";

const DETAILS = {
  display_name: "Ayesha Beauty Studio",
  title: "Bridal makeup artist",
  years_experience: 6,
  city: "Jaipur",
  bio: "Bridal and party makeup at your home, with my own kit.",
};

const PROVIDER = {
  id: 5,
  ...DETAILS,
  status: "pending",
  verification_note: "",
  verified_on: null,
};

const LOGGED_IN = { "GET /api/auth/me": () => Response.json(AYESHA) };

test("a user becomes a provider and waits for verification", async () => {
  const fetchMock = fakeApi({
    ...LOGGED_IN,
    "GET /api/providers/me": () =>
      apiError(404, "You have not set up a provider profile yet."),
    "POST /api/providers/profile": () =>
      Response.json(PROVIDER, { status: 201 }),
  });
  visit("/provider");

  expect(
    await screen.findByRole("heading", { name: "Become a provider" }),
  ).toBeInTheDocument();
  expect(screen.getByLabelText("City you work in")).toHaveValue("Jaipur");
  type("Name customers see", DETAILS.display_name);
  type("Professional title", DETAILS.title);
  type("Years of experience", "6");
  type("About your work", DETAILS.bio);
  click("Submit for verification");

  expect(
    await screen.findByText("Waiting for verification"),
  ).toBeInTheDocument();
  expect(sentBody(fetchMock, "/api/providers/profile")).toEqual(DETAILS);
});

test("a rejected provider sees the note from the team", async () => {
  fakeApi({
    ...LOGGED_IN,
    "GET /api/providers/me": () =>
      Response.json({
        ...PROVIDER,
        status: "rejected",
        verification_note: "Please add your certificate number.",
      }),
  });
  visit("/provider/profile");

  expect(await screen.findByText("Not approved yet")).toBeInTheDocument();
  expect(
    screen.getByText("Please add your certificate number."),
  ).toBeInTheDocument();
  expect(screen.getByLabelText("About your work")).toHaveValue(DETAILS.bio);
});

test("a verified provider can open their public profile", async () => {
  fakeApi({
    ...LOGGED_IN,
    "GET /api/providers/me": () =>
      Response.json({
        ...PROVIDER,
        status: "verified",
        verified_on: "2026-12-01",
      }),
  });
  visit("/provider/profile");

  expect(
    await screen.findByRole("link", { name: "View your public profile" }),
  ).toHaveAttribute("href", "/providers/5");
});

test("customers see a verified provider's public profile", async () => {
  fakeApi({
    "GET /api/providers/5": () =>
      Response.json({ ...DETAILS, id: 5, verified_on: "2026-12-01" }),
  });
  visit("/providers/5");

  expect(
    await screen.findByRole("heading", { name: "Ayesha Beauty Studio" }),
  ).toBeInTheDocument();
  expect(screen.getByText("Verified by Service at Home")).toBeInTheDocument();
  expect(screen.getByText("December 2026")).toBeInTheDocument();
});

test("a provider who is not verified is not found", async () => {
  fakeApi({
    "GET /api/providers/9": () => apiError(404, "This provider was not found."),
  });
  visit("/providers/9");

  expect(
    await screen.findByText("We couldn't find that page"),
  ).toBeInTheDocument();
});

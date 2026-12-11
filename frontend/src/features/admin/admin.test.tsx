import { screen, within } from "@testing-library/react";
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

const ADMIN = { ...AYESHA, roles: ["customer", "admin"] };

const ELECTRICIANS = {
  id: 3,
  name: "Electricians",
  slug: "electricians",
  description: "",
  is_active: true,
  sort_order: 0,
  commission_bps: null,
  subcategories: [],
};

const HOME_REPAIR = {
  id: 2,
  name: "Home Repair",
  slug: "home-repair",
  description: "Everyday fixes.",
  is_active: true,
  sort_order: 0,
  commission_bps: 1250,
  subcategories: [ELECTRICIANS],
};

const AS_ADMIN = {
  "GET /api/auth/me": () => Response.json(ADMIN),
  "GET /api/admin/categories": () => Response.json([HOME_REPAIR]),
};

test("customers are told the admin pages are not for them", async () => {
  fakeApi({ "GET /api/auth/me": () => Response.json(AYESHA) });
  visit("/admin/categories");

  expect(
    await screen.findByRole("heading", { name: "Administrators only" }),
  ).toBeInTheDocument();
});

const WAITING_PROVIDER = {
  id: 5,
  display_name: "Ravi Electricals",
  title: "Licensed electrician",
  years_experience: 8,
  city: "Jaipur",
  bio: "Wiring, fittings and repairs for homes and shops.",
  status: "pending",
  verification_note: "",
  verified_on: null,
  user: {
    full_name: "Ravi Kumar",
    email: "ravi@example.com",
    phone: "9811111111",
  },
};

test("the admin console opens on the providers waiting for verification", async () => {
  fakeApi({
    ...AS_ADMIN,
    "GET /api/admin/providers?status=pending": () =>
      Response.json([WAITING_PROVIDER]),
  });
  visit("/admin");

  expect(await screen.findByText("Ravi Electricals")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: /9811111111/ })).toHaveAttribute(
    "href",
    "tel:+919811111111",
  );
});

test("an admin approves a provider", async () => {
  let waiting = [WAITING_PROVIDER];
  const fetchMock = fakeApi({
    ...AS_ADMIN,
    "GET /api/admin/providers?status=pending": () => Response.json(waiting),
    "PUT /api/admin/providers/5/verify": () => {
      waiting = [];
      return Response.json({ ...WAITING_PROVIDER, status: "verified" });
    },
  });
  visit("/admin/providers");

  await screen.findByText("Ravi Electricals");
  type("Note to Ravi Electricals", "Licence checked.");
  click("Approve Ravi Electricals");

  expect(
    await screen.findByText("No providers here right now."),
  ).toBeInTheDocument();
  expect(sentBody(fetchMock, "/api/admin/providers/5/verify")).toEqual({
    decision: "approve",
    note: "Licence checked.",
  });
});

test("rejecting without a note shows why it was refused", async () => {
  fakeApi({
    ...AS_ADMIN,
    "GET /api/admin/providers?status=pending": () =>
      Response.json([WAITING_PROVIDER]),
    "PUT /api/admin/providers/5/verify": () =>
      apiError(422, "Enter between 5 and 500 characters.", "note"),
  });
  visit("/admin/providers");

  await screen.findByText("Ravi Electricals");
  click("Reject Ravi Electricals");

  expect(
    await screen.findByText("Enter between 5 and 500 characters."),
  ).toBeInTheDocument();
});

test("an admin sees every category with its commission", async () => {
  fakeApi(AS_ADMIN);
  visit("/admin/categories");

  expect(await screen.findByText("Electricians")).toBeInTheDocument();
  expect(screen.getByText(/Commission 12.5%/)).toBeInTheDocument();
  expect(screen.getByText(/Commission platform default/)).toBeInTheDocument();
});

test("an admin adds a service inside a category", async () => {
  const fetchMock = fakeApi({
    ...AS_ADMIN,
    "POST /api/admin/categories": () =>
      Response.json(
        { ...ELECTRICIANS, id: 4, name: "Plumbers" },
        { status: 201 },
      ),
  });
  visit("/admin/categories");

  await screen.findByText("Electricians");
  type("Name", "Plumbers");
  type("Inside", "2");
  type("Commission (%)", "10");
  click("Add category");

  expect(await screen.findByText("Plumbers was added.")).toBeInTheDocument();
  expect(sentBody(fetchMock, "/api/admin/categories")).toEqual({
    name: "Plumbers",
    description: "",
    parent_id: 2,
    commission_bps: 1000,
  });
});

test("an admin disables a category", async () => {
  const fetchMock = fakeApi({
    ...AS_ADMIN,
    "PUT /api/admin/categories/3": () =>
      Response.json({ ...ELECTRICIANS, is_active: false }),
  });
  visit("/admin/categories");

  await screen.findByText("Electricians");
  click("Disable Electricians");

  await screen.findByText("Electricians");
  expect(sentBody(fetchMock, "/api/admin/categories/3")).toEqual({
    name: "Electricians",
    description: "",
    sort_order: 0,
    is_active: false,
    commission_bps: null,
  });
});

test("a problem with an edit is shown next to its field", async () => {
  fakeApi({
    ...AS_ADMIN,
    "PUT /api/admin/categories/2": () =>
      apiError(409, "A category with this name already exists.", "name"),
  });
  visit("/admin/categories");

  await screen.findByText("Electricians");
  click("Edit Home Repair");
  const editor = screen.getByRole("form", { name: "Edit Home Repair" });
  expect(within(editor).getByLabelText("Commission (%)")).toHaveValue(12.5);
  click("Save");

  expect(
    await within(editor).findByText(
      "A category with this name already exists.",
    ),
  ).toBeInTheDocument();
});

import { screen, waitFor, within } from "@testing-library/react";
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

test("admins see the providers waiting for verification", async () => {
  fakeApi({
    ...AS_ADMIN,
    "GET /api/admin/providers?status=pending": () =>
      Response.json([WAITING_PROVIDER]),
  });
  visit("/admin/providers");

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

const FIGURES = {
  users: 12,
  providers: 4,
  verified_providers: 3,
  pending_verifications: 1,
  live_listings: 7,
  bookings_by_status: {
    pending: 2,
    accepted: 1,
    rejected: 0,
    in_progress: 0,
    completed: 5,
    cancelled: 1,
  },
  completed_value_paise: 249500,
  commission_paise: 24950,
};

const APPROVAL = {
  id: 9,
  admin_name: "Ayesha Khan",
  action: "provider.approve",
  target_type: "provider",
  target_id: 5,
  details: "Ravi Electricals — documents checked",
  at: "2026-12-12T10:00:00Z",
};

test("the admin console opens on the dashboard", async () => {
  fakeApi({
    ...AS_ADMIN,
    "GET /api/admin/dashboard": () => Response.json(FIGURES),
    "GET /api/admin/audit-log": () => Response.json([APPROVAL]),
  });
  visit("/admin");

  expect(await screen.findByText("Commission earned")).toBeInTheDocument();
  expect(screen.getByText("₹249.50")).toBeInTheDocument();
  expect(screen.getByText("3 of 4")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Review them" })).toHaveAttribute(
    "href",
    "/admin/providers",
  );
  expect(
    await screen.findByText("Ravi Electricals — documents checked"),
  ).toBeInTheDocument();
  expect(screen.getByText("Approved provider")).toBeInTheDocument();
});

const RAVI_ACCOUNT = {
  id: 7,
  full_name: "Ravi Kumar",
  email: "ravi@example.com",
  phone: "9811111111",
  city: "Jaipur",
  is_admin: false,
  is_active: true,
  provider_id: 5,
  provider_status: "verified",
};

const OWN_ACCOUNT = {
  ...RAVI_ACCOUNT,
  id: AYESHA.id,
  full_name: "Ayesha Khan",
  email: AYESHA.email,
  is_admin: true,
  provider_id: null,
  provider_status: null,
};

test("an admin finds an account and suspends it with a reason", async () => {
  let ravi = RAVI_ACCOUNT;
  const fetchMock = fakeApi({
    ...AS_ADMIN,
    "GET /api/admin/users?q=": () => Response.json([RAVI_ACCOUNT, OWN_ACCOUNT]),
    "GET /api/admin/users?q=ravi": () => Response.json([ravi]),
    "PUT /api/admin/users/7/suspend": () => {
      ravi = { ...RAVI_ACCOUNT, is_active: false };
      return Response.json(ravi);
    },
    "PUT /api/admin/users/7/activate": () => Response.json(RAVI_ACCOUNT),
  });
  visit("/admin/users");

  expect(await screen.findByText("Provider · verified")).toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: "Suspend Ayesha Khan" }),
  ).not.toBeInTheDocument(); // not your own account
  type("Search accounts", "ravi");
  click("Search");
  await screen.findByRole("button", { name: "Suspend Ravi Kumar" });
  click("Suspend Ravi Kumar");
  type("Reason (kept in the audit log)", "Fake documents");
  click("Suspend account");

  await waitFor(() =>
    expect(sentBody(fetchMock, "/api/admin/users/7/suspend")).toEqual({
      reason: "Fake documents",
    }),
  );
  await screen.findByRole("button", { name: "Activate Ravi Kumar" });
  click("Activate Ravi Kumar"); // the reason given for suspending is not reused
  await waitFor(() =>
    expect(sentBody(fetchMock, "/api/admin/users/7/activate")).toEqual({
      reason: "",
    }),
  );
});

test("admins see every booking with both people in it", async () => {
  fakeApi({
    ...AS_ADMIN,
    "GET /api/admin/bookings": () =>
      Response.json([
        {
          id: 41,
          status: "accepted",
          listing_id: 11,
          service_title: "Ceiling fan installation",
          pricing_model: "fixed",
          starts_at: "2026-12-21T04:30:00Z",
          ends_at: "2026-12-21T05:30:00Z",
          units: 1,
          unit_price_paise: 49900,
          price_lines: [{ label: "Fixed price", amount_paise: 49900 }],
          total_paise: 49900,
          provider_earning_paise: 44910,
          address_text: "Flat 4, Jaipur, Rajasthan 302001",
          notes: "",
          customer_name: "Imran Shah",
          provider: {
            id: 5,
            display_name: "Ravi Electricals",
            title: "Licensed electrician",
            years_experience: 8,
            verified_on: "2026-12-01",
          },
          events: [],
          actions: ["cancel"],
          viewer: "admin",
        },
      ]),
  });
  visit("/admin/bookings");

  expect(
    await screen.findByText(/Imran Shah → Ravi Electricals/),
  ).toBeInTheDocument();
  expect(
    screen.getByRole("link", { name: "Ceiling fan installation" }),
  ).toHaveAttribute("href", "/bookings/41");
  expect(screen.getByText("₹499")).toBeInTheDocument();
});

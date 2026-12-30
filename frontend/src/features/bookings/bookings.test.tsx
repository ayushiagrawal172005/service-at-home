import { screen, waitFor } from "@testing-library/react";
import { expect, test } from "vitest";
import {
  apiError,
  AYESHA,
  click,
  fakeApi,
  sentBody,
  type,
  visit,
} from "../../test/app";

const FAN_INSTALLATION = {
  id: 11,
  title: "Ceiling fan installation",
  description: "I fit one ceiling fan, including the wiring and a final test.",
  pricing_model: "fixed",
  price_paise: 49900,
  min_units: 1,
  max_units: 1,
  duration_minutes: 60,
  city: "Jaipur",
  category: { id: 3, name: "Electricians", slug: "electricians" },
  provider: {
    id: 5,
    display_name: "Ravi Electricals",
    title: "Licensed electrician",
    years_experience: 8,
    verified_on: "2026-12-01",
  },
};

const HOME = {
  id: 7,
  label: "Home",
  line1: "Flat 4, Shanti Apartments",
  line2: "",
  city: "Jaipur",
  state: "Rajasthan",
  pincode: "302001",
};

const QUOTE = {
  units: 1,
  unit_price_paise: 49900,
  lines: [{ label: "Fixed price", amount_paise: 49900 }],
  total_paise: 49900,
  starts_at: "2026-12-21T04:30:00Z",
  ends_at: "2026-12-21T05:30:00Z",
};

const BOOKING = {
  id: 41,
  status: "pending",
  listing_id: 11,
  service_title: "Ceiling fan installation",
  pricing_model: "fixed",
  starts_at: "2026-12-21T04:30:00Z",
  ends_at: "2026-12-21T05:30:00Z",
  units: 1,
  unit_price_paise: 49900,
  price_lines: QUOTE.lines,
  total_paise: 49900,
  provider_earning_paise: null,
  address_text: "Flat 4, Shanti Apartments, Jaipur, Rajasthan 302001",
  notes: "Please bring a ladder.",
  customer_name: "Ayesha Khan",
  provider: FAN_INSTALLATION.provider,
  events: [
    {
      from_status: null,
      to_status: "pending",
      party: "customer",
      note: "",
      at: "2026-12-14T04:30:00Z",
    },
  ],
  actions: ["cancel"],
  viewer: "customer",
};

const FOR_PROVIDER = {
  ...BOOKING,
  provider_earning_paise: 44910,
  actions: ["accept", "reject", "cancel"],
  viewer: "provider",
};

const PROVIDER = {
  id: 5,
  display_name: "Ravi Electricals",
  title: "Licensed electrician",
  years_experience: 8,
  city: "Jaipur",
  bio: "Wiring, fans and lights for homes across Jaipur.",
  status: "verified",
  verification_note: "",
  verified_on: "2026-12-01",
};

const BOOK_PAGE = "/services/11/book?start=2026-12-21T10%3A00&units=1";
const LOGGED_IN = { "GET /api/auth/me": () => Response.json(AYESHA) };
const BOOKING_FORM = {
  ...LOGGED_IN,
  "GET /api/services/11": () => Response.json(FAN_INSTALLATION),
  "GET /api/users/addresses": () => Response.json([HOME]),
  "POST /api/bookings/quote": () => Response.json(QUOTE),
};

test("a customer reviews the price and sends a booking request", async () => {
  const fetchMock = fakeApi({
    ...BOOKING_FORM,
    "POST /api/bookings": () => Response.json(BOOKING, { status: 201 }),
    "GET /api/bookings/41": () => Response.json(BOOKING),
  });
  visit(BOOK_PAGE);

  const breakdown = await screen.findByRole("region", {
    name: "Price breakdown",
  });
  expect(breakdown).toHaveTextContent("Total₹499");
  expect(screen.getByLabelText("Address")).toHaveTextContent(
    "Home — Flat 4, Shanti Apartments, Jaipur",
  );
  type("Notes for the provider (optional)", "Please bring a ladder.");
  click("Send booking request");

  expect(await screen.findByText(/Request sent/)).toBeInTheDocument();
  expect(
    screen.getByRole("heading", { name: "Ceiling fan installation" }),
  ).toBeInTheDocument();
  expect(sentBody(fetchMock, "/api/bookings")).toMatchObject({
    listing_id: 11,
    units: 1,
    address_id: 7,
    notes: "Please bring a ladder.",
  });
});

test("a visitor logs in first and comes back to the same booking", async () => {
  fakeApi({
    ...BOOKING_FORM,
    "GET /api/auth/me": () => apiError(401, "You are not logged in."),
    "POST /api/auth/login": () => Response.json(AYESHA),
  });
  visit(BOOK_PAGE);

  await screen.findByLabelText("Email or mobile number");
  type("Email or mobile number", "ayesha@example.com");
  type("Password", "StrongPass1");
  click("Log in");

  expect(
    await screen.findByRole("heading", { name: "Request a booking" }),
  ).toBeInTheDocument();
  expect(screen.getByLabelText("Start")).toHaveValue("2026-12-21T10:00");
});

test("a refused time is explained beside the start field", async () => {
  fakeApi({
    ...BOOKING_FORM,
    "POST /api/bookings": () =>
      apiError(
        409,
        "The provider is already booked at this time. Choose another time.",
        "starts_at",
      ),
  });
  visit(BOOK_PAGE);

  await screen.findByRole("region", { name: "Price breakdown" });
  click("Send booking request");

  expect(
    await screen.findByText(/already booked at this time/),
  ).toBeInTheDocument();
});

test("a customer without a saved address is asked to add one", async () => {
  fakeApi({
    ...BOOKING_FORM,
    "GET /api/users/addresses": () => Response.json([]),
  });
  visit(BOOK_PAGE);

  expect(
    await screen.findByRole("link", { name: "Add an address" }),
  ).toHaveAttribute("href", "/account/addresses");
  expect(
    screen.getByRole("button", { name: "Send booking request" }),
  ).toBeDisabled();
});

test("a customer cancels a booking with a reason", async () => {
  const fetchMock = fakeApi({
    ...LOGGED_IN,
    "GET /api/bookings/41": () => Response.json(BOOKING),
    "PUT /api/bookings/41/cancel": () =>
      Response.json({ ...BOOKING, status: "cancelled", actions: [] }),
  });
  visit("/bookings/41");

  await screen.findByRole("button", { name: "Cancel booking" });
  click("Cancel booking");
  type("Reason (optional)", "Plans changed");
  click("Cancel booking");

  await waitFor(() =>
    expect(sentBody(fetchMock, "/api/bookings/41/cancel")).toEqual({
      reason: "Plans changed",
    }),
  );
  expect(screen.getByText("Requested by the customer")).toBeInTheDocument();
  expect(screen.queryByText("You earn")).not.toBeInTheDocument();
});

test("customers filter their bookings by status", async () => {
  fakeApi({
    ...LOGGED_IN,
    "GET /api/bookings?as=customer": () =>
      Response.json([
        BOOKING,
        {
          ...BOOKING,
          id: 42,
          service_title: "Tap repair",
          status: "completed",
        },
      ]),
  });
  visit("/bookings");

  expect(await screen.findByText("Tap repair")).toBeInTheDocument();
  click("Completed (1)");

  expect(screen.getByText("Tap repair")).toBeInTheDocument();
  expect(
    screen.queryByText("Ceiling fan installation"),
  ).not.toBeInTheDocument();
});

test("a provider sees their numbers and accepts a new request", async () => {
  const fetchMock = fakeApi({
    ...LOGGED_IN,
    "GET /api/providers/me": () => Response.json(PROVIDER),
    "GET /api/bookings?as=provider": () =>
      Response.json([
        FOR_PROVIDER,
        { ...FOR_PROVIDER, id: 40, status: "completed", actions: [] },
      ]),
    "PUT /api/bookings/41/accept": () =>
      Response.json({ ...FOR_PROVIDER, status: "accepted" }),
  });
  visit("/provider/bookings");

  const newRequests = await screen.findByText("New requests");
  expect(newRequests.nextElementSibling).toHaveTextContent("1");
  expect(screen.getByText("Earned").nextElementSibling).toHaveTextContent(
    "₹449.10",
  );
  click("Accept");

  await waitFor(() =>
    expect(sentBody(fetchMock, "/api/bookings/41/accept")).toEqual({
      reason: "",
    }),
  );
});

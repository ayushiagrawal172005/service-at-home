import { fireEvent, screen, waitFor } from "@testing-library/react";
import { expect, test } from "vitest";
import { AYESHA, click, fakeApi, sentBody, type, visit } from "../../test/app";

const ELECTRICIANS = {
  id: 3,
  name: "Electricians",
  slug: "electricians",
  description: "",
  subcategories: [],
};

const HOME_REPAIR = {
  id: 2,
  name: "Home Maintenance & Repair",
  slug: "home-maintenance-repair",
  description: "Electricians, plumbers and other everyday fixes.",
  subcategories: [ELECTRICIANS],
};

const SETTINGS = {
  title: "Ceiling fan installation",
  description: "I fit one ceiling fan, including the wiring and a final test.",
  pricing_model: "fixed",
  price_paise: 49900,
  min_units: 1,
  max_units: 1,
  duration_minutes: 90,
  city: "Jaipur",
};

const FAN_INSTALLATION = {
  id: 11,
  ...SETTINGS,
  category: { id: 3, name: "Electricians", slug: "electricians" },
  provider: {
    id: 5,
    display_name: "Ravi Electricals",
    title: "Licensed electrician",
    years_experience: 8,
    verified_on: "2026-12-01",
  },
};

const OWN_FAN_INSTALLATION = {
  ...FAN_INSTALLATION,
  is_active: true,
  is_visible: true,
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

const LOGGED_IN = { "GET /api/auth/me": () => Response.json(AYESHA) };

function results(items: unknown[]) {
  return () => Response.json({ items, total: items.length, page: 1, pages: 1 });
}

test("customers search by keyword and city, then filter by price", async () => {
  const fetchMock = fakeApi({
    "GET /api/services?q=fan&city=Jaipur": results([FAN_INSTALLATION]),
    "GET /api/services?q=fan&city=Jaipur&min_price_paise=100000&sort=recommended":
      results([]),
  });
  visit("/search?q=fan&city=Jaipur");

  const card = await screen.findByRole("link", {
    name: "Ceiling fan installation",
  });
  expect(card).toHaveAttribute("href", "/services/11");
  expect(screen.getByText("1 service found")).toBeInTheDocument();
  expect(screen.getByText("Takes about 1 hour 30 minutes")).toBeInTheDocument();

  type("Min price", "1000");
  click("Apply filters");

  expect(
    await screen.findByText("No services match your search"),
  ).toBeInTheDocument();
  expect(fetchMock).toHaveBeenCalledWith(
    "/api/services?q=fan&city=Jaipur&min_price_paise=100000&sort=recommended",
    expect.anything(),
  );
});

/** A fake quote for an hourly service at ₹250 an hour, for the hours the app asked for. */
function hourlyQuote(request?: RequestInit) {
  const { units, starts_at } = JSON.parse(String(request?.body)) as {
    units: number;
    starts_at: string;
  };
  return Response.json({
    units,
    unit_price_paise: 25000,
    lines: [{ label: `${units} hours × ₹250`, amount_paise: units * 25000 }],
    total_paise: units * 25000,
    starts_at,
    ends_at: starts_at,
  });
}

test("a service page shows the full price for the chosen hours", async () => {
  const fetchMock = fakeApi({
    "GET /api/services/12": () =>
      Response.json({
        ...FAN_INSTALLATION,
        id: 12,
        title: "Electrician by the hour",
        pricing_model: "hourly",
        price_paise: 25000,
        min_units: 2,
        max_units: 6,
        duration_minutes: null,
      }),
    "POST /api/bookings/quote": hourlyQuote,
  });
  visit("/services/12");

  expect(await screen.findByText("2 hours × ₹250")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("How many hours"), {
    target: { value: "5" },
  });

  expect(await screen.findByText("5 hours × ₹250")).toBeInTheDocument();
  const breakdown = screen.getByRole("region", { name: "Price breakdown" });
  expect(breakdown).toHaveTextContent("Total₹1,250");
  expect(sentBody(fetchMock, "/api/bookings/quote")).toMatchObject({
    listing_id: 12,
    units: 2,
  });
  expect(screen.getByRole("link", { name: "View profile" })).toHaveAttribute(
    "href",
    "/providers/5",
  );
  expect(
    screen.getByRole("link", { name: "Request booking" }).getAttribute("href"),
  ).toMatch(/^\/services\/12\/book\?start=.+&units=5$/);
});

test("a provider adds a fixed-price service", async () => {
  const fetchMock = fakeApi({
    ...LOGGED_IN,
    "GET /api/categories": () => Response.json([HOME_REPAIR]),
    "GET /api/providers/me": () => Response.json(PROVIDER),
    "GET /api/services/mine": () => Response.json([OWN_FAN_INSTALLATION]),
    "POST /api/services": () =>
      Response.json(OWN_FAN_INSTALLATION, { status: 201 }),
  });
  visit("/provider/listings/new");

  await screen.findByRole("option", { name: "Electricians" });
  expect(screen.getByLabelText("City")).toHaveValue("Jaipur");
  fireEvent.change(screen.getByLabelText("Category"), {
    target: { value: "3" },
  });
  type("Title", SETTINGS.title);
  type("Description", SETTINGS.description);
  fireEvent.click(screen.getByRole("radio", { name: /Fixed price/ }));
  type("Price for the job", "499");
  fireEvent.change(screen.getByLabelText("How long the job takes"), {
    target: { value: "90" },
  });
  click("Add service");

  expect(await screen.findByText("Live")).toBeInTheDocument();
  expect(sentBody(fetchMock, "/api/services")).toEqual({
    ...SETTINGS,
    category_id: 3,
    is_active: true,
  });
});

test("a provider edits a service without losing its category", async () => {
  const fetchMock = fakeApi({
    ...LOGGED_IN,
    "GET /api/categories": () => Response.json([HOME_REPAIR]),
    "GET /api/providers/me": () => Response.json(PROVIDER),
    "GET /api/services/mine": () => Response.json([OWN_FAN_INSTALLATION]),
    "PUT /api/services/11": () => Response.json(OWN_FAN_INSTALLATION),
  });
  visit("/provider/listings/11/edit");

  expect(await screen.findByLabelText("Category")).toHaveValue("3");
  expect(screen.getByLabelText("How long the job takes")).toHaveValue("90");
  type("Price for the job", "550");
  click("Save changes");

  await waitFor(() =>
    expect(sentBody(fetchMock, "/api/services/11")).toEqual({
      ...SETTINGS,
      price_paise: 55000,
      category_id: 3,
      is_active: true,
    }),
  );
});

test("a provider pauses a service", async () => {
  const fetchMock = fakeApi({
    ...LOGGED_IN,
    "GET /api/providers/me": () => Response.json(PROVIDER),
    "GET /api/services/mine": () => Response.json([OWN_FAN_INSTALLATION]),
    "PUT /api/services/11": () =>
      Response.json({ ...OWN_FAN_INSTALLATION, is_active: false }),
  });
  visit("/provider/listings");

  fireEvent.click(
    await screen.findByRole("button", {
      name: "Pause Ceiling fan installation",
    }),
  );

  await waitFor(() =>
    expect(sentBody(fetchMock, "/api/services/11")).toEqual({
      ...SETTINGS,
      category_id: 3,
      is_active: false,
    }),
  );
});

test("an unverified provider is told customers cannot see them yet", async () => {
  fakeApi({
    ...LOGGED_IN,
    "GET /api/providers/me": () =>
      Response.json({ ...PROVIDER, status: "pending", verified_on: null }),
    "GET /api/services/mine": () => Response.json([]),
  });
  visit("/provider/listings");

  expect(
    await screen.findByText(
      "Customers will see your services once our team has verified you.",
    ),
  ).toBeInTheDocument();
  expect(await screen.findByText("No services yet")).toBeInTheDocument();
});

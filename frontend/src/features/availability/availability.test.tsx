import { fireEvent, screen, waitFor } from "@testing-library/react";
import { expect, test } from "vitest";
import { AYESHA, click, fakeApi, sentBody, type, visit } from "../../test/app";

const PROVIDER = {
  id: 5,
  display_name: "Meera Home Care",
  title: "Registered nurse",
  years_experience: 9,
  city: "Jaipur",
  bio: "Post-surgery care and elderly care at home.",
  status: "verified",
  verification_note: "",
  verified_on: "2026-12-01",
};

const NO_HOURS = {
  hours: [],
  min_notice_hours: 2,
  max_advance_days: 90,
  blocked: [],
};

const WEDDING = {
  id: 7,
  starts_at: "2026-12-24T18:30:00Z",
  ends_at: "2026-12-26T18:30:00Z",
  reason: "Family wedding",
};

const AS_PROVIDER = {
  "GET /api/auth/me": () => Response.json(AYESHA),
  "GET /api/providers/me": () => Response.json(PROVIDER),
};

test("a provider sets their working week", async () => {
  const fetchMock = fakeApi({
    ...AS_PROVIDER,
    "GET /api/providers/availability": () => Response.json(NO_HOURS),
    "PUT /api/providers/availability": () => Response.json(NO_HOURS),
  });
  visit("/provider/availability");

  expect(
    await screen.findByText(
      "Customers cannot book you until you set your working hours.",
    ),
  ).toBeInTheDocument();
  click("Add hours on Monday");
  type("Monday until", "17:00");
  click("Add hours on Tuesday");
  click("Remove Tuesday 09:00 to 18:00");
  fireEvent.change(screen.getByLabelText("Minimum notice"), {
    target: { value: "4" },
  });
  click("Save working hours");

  expect(await screen.findByText("Working hours saved.")).toBeInTheDocument();
  expect(sentBody(fetchMock, "/api/providers/availability")).toEqual({
    hours: [{ weekday: 0, starts: "09:00", ends: "17:00" }],
    min_notice_hours: 4,
    max_advance_days: 90,
  });
});

test("a provider blocks time off and removes it again", async () => {
  const fetchMock = fakeApi({
    ...AS_PROVIDER,
    "GET /api/providers/availability": () =>
      Response.json({ ...NO_HOURS, blocked: [WEDDING] }),
    "POST /api/providers/availability/blocks": () =>
      Response.json(WEDDING, { status: 201 }),
    "DELETE /api/providers/availability/blocks/7": () =>
      new Response(null, { status: 204 }),
  });
  visit("/provider/availability");

  expect(await screen.findByText("Family wedding")).toBeInTheDocument();
  type("Away from", "2026-12-25T00:00");
  type("Back on", "2026-12-27T00:00");
  type("Reason (only you see this)", "Family wedding");
  click("Block this time");
  click("Remove");

  await waitFor(() =>
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/providers/availability/blocks/7",
      expect.objectContaining({ method: "DELETE" }),
    ),
  );
  expect(sentBody(fetchMock, "/api/providers/availability/blocks")).toEqual({
    starts_at: new Date("2026-12-25T00:00").toISOString(),
    ends_at: new Date("2026-12-27T00:00").toISOString(),
    reason: "Family wedding",
  });
});

test("customers see a provider's working hours on their profile", async () => {
  fakeApi({
    "GET /api/providers/5": () => Response.json(PROVIDER),
    "GET /api/providers/5/availability": () =>
      Response.json({
        ...NO_HOURS,
        hours: [
          { weekday: 0, starts: "09:00:00", ends: "18:00:00" },
          { weekday: 5, starts: "20:00:00", ends: "08:00:00" },
        ],
      }),
  });
  visit("/providers/5");

  const card = await screen.findByRole("heading", { name: "Working hours" });
  const section = card.closest("section")!;

  expect(section).toHaveTextContent("Monday9:00 am – 6:00 pm");
  expect(section).toHaveTextContent("Saturday8:00 pm – 8:00 am");
  expect(section).toHaveTextContent("SundayClosed");
  expect(section).toHaveTextContent("Book at least 2 hours ahead");
});

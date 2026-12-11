import { fireEvent, screen } from "@testing-library/react";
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

const HOME = {
  id: 7,
  label: "Home",
  line1: "12 MG Road",
  line2: "",
  city: "Jaipur",
  state: "Rajasthan",
  pincode: "302001",
};

const LOGGED_IN = { "GET /api/auth/me": () => Response.json(AYESHA) };

test("the account area opens on the profile page", async () => {
  fakeApi(LOGGED_IN);
  visit("/account");

  expect(
    await screen.findByRole("heading", { name: "Personal details" }),
  ).toBeInTheDocument();
  expect(screen.getByLabelText("Email")).toBeDisabled();
});

test("a user updates their name", async () => {
  const fetchMock = fakeApi({
    ...LOGGED_IN,
    "PUT /api/users/profile": () =>
      Response.json({ ...AYESHA, full_name: "Ayesha K. Khan" }),
  });
  visit("/account/profile");

  await screen.findByLabelText("Full name");
  type("Full name", "Ayesha K. Khan");
  click("Save changes");

  expect(
    await screen.findByText("Your details have been saved."),
  ).toBeInTheDocument();
  expect(sentBody(fetchMock, "/api/users/profile")).toEqual({
    full_name: "Ayesha K. Khan",
    city: "Jaipur",
  });
});

test("saved addresses are listed and can be removed", async () => {
  let saved = [HOME];
  fakeApi({
    ...LOGGED_IN,
    "GET /api/users/addresses": () => Response.json(saved),
    "DELETE /api/users/addresses/7": () => {
      saved = [];
      return new Response(null, { status: 204 });
    },
  });
  visit("/account/addresses");

  expect(
    await screen.findByText("12 MG Road, Jaipur, Rajasthan 302001"),
  ).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Remove Home" }));

  expect(await screen.findByText(/No saved addresses yet/)).toBeInTheDocument();
});

test("a problem with a new address is shown next to its field", async () => {
  fakeApi({
    ...LOGGED_IN,
    "GET /api/users/addresses": () => Response.json([]),
    "POST /api/users/addresses": () =>
      apiError(422, "Enter a valid 6-digit PIN code.", "pincode"),
  });
  visit("/account/addresses");

  await screen.findByLabelText("Label");
  type("Label", "Home");
  type("House / flat and street", "12 MG Road");
  type("City", "Jaipur");
  type("State", "Rajasthan");
  type("PIN code", "012345");
  click("Save address");

  expect(
    await screen.findByText("Enter a valid 6-digit PIN code."),
  ).toBeInTheDocument();
  expect(screen.getByLabelText("PIN code")).toHaveAttribute(
    "aria-invalid",
    "true",
  );
});

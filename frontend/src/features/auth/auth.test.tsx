import { fireEvent, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { apiError, fakeApi, visit } from "../../test/app";

const AYESHA = {
  id: 1,
  full_name: "Ayesha Khan",
  email: "ayesha@example.com",
  phone: "9876543210",
  city: "Jaipur",
  roles: ["customer"],
};

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function click(button: string) {
  fireEvent.click(screen.getByRole("button", { name: button }));
}

test("a visitor logs in and sees their account in the header", async () => {
  const fetchMock = fakeApi({
    "POST /api/auth/login": () => Response.json(AYESHA),
  });
  visit("/login");

  type("Email or mobile number", "ayesha@example.com");
  type("Password", "StrongPass1");
  click("Log in");

  expect(
    await screen.findByRole("button", { name: /Ayesha/ }),
  ).toBeInTheDocument();
  expect(
    await screen.findByRole("heading", { name: /Trusted professionals/ }),
  ).toBeInTheDocument();
  const [, request] = fetchMock.mock.calls.find(
    ([path]) => path === "/api/auth/login",
  )!;
  expect(JSON.parse(String(request?.body))).toEqual({
    identifier: "ayesha@example.com",
    password: "StrongPass1",
  });
});

test("a failed log in shows the server's message", async () => {
  fakeApi({
    "POST /api/auth/login": () =>
      apiError(401, "The email, mobile number or password is incorrect."),
  });
  visit("/login");

  type("Email or mobile number", "ayesha@example.com");
  type("Password", "WrongPass1");
  click("Log in");

  expect(await screen.findByRole("alert")).toHaveTextContent(
    "The email, mobile number or password is incorrect.",
  );
});

test("sign up shows a problem next to the field it concerns", async () => {
  fakeApi({
    "POST /api/auth/register": () =>
      apiError(
        409,
        "An account with this email address already exists.",
        "email",
      ),
  });
  visit("/signup");

  type("Full name", "Ayesha Khan");
  type("Email", "ayesha@example.com");
  type("Mobile number", "9876543210");
  type("City", "Jaipur");
  type("Password", "StrongPass1");
  click("Create account");

  expect(
    await screen.findByText(
      "An account with this email address already exists.",
    ),
  ).toBeInTheDocument();
  expect(screen.getByLabelText("Email")).toHaveAttribute(
    "aria-invalid",
    "true",
  );
});

test("account pages ask visitors to log in first", async () => {
  fakeApi();
  visit("/account/security");

  expect(
    await screen.findByRole("heading", { name: "Welcome back" }),
  ).toBeInTheDocument();
});

test("changing the password checks that both new passwords match", async () => {
  const fetchMock = fakeApi({
    "GET /api/auth/me": () => Response.json(AYESHA),
  });
  visit("/account/security");

  await screen.findByLabelText("Current password");
  type("Current password", "StrongPass1");
  type("New password", "NewStrongPass2");
  type("Confirm new password", "Different3");
  click("Change password");

  expect(
    screen.getByText("The two passwords do not match."),
  ).toBeInTheDocument();
  expect(
    fetchMock.mock.calls.some(([path]) => path === "/api/auth/change-password"),
  ).toBe(false);
});

test("a logged-in user can log out from the header menu", async () => {
  fakeApi({
    "GET /api/auth/me": () => Response.json(AYESHA),
    "POST /api/auth/logout": () => new Response(null, { status: 204 }),
  });
  visit("/");

  fireEvent.click(await screen.findByRole("button", { name: /Ayesha/ }));
  fireEvent.click(screen.getByRole("menuitem", { name: "Log out" }));

  expect(
    await screen.findByRole("link", { name: "Sign up" }),
  ).toBeInTheDocument();
});

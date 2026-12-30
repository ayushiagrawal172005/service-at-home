import { expect, test } from "@playwright/test";
import {
  PASSWORD,
  adminWindow,
  logIn,
  newPerson,
  newWindow,
  signUp,
} from "./support";

test("people who are not admins cannot open admin pages", async ({ page }) => {
  await signUp(page, newPerson("Neha Gupta"));

  await page.goto("/admin/users");

  await expect(
    page.getByRole("heading", { name: "Administrators only" }),
  ).toBeVisible();
});

test("an admin suspends an account and activates it again", async ({
  browser,
}) => {
  const sunil = newPerson("Sunil Meena");
  const account = await newWindow(browser);
  await signUp(account, sunil);
  const admin = await adminWindow(browser);
  await admin.goto("/admin/users");
  await admin.getByLabel("Search accounts").fill(sunil.email);
  await admin.getByRole("button", { name: "Search" }).click();

  await admin.getByRole("button", { name: "Suspend Sunil Meena" }).click();
  await admin
    .getByLabel("Reason (kept in the audit log)")
    .fill("Complaints from customers");
  await admin.getByRole("button", { name: "Suspend account" }).click();
  await expect(admin.getByText("Suspended", { exact: true })).toBeVisible();
  await account.goto("/login");
  await account.getByLabel("Email or mobile number").fill(sunil.email);
  await account.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await account.getByRole("button", { name: "Log in" }).click();
  await expect(account.getByText("This account is suspended")).toBeVisible();

  await admin.getByRole("button", { name: "Activate Sunil Meena" }).click();
  await expect(
    admin.getByRole("button", { name: "Suspend Sunil Meena" }),
  ).toBeVisible();
  await logIn(account, sunil.email);
  await expect(account.getByRole("button", { name: "Sunil" })).toBeVisible();
});

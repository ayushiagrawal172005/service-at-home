import { expect, test } from "@playwright/test";
import { PASSWORD, logIn, newPerson, signUp } from "./support";

test("sign up, log out and log in again with the mobile number", async ({
  page,
}) => {
  const ayesha = newPerson("Ayesha Khan");

  await page.goto("/signup");
  await page.getByLabel("Full name").fill(ayesha.name);
  await page.getByLabel("Email").fill(ayesha.email);
  await page.getByLabel("Mobile number").fill(ayesha.phone);
  await page.getByLabel("City").fill("Jaipur");
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByRole("button", { name: "Ayesha" }).click();
  await page.getByRole("menuitem", { name: "Log out" }).click();
  await expect(page.getByRole("link", { name: "Sign up" })).toBeVisible();

  await logIn(page, `+91 ${ayesha.phone}`);
  await expect(page.getByRole("button", { name: "Ayesha" })).toBeVisible();
});

test("add and remove saved addresses", async ({ page }) => {
  await signUp(page, newPerson("Imran Shah"));
  await page.goto("/account/addresses");

  for (const [label, street, pincode] of [
    ["Home", "12 MG Road", "302001"],
    ["Office", "5 Tonk Road", "302015"],
  ]) {
    await page.getByLabel("Label").fill(label);
    await page.getByLabel("House / flat and street").fill(street);
    await page.getByLabel("City").fill("Jaipur");
    await page.getByLabel("State").fill("Rajasthan");
    await page.getByLabel("PIN code").fill(pincode);
    await page.getByRole("button", { name: "Save address" }).click();
    await expect(
      page.getByText(`${street}, Jaipur, Rajasthan ${pincode}`),
    ).toBeVisible();
  }
  await page.getByRole("button", { name: "Remove Office" }).click();
  await page.reload();

  await expect(
    page.getByText("12 MG Road, Jaipur, Rajasthan 302001"),
  ).toBeVisible();
  await expect(page.getByText("5 Tonk Road")).toHaveCount(0);
});

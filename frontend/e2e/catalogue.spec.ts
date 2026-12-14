import { expect, test } from "@playwright/test";
import {
  adminWindow,
  approve,
  becomeProvider,
  newPerson,
  newWindow,
  signUp,
} from "./support";

test("an admin adds a category and disables another; visitors see the change", async ({
  browser,
  page,
}) => {
  const admin = await adminWindow(browser);
  await admin.goto("/admin/categories");
  await admin.getByLabel("Name").fill("Garden care");
  await admin
    .getByLabel("Inside")
    .selectOption({ label: "Home Maintenance & Repair" });
  await admin.getByRole("button", { name: "Add category" }).click();
  await expect(admin.getByText("Garden care was added.")).toBeVisible();
  await admin
    .getByRole("button", { name: "Disable Food & Hospitality" })
    .click();
  await expect(
    admin.getByRole("button", { name: "Enable Food & Hospitality" }),
  ).toBeVisible();

  await page.goto("/");
  await expect(
    page.getByRole("link", { name: "Food & Hospitality" }),
  ).toHaveCount(0);
  await page.goto("/categories/home-maintenance-repair");
  await expect(page.getByText("Garden care")).toBeVisible();
});

test("a provider lists a service; a customer finds it and sees its price", async ({
  browser,
  page,
}) => {
  const provider = await newWindow(browser);
  await signUp(provider, newPerson("Kavya Joshi"));
  await approve(browser, await becomeProvider(provider, "Kavya Electricals"));
  await provider.goto("/provider/listings");
  await provider.getByRole("link", { name: "Add a service" }).click();
  await provider.getByLabel("Category").selectOption({ label: "Electricians" });
  await provider.getByLabel("Title").fill("Inverter and battery check");
  await provider
    .getByLabel("Description")
    .fill("Checking inverter wiring, battery water and load.");
  await provider.getByText("By the hour", { exact: true }).click();
  await provider.getByLabel("Fewest hours").fill("2");
  await provider.getByLabel("Most hours").fill("6");
  await provider.getByLabel("Price per hour").fill("350");
  await provider.getByRole("button", { name: "Add service" }).click();
  await expect(
    provider.getByRole("heading", { name: "Inverter and battery check" }),
  ).toBeVisible();

  await page.goto("/");
  await page.getByLabel("What do you need?").fill("inverter");
  await page.getByLabel("City").fill("Jaipur");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByRole("link", { name: "Inverter and battery check" }).click();
  const price = page.getByRole("region", { name: "Price breakdown" });
  await expect(price).toContainText("2 hours × ₹350");
  await page.getByLabel("How many hours").selectOption("4");

  await expect(price).toContainText("4 hours × ₹350");
  await expect(price).toContainText("₹1,400");
});

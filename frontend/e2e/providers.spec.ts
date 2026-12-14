import { expect, test } from "@playwright/test";
import {
  adminWindow,
  approve,
  becomeProvider,
  newPerson,
  newWindow,
  nextWeekAt,
  signUp,
} from "./support";

test("become a provider, get approved and appear publicly", async ({
  browser,
  page,
}) => {
  await signUp(page, newPerson("Meera Sharma"));
  await page.goto("/");
  await page.getByRole("link", { name: "Become a provider" }).click();
  await page.getByLabel("Name customers see").fill("Meera Home Nursing");
  await page.getByLabel("Professional title").fill("Registered nurse (GNM)");
  await page.getByLabel("Years of experience").fill("9");
  await page
    .getByLabel("About your work")
    .fill("Post-surgery care and elderly care at home.");
  await page.getByRole("button", { name: "Submit for verification" }).click();
  await expect(page.getByText("Waiting for verification")).toBeVisible();

  const admin = await adminWindow(browser);
  await admin.goto("/admin/providers");
  await admin
    .getByRole("button", { name: "Approve Meera Home Nursing" })
    .click();
  await expect(
    admin.getByText("Meera Home Nursing", { exact: true }),
  ).toHaveCount(0);

  await page.reload();
  await expect(page.getByText("You are verified")).toBeVisible();
  await page.getByRole("link", { name: "View your public profile" }).click();
  const visitor = await newWindow(browser);
  await visitor.goto(page.url());
  await expect(
    visitor.getByRole("heading", { name: "Meera Home Nursing" }),
  ).toBeVisible();
});

test("set working hours and block time off; customers see them", async ({
  browser,
  page,
}) => {
  await signUp(page, newPerson("Asha Verma"));
  const providerId = await becomeProvider(page, "Asha Night Care");
  await approve(browser, providerId);
  await page.goto("/provider/availability");
  for (const day of ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]) {
    await page.getByRole("button", { name: `Add hours on ${day}` }).click();
  }
  await page.getByRole("button", { name: "Save working hours" }).click();
  await expect(page.getByText("Working hours saved.")).toBeVisible();
  await page.getByLabel("Away from").fill(nextWeekAt(0));
  await page.getByLabel("Back on").fill(nextWeekAt(23));
  await page.getByLabel("Reason (only you see this)").fill("Family wedding");
  await page.getByRole("button", { name: "Block this time" }).click();
  await expect(page.getByText("Family wedding")).toBeVisible();

  const visitor = await newWindow(browser);
  await visitor.goto(`/providers/${providerId}`);
  const hours = visitor
    .locator("section")
    .filter({ has: visitor.getByRole("heading", { name: "Working hours" }) });
  await expect(hours).toContainText("Monday");
  await expect(hours).toContainText("Away");
  await expect(visitor.getByText("Family wedding")).toHaveCount(0);
});

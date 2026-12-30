import { expect, test } from "@playwright/test";
import {
  api,
  newPerson,
  nextWeekAt,
  signUp,
  verifiedProvider,
} from "./support";

test("a customer books, the provider accepts and completes the work", async ({
  browser,
  page,
}) => {
  const { provider, listingId } = await verifiedProvider(
    browser,
    "Ravi Electricals",
  );
  await signUp(page, newPerson("Ayesha Khan"));
  await api(page, "POST", "/api/users/addresses", {
    label: "Home",
    line1: "Flat 4, Shanti Apartments",
    line2: "",
    city: "Jaipur",
    state: "Rajasthan",
    pincode: "302001",
  });

  await page.goto(`/services/${listingId}`);
  await page.getByLabel("Start").fill(nextWeekAt(10));
  await page.getByRole("link", { name: "Request booking" }).click();
  await expect(
    page.getByRole("region", { name: "Price breakdown" }),
  ).toContainText("₹499");
  await page.getByRole("button", { name: "Send booking request" }).click();
  await expect(page.getByText("Request sent.")).toBeVisible();

  await provider.goto("/provider/bookings");
  const request = provider.locator("li").filter({ hasText: "Ayesha Khan" });
  await request.getByRole("button", { name: "Accept" }).click();
  await expect(request.getByText("Accepted")).toBeVisible();
  await request.getByRole("link").click();
  await provider.getByRole("button", { name: "Start work" }).click();
  await provider.getByRole("button", { name: "Mark as done" }).click();
  await expect(provider.getByText("Completed by the provider")).toBeVisible();

  await page.goto("/bookings");
  await expect(
    page.getByText("Completed", { exact: true }).first(),
  ).toBeVisible();
});

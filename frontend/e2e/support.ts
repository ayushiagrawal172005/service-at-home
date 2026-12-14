/** Shared steps for the end-to-end journeys. Setup that a journey is not about goes through
 * the API; what the journey is about goes through the screens, as a person would use them. */
import { type Browser, type Page, expect } from "@playwright/test";

export const PASSWORD = "StrongPass1";
export const ADMIN = {
  name: "Asha Admin",
  email: "admin@example.com",
  phone: "9000000001",
  password: PASSWORD,
};

export type Person = { name: string; email: string; phone: string };

/** Someone new, with an email and mobile number no other journey uses. */
export function newPerson(name: string): Person {
  const digits = String(Math.floor(Math.random() * 1e9)).padStart(9, "0");
  const first = name.split(" ")[0].toLowerCase();
  return { name, email: `${first}.${digits}@example.com`, phone: `8${digits}` };
}

/** A separate browser window, with its own login. */
export async function newWindow(browser: Browser): Promise<Page> {
  const context = await browser.newContext();
  return context.newPage();
}

/** Calls the API from this window as the web app does: its session cookie and anti-CSRF header. */
export async function api<T>(
  page: Page,
  method: string,
  path: string,
  data?: object,
): Promise<T> {
  const response = await page.request.fetch(path, {
    method,
    data,
    headers: { "X-CSRF-Protection": "1" },
  });
  expect(response.ok(), `${method} ${path}: ${await response.text()}`).toBe(
    true,
  );
  return response.status() === 204 ? (undefined as T) : response.json();
}

/** Opens an account and leaves this window logged in to it. */
export async function signUp(page: Page, person: Person): Promise<void> {
  await api(page, "POST", "/api/auth/register", {
    full_name: person.name,
    email: person.email,
    phone: person.phone,
    city: "Jaipur",
    password: PASSWORD,
  });
}

export async function logIn(
  page: Page,
  identifier: string,
  password = PASSWORD,
): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Email or mobile number").fill(identifier);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("button", { name: "Log in" })).toHaveCount(0);
}

export async function adminWindow(browser: Browser): Promise<Page> {
  const admin = await newWindow(browser);
  await api(admin, "POST", "/api/auth/login", {
    identifier: ADMIN.email,
    password: PASSWORD,
  });
  return admin;
}

export async function becomeProvider(
  page: Page,
  displayName: string,
): Promise<number> {
  const profile = await api<{ id: number }>(
    page,
    "POST",
    "/api/providers/profile",
    {
      display_name: displayName,
      title: "Licensed electrician",
      years_experience: 8,
      city: "Jaipur",
      bio: "Wiring, fittings and repairs for homes and shops.",
    },
  );
  return profile.id;
}

export async function approve(
  browser: Browser,
  providerId: number,
): Promise<void> {
  const admin = await adminWindow(browser);
  await api(admin, "PUT", `/api/admin/providers/${providerId}/verify`, {
    decision: "approve",
  });
  await admin.context().close();
}

/** A verified electrician working 9 to 6 every day, offering a ₹499 fan installation. */
export async function verifiedProvider(
  browser: Browser,
  displayName: string,
): Promise<{ provider: Page; person: Person; listingId: number }> {
  const provider = await newWindow(browser);
  const person = newPerson("Ravi Kumar");
  await signUp(provider, person);
  const providerId = await becomeProvider(provider, displayName);
  const hours = [0, 1, 2, 3, 4, 5, 6].map((weekday) => ({
    weekday,
    starts: "09:00",
    ends: "18:00",
  }));
  await api(provider, "PUT", "/api/providers/availability", { hours });
  const listing = await api<{ id: number }>(provider, "POST", "/api/services", {
    category_id: await electriciansCategory(provider),
    title: `Ceiling fan installation by ${displayName}`,
    description: "Fitting a new ceiling fan, including wiring checks.",
    pricing_model: "fixed",
    price_paise: 49900,
    duration_minutes: 60,
    city: "Jaipur",
  });
  await approve(browser, providerId);
  return { provider, person, listingId: listing.id };
}

async function electriciansCategory(page: Page): Promise<number> {
  type Category = { id: number; name: string; subcategories: Category[] };
  const catalogue = await api<Category[]>(page, "GET", "/api/categories");
  const electricians = catalogue
    .flatMap((category) => category.subcategories)
    .find((category) => category.name === "Electricians");
  if (!electricians)
    throw new Error("The starting catalogue has no Electricians category.");
  return electricians.id;
}

/** "2027-01-05T10:00" a week from today, as a date-and-time field takes it (Indian time). */
export function nextWeekAt(hour: number): string {
  const day = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000);
  const date = day.toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
  return `${date}T${String(hour).padStart(2, "0")}:00`;
}

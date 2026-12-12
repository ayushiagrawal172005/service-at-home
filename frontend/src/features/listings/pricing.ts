import { formatRupees } from "../../lib/money";
import type { Listing, PricingModel } from "./hooks";

type Terms = Pick<
  Listing,
  | "pricing_model"
  | "price_paise"
  | "min_units"
  | "max_units"
  | "duration_minutes"
>;

export const PRICING_MODELS: {
  value: PricingModel;
  label: string;
  hint: string;
}[] = [
  {
    value: "hourly",
    label: "By the hour",
    hint: "Customers choose how many hours",
  },
  { value: "daily", label: "By the day", hint: "For full-day work and events" },
  { value: "fixed", label: "Fixed price", hint: "One clearly defined job" },
];

/** Singular and plural names of what hourly and daily listings are booked in. */
export const UNITS = {
  hourly: ["hour", "hours"],
  daily: ["day", "days"],
} as const;

/** How long a fixed-price job can take, in minutes. */
export const JOB_DURATIONS = [
  15, 30, 45, 60, 90, 120, 180, 240, 360, 480, 720, 1440,
];

export function priceLabel(terms: Terms): { amount: string; per: string } {
  const amount = formatRupees(terms.price_paise);
  if (terms.pricing_model === "fixed") return { amount, per: "for the job" };
  return { amount, per: `per ${UNITS[terms.pricing_model][0]}` };
}

/** "Book 4 to 12 hours", or how long a fixed-price job takes. */
export function bookingTerms(terms: Terms): string {
  if (terms.pricing_model === "fixed") {
    return `Takes about ${durationText(terms.duration_minutes ?? 0)}`;
  }
  const unit = UNITS[terms.pricing_model][1];
  const { min_units: least, max_units: most } = terms;
  return least === most
    ? `Book ${least} ${unit}`
    : `Book ${least} to ${most} ${unit}`;
}

/** 90 becomes "1 hour 30 minutes". */
export function durationText(minutes: number): string {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  const parts = [];
  if (hours) parts.push(`${hours} ${hours === 1 ? "hour" : "hours"}`);
  if (rest) parts.push(`${rest} minutes`);
  return parts.join(" ");
}

/** Every number of hours or days a customer may book. */
export function unitChoices(terms: Terms): number[] {
  const count = terms.max_units - terms.min_units + 1;
  return Array.from({ length: count }, (_, index) => terms.min_units + index);
}

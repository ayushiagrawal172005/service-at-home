import { CalendarClock } from "lucide-react";
import { useState } from "react";
import { SelectField } from "../../components/ui/SelectField";
import { TextField } from "../../components/ui/TextField";
import { formError } from "../../lib/forms";
import { formatRupees } from "../../lib/money";
import { useQuote, type Listing } from "./hooks";
import { bookingTerms, priceLabel, UNITS } from "./pricing";

/** The price box beside a service: the customer picks a time and length and sees the
 * server's full breakdown. The browser never calculates a price itself. */
export function PricePanel({ listing }: { listing: Listing }) {
  const [start, setStart] = useState(tomorrowAtTen);
  const [units, setUnits] = useState(listing.min_units);
  const startsAt = new Date(start);
  const { data: quote, error } = useQuote(
    Number.isNaN(startsAt.getTime())
      ? null
      : { listing_id: listing.id, starts_at: startsAt.toISOString(), units },
  );
  const { amount, per } = priceLabel(listing);
  const problem = formError(error, []);

  return (
    <aside className="self-start rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 lg:sticky lg:top-24">
      <p>
        <span className="text-3xl font-bold text-slate-900">{amount}</span>{" "}
        <span className="text-slate-500">{per}</span>
      </p>
      <p className="mt-1 text-sm text-slate-600">{bookingTerms(listing)}</p>
      <div className="mt-6 space-y-4">
        <TextField
          label="Start"
          name="start"
          type="datetime-local"
          value={start}
          onChange={(event) => setStart(event.target.value)}
        />
        {listing.pricing_model !== "fixed" && (
          <SelectField
            label={`How many ${UNITS[listing.pricing_model][1]}`}
            name="units"
            value={units}
            onChange={(event) => setUnits(Number(event.target.value))}
          >
            {unitChoices(listing).map((count) => (
              <option key={count} value={count}>
                {count}
              </option>
            ))}
          </SelectField>
        )}
      </div>
      {problem && <p className="mt-4 text-sm text-red-600">{problem}</p>}
      {quote && !problem && (
        <section aria-label="Price breakdown" className="mt-5 text-sm">
          <dl className="space-y-2">
            {quote.lines.map((line) => (
              <div key={line.label} className="flex justify-between gap-4">
                <dt className="text-slate-600">{line.label}</dt>
                <dd className="text-slate-900">
                  {formatRupees(line.amount_paise)}
                </dd>
              </div>
            ))}
            <div className="flex justify-between gap-4 border-t border-slate-200 pt-3 text-base font-semibold text-slate-900">
              <dt>Total</dt>
              <dd>{formatRupees(quote.total_paise)}</dd>
            </div>
          </dl>
          <p className="mt-2 text-xs text-slate-500">
            Until {localTime(quote.ends_at)} · No hidden charges
          </p>
        </section>
      )}
      <button
        type="button"
        disabled
        className="mt-6 w-full rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white opacity-60"
      >
        Request booking
      </button>
      <p className="mt-3 flex items-start gap-2 text-xs text-slate-500">
        <CalendarClock className="size-4 shrink-0" aria-hidden />
        Online booking opens soon.
      </p>
    </aside>
  );
}

function unitChoices(listing: Listing): number[] {
  const count = listing.max_units - listing.min_units + 1;
  return Array.from({ length: count }, (_, index) => listing.min_units + index);
}

/** Tomorrow at 10 am, in the form a datetime-local field expects ("2026-12-20T10:00"). */
function tomorrowAtTen(): string {
  const date = new Date();
  date.setDate(date.getDate() + 1);
  date.setHours(10, 0, 0, 0);
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

function localTime(isoTime: string): string {
  return new Date(isoTime).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

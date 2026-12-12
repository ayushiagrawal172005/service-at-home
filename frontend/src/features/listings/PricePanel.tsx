import { CalendarClock } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { SelectField } from "../../components/ui/SelectField";
import { TextField } from "../../components/ui/TextField";
import { formatMoment, toIsoMoment, tomorrowAtTen } from "../../lib/dates";
import { formError } from "../../lib/forms";
import { useQuote, type Listing } from "./hooks";
import { PriceBreakdown } from "./PriceBreakdown";
import { bookingTerms, priceLabel, unitChoices, UNITS } from "./pricing";

/** The price box beside a service: the customer picks a time and length and sees the
 * server's full breakdown. The browser never calculates a price itself. */
export function PricePanel({ listing }: { listing: Listing }) {
  const [start, setStart] = useState(tomorrowAtTen);
  const [units, setUnits] = useState(listing.min_units);
  const startsAt = toIsoMoment(start);
  const { data: quote, error } = useQuote(
    startsAt ? { listing_id: listing.id, starts_at: startsAt, units } : null,
  );
  const { amount, per } = priceLabel(listing);
  const problem = formError(error, []);
  const bookingLink = `/services/${listing.id}/book?${new URLSearchParams({
    start,
    units: String(units),
  })}`;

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
        <div className="mt-5">
          <PriceBreakdown lines={quote.lines} totalPaise={quote.total_paise}>
            Until {formatMoment(quote.ends_at)} · No hidden charges
          </PriceBreakdown>
        </div>
      )}
      <Link
        to={bookingLink}
        className="mt-6 block w-full rounded-lg bg-brand-600 px-4 py-2.5 text-center text-sm font-semibold text-white shadow-sm transition-colors hover:bg-brand-700"
      >
        Request booking
      </Link>
      <p className="mt-3 flex items-start gap-2 text-xs text-slate-500">
        <CalendarClock className="size-4 shrink-0" aria-hidden />
        The provider confirms your request before it is final.
      </p>
    </aside>
  );
}

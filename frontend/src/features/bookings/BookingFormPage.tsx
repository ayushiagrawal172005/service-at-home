import { ChevronLeft, MapPin } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { SelectField } from "../../components/ui/SelectField";
import { TextArea } from "../../components/ui/TextArea";
import { TextField } from "../../components/ui/TextField";
import { formatMoment, toIsoMoment, tomorrowAtTen } from "../../lib/dates";
import { fieldError, formError } from "../../lib/forms";
import { useAddresses, type Address } from "../account/hooks";
import { useListing, useQuote, type Listing } from "../listings/hooks";
import { PriceBreakdown } from "../listings/PriceBreakdown";
import { unitChoices, UNITS } from "../listings/pricing";
import type { BookingRedirect } from "./BookingPage";
import { useRequestBooking } from "./hooks";

const FIELDS = ["starts_at", "units", "address_id", "notes"];

/** Where a customer picks the time, address and notes, sees the full price and sends
 * the request. The time and length come from the service page's price box. */
export function BookingFormPage() {
  const { listingId = "" } = useParams();
  const { data: listing } = useListing(listingId);
  const { data: addresses } = useAddresses();

  if (!listing || !addresses) {
    return (
      <p role="status" className="py-28 text-center text-sm text-slate-500">
        Loading…
      </p>
    );
  }
  return <BookingForm listing={listing} addresses={addresses} />;
}

function BookingForm({
  listing,
  addresses,
}: {
  listing: Listing;
  addresses: Address[];
}) {
  const [params] = useSearchParams();
  const [start, setStart] = useState(params.get("start") ?? tomorrowAtTen());
  const [units, setUnits] = useState(
    Number(params.get("units")) || listing.min_units,
  );
  const [addressId, setAddressId] = useState(addresses[0]?.id ?? 0);
  const [notes, setNotes] = useState("");
  const startsAt = toIsoMoment(start);
  const quote = useQuote(
    startsAt ? { listing_id: listing.id, starts_at: startsAt, units } : null,
  );
  const request = useRequestBooking();
  const navigate = useNavigate();
  const error = request.error ?? quote.error;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!startsAt) return;
    request.mutate(
      {
        listing_id: listing.id,
        starts_at: startsAt,
        units,
        address_id: addressId,
        notes,
      },
      {
        onSuccess: (booking) => {
          const redirect: BookingRedirect = { justRequested: true };
          navigate(`/bookings/${booking.id}`, { state: redirect });
        },
      },
    );
  }

  return (
    <div className="flex-1 bg-slate-50">
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-12">
        <Link
          to={`/services/${listing.id}`}
          className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-900"
        >
          <ChevronLeft className="size-4" aria-hidden />
          Back to the service
        </Link>
        <h1 className="mt-4 text-2xl font-bold tracking-tight text-slate-900">
          Request a booking
        </h1>
        <form
          onSubmit={handleSubmit}
          noValidate
          className="mt-8 grid gap-6 lg:grid-cols-[1fr_22rem]"
        >
          <section className="space-y-5 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 sm:p-8">
            {formError(error, FIELDS) && (
              <Alert tone="error">{formError(error, FIELDS)}</Alert>
            )}
            <TextField
              label="Start"
              name="start"
              type="datetime-local"
              required
              value={start}
              error={fieldError(error, "starts_at")}
              onChange={(event) => {
                setStart(event.target.value);
                request.reset(); // a refused time's message no longer applies
              }}
            />
            {listing.pricing_model !== "fixed" && (
              <SelectField
                label={`How many ${UNITS[listing.pricing_model][1]}`}
                name="units"
                value={units}
                error={fieldError(error, "units")}
                onChange={(event) => setUnits(Number(event.target.value))}
              >
                {unitChoices(listing).map((count) => (
                  <option key={count} value={count}>
                    {count}
                  </option>
                ))}
              </SelectField>
            )}
            {addresses.length > 0 ? (
              <SelectField
                label="Address"
                name="address"
                value={addressId}
                error={fieldError(error, "address_id")}
                onChange={(event) => setAddressId(Number(event.target.value))}
              >
                {addresses.map((address) => (
                  <option key={address.id} value={address.id}>
                    {address.label} — {address.line1}, {address.city}
                  </option>
                ))}
              </SelectField>
            ) : (
              <Alert tone="notice">
                Add the address where you need the service.{" "}
                <Link
                  to="/account/addresses"
                  className="font-semibold underline"
                >
                  Add an address
                </Link>
              </Alert>
            )}
            <TextArea
              label="Notes for the provider (optional)"
              name="notes"
              maxLength={500}
              value={notes}
              error={fieldError(error, "notes")}
              hint="Such as the floor, parking or what needs fixing."
              onChange={(event) => setNotes(event.target.value)}
            />
          </section>
          <aside className="space-y-5 self-start rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 lg:sticky lg:top-24">
            <div>
              <p className="font-semibold text-slate-900">{listing.title}</p>
              <p className="mt-1 flex items-center gap-1.5 text-sm text-slate-600">
                <MapPin className="size-4" aria-hidden />
                {listing.provider.display_name} · {listing.city}
              </p>
            </div>
            {quote.data && !quote.error && (
              <PriceBreakdown
                lines={quote.data.lines}
                totalPaise={quote.data.total_paise}
              >
                {formatMoment(quote.data.starts_at)} to{" "}
                {formatMoment(quote.data.ends_at)}
              </PriceBreakdown>
            )}
            <Button
              type="submit"
              isLoading={request.isPending}
              disabled={addresses.length === 0 || !!quote.error}
            >
              Send booking request
            </Button>
            <p className="text-xs text-slate-500">
              {listing.provider.display_name} will accept or reject your
              request. You can cancel it until the work starts.
            </p>
          </aside>
        </form>
      </div>
    </div>
  );
}

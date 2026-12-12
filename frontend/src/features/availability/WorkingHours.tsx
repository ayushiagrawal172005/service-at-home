import { CalendarClock } from "lucide-react";
import { Link } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { formatMoment } from "../../lib/dates";
import {
  useOwnAvailability,
  usePublicAvailability,
  WEEKDAYS,
  type WorkingHours,
} from "./hooks";

/** A verified provider's week, on their public profile. Hidden until they set hours. */
export function WorkingHoursCard({ providerId }: { providerId: number }) {
  const { data: availability } = usePublicAvailability(providerId);

  if (!availability?.hours.length) return null;
  return (
    <section className="mt-10 rounded-2xl bg-white p-6 shadow-xs ring-1 ring-slate-200 sm:px-8">
      <h2 className="flex items-center gap-2 font-semibold text-slate-900">
        <CalendarClock className="size-5 text-brand-600" aria-hidden />
        Working hours
      </h2>
      <dl className="mt-4 grid gap-x-8 gap-y-2 text-sm sm:grid-cols-2">
        {WEEKDAYS.map((day, weekday) => (
          <div key={day} className="flex justify-between gap-4">
            <dt className="text-slate-600">{day}</dt>
            <dd className="text-right font-medium text-slate-900">
              {dayText(availability.hours, weekday)}
            </dd>
          </div>
        ))}
      </dl>
      <p className="mt-4 text-xs text-slate-500">
        Indian time. Book at least {availability.min_notice_hours} hours ahead,
        up to {availability.max_advance_days} days ahead.
      </p>
      {availability.blocked.length > 0 && (
        <ul className="mt-4 space-y-1 text-sm text-amber-800">
          {availability.blocked.map((block) => (
            <li key={block.id}>
              Away {formatMoment(block.starts_at)} to{" "}
              {formatMoment(block.ends_at)}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** Reminds a provider that customers cannot book them before they set their hours. */
export function HoursReminder() {
  const { data: availability } = useOwnAvailability();

  if (!availability || availability.hours.length > 0) return null;
  return (
    <Alert tone="notice">
      Customers cannot book you until you set your working hours.{" "}
      <Link to="/provider/availability" className="font-semibold underline">
        Set them now
      </Link>
    </Alert>
  );
}

function dayText(hours: WorkingHours[], weekday: number): string {
  const stretches = hours.filter((stretch) => stretch.weekday === weekday);
  if (stretches.length === 0) return "Closed";
  return stretches
    .map(
      (stretch) => `${clockText(stretch.starts)} – ${clockText(stretch.ends)}`,
    )
    .join(", ");
}

/** "20:00:00" becomes "8:00 pm". */
function clockText(time: string): string {
  const [hours, minutes] = time.split(":").map(Number);
  const suffix = hours < 12 ? "am" : "pm";
  return `${hours % 12 || 12}:${String(minutes).padStart(2, "0")} ${suffix}`;
}

import { Plus, X } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Panel } from "../../components/ui/Panel";
import { SelectField } from "../../components/ui/SelectField";
import { TextField } from "../../components/ui/TextField";
import { formatMoment, toIsoMoment } from "../../lib/dates";
import { fieldError, formError, formValues } from "../../lib/forms";
import { useOwnProvider } from "../provider/hooks";
import {
  useBlockTime,
  useOwnAvailability,
  useSaveAvailability,
  useUnblockTime,
  WEEKDAYS,
  type OwnAvailability,
} from "./hooks";

interface Stretch {
  starts: string;
  ends: string;
}

const NOTICE_HOURS = [0, 1, 2, 4, 6, 12, 24, 48, 72];
const ADVANCE_DAYS = [7, 14, 30, 60, 90, 180, 365];
const BLOCK_FIELDS = ["starts_at", "ends_at", "reason"] as const;

/** Providers set when they work and block the times they are away. */
export function AvailabilityPage() {
  const { data: provider, isPending } = useOwnProvider();

  if (isPending) return <Loading />;
  if (!provider) {
    return (
      <Alert tone="notice">
        Set up your provider profile before you set working hours.{" "}
        <Link to="/provider/profile" className="font-semibold underline">
          Set it up now
        </Link>
      </Alert>
    );
  }
  return <Schedule />;
}

function Schedule() {
  const { data: availability, error } = useOwnAvailability();

  if (error) return <Alert tone="error">{formError(error, [])}</Alert>;
  if (!availability) return <Loading />;
  return (
    <>
      <WeekForm availability={availability} />
      <TimeOff availability={availability} />
    </>
  );
}

function WeekForm({ availability }: { availability: OwnAvailability }) {
  const save = useSaveAvailability();
  const [week, setWeek] = useState(() => weekOf(availability));
  const [notice, setNotice] = useState(availability.min_notice_hours);
  const [advance, setAdvance] = useState(availability.max_advance_days);

  function changeDay(weekday: number, stretches: Stretch[]) {
    setWeek(week.map((day, index) => (index === weekday ? stretches : day)));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate({
      hours: week.flatMap((day, weekday) =>
        day.map((stretch) => ({ weekday, ...stretch })),
      ),
      min_notice_hours: notice,
      max_advance_days: advance,
    });
  }

  return (
    <Panel
      title="Working hours"
      description="Indian time. Customers can book you only in these hours."
    >
      <form onSubmit={handleSubmit} className="space-y-6">
        {availability.hours.length === 0 && (
          <Alert tone="notice">
            Customers cannot book you until you set your working hours.
          </Alert>
        )}
        {save.error && <Alert tone="error">{formError(save.error, [])}</Alert>}
        {save.isSuccess && <Alert tone="success">Working hours saved.</Alert>}
        <ul className="divide-y divide-slate-100">
          {WEEKDAYS.map((day, weekday) => (
            <DayRow
              key={day}
              day={day}
              stretches={week[weekday]}
              onChange={(stretches) => changeDay(weekday, stretches)}
            />
          ))}
        </ul>
        <div className="grid gap-5 sm:grid-cols-2">
          <SelectField
            label="Minimum notice"
            name="min_notice_hours"
            value={notice}
            onChange={(event) => setNotice(Number(event.target.value))}
          >
            {withCurrent(NOTICE_HOURS, notice).map((hours) => (
              <option key={hours} value={hours}>
                {hours === 0 ? "No notice needed" : `${hours} hours`}
              </option>
            ))}
          </SelectField>
          <SelectField
            label="Customers can book up to"
            name="max_advance_days"
            value={advance}
            onChange={(event) => setAdvance(Number(event.target.value))}
          >
            {withCurrent(ADVANCE_DAYS, advance).map((days) => (
              <option key={days} value={days}>
                {days} days ahead
              </option>
            ))}
          </SelectField>
        </div>
        <Button type="submit" isLoading={save.isPending} className="sm:w-auto">
          Save working hours
        </Button>
      </form>
    </Panel>
  );
}

interface DayRowProps {
  day: string;
  stretches: Stretch[];
  onChange: (stretches: Stretch[]) => void;
}

function DayRow({ day, stretches, onChange }: DayRowProps) {
  function change(index: number, changes: Partial<Stretch>) {
    onChange(
      stretches.map((stretch, at) =>
        at === index ? { ...stretch, ...changes } : stretch,
      ),
    );
  }

  return (
    <li className="flex flex-col gap-3 py-3 sm:flex-row sm:items-start">
      <span className="w-28 shrink-0 pt-2 text-sm font-medium text-slate-900">
        {day}
      </span>
      <div className="flex-1 space-y-2">
        {stretches.length === 0 && (
          <p className="pt-2 text-sm text-slate-500">Day off</p>
        )}
        {stretches.map((stretch, index) => (
          <div key={index} className="flex flex-wrap items-center gap-2">
            <input
              type="time"
              aria-label={`${day} from`}
              value={stretch.starts}
              onChange={(event) =>
                change(index, { starts: event.target.value })
              }
              required
              className={TIME_INPUT}
            />
            <span className="text-sm text-slate-500">to</span>
            <input
              type="time"
              aria-label={`${day} until`}
              value={stretch.ends}
              onChange={(event) => change(index, { ends: event.target.value })}
              required
              className={TIME_INPUT}
            />
            {stretch.ends <= stretch.starts && (
              <span className="text-xs text-slate-500">next day</span>
            )}
            <button
              type="button"
              aria-label={`Remove ${day} ${stretch.starts} to ${stretch.ends}`}
              onClick={() =>
                onChange(stretches.filter((_, at) => at !== index))
              }
              className="rounded-md p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            >
              <X className="size-4" aria-hidden />
            </button>
          </div>
        ))}
      </div>
      <button
        type="button"
        onClick={() => onChange([...stretches, nextStretch(stretches)])}
        aria-label={`Add hours on ${day}`}
        className="inline-flex items-center gap-1 self-start rounded-lg px-2.5 py-1.5 text-sm font-medium text-brand-700 hover:bg-brand-50"
      >
        <Plus className="size-4" aria-hidden />
        Add hours
      </button>
    </li>
  );
}

function TimeOff({ availability }: { availability: OwnAvailability }) {
  const block = useBlockTime();
  const unblock = useUnblockTime();

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = formValues(form, BLOCK_FIELDS);
    const startsAt = toIsoMoment(values.starts_at);
    const endsAt = toIsoMoment(values.ends_at);
    if (!startsAt || !endsAt) return;
    block.mutate(
      { starts_at: startsAt, ends_at: endsAt, reason: values.reason },
      { onSuccess: () => form.reset() },
    );
  }

  const error = block.error;
  const problem = formError(error, BLOCK_FIELDS);
  return (
    <Panel
      title="Time off"
      description="Holidays and personal time. Customers cannot book you then."
    >
      {availability.blocked.length > 0 && (
        <ul className="mb-6 divide-y divide-slate-100 rounded-xl ring-1 ring-slate-200">
          {availability.blocked.map((period) => (
            <li
              key={period.id}
              className="flex flex-wrap items-center gap-3 px-4 py-3"
            >
              <div className="min-w-0 flex-1 text-sm">
                <p className="font-medium text-slate-900">
                  {formatMoment(period.starts_at)} to{" "}
                  {formatMoment(period.ends_at)}
                </p>
                {period.reason && (
                  <p className="text-slate-600">{period.reason}</p>
                )}
              </div>
              <button
                type="button"
                disabled={unblock.isPending}
                onClick={() => unblock.mutate(period.id)}
                className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-700 ring-1 ring-slate-300 hover:bg-slate-50 disabled:opacity-50"
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={handleSubmit} className="space-y-5">
        {problem && <Alert tone="error">{problem}</Alert>}
        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="Away from"
            name="starts_at"
            type="datetime-local"
            required
            error={fieldError(error, "starts_at")}
          />
          <TextField
            label="Back on"
            name="ends_at"
            type="datetime-local"
            required
            error={fieldError(error, "ends_at")}
          />
        </div>
        <TextField
          label="Reason (only you see this)"
          name="reason"
          maxLength={100}
          error={fieldError(error, "reason")}
        />
        <Button type="submit" isLoading={block.isPending} className="sm:w-auto">
          Block this time
        </Button>
      </form>
    </Panel>
  );
}

function Loading() {
  return (
    <p role="status" className="text-sm text-slate-500">
      Loading…
    </p>
  );
}

const TIME_INPUT =
  "rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 shadow-xs focus:border-brand-500 focus:ring-4 focus:ring-brand-500/20 focus:outline-none";

/** The saved hours, one list of stretches per weekday ("09:00:00" becomes "09:00"). */
function weekOf(availability: OwnAvailability): Stretch[][] {
  return WEEKDAYS.map((_, weekday) =>
    availability.hours
      .filter((stretch) => stretch.weekday === weekday)
      .map((stretch) => ({
        starts: stretch.starts.slice(0, 5),
        ends: stretch.ends.slice(0, 5),
      })),
  );
}

/** A first stretch is a usual working day; another one starts where the last one ended. */
function nextStretch(stretches: Stretch[]): Stretch {
  const last = stretches.at(-1);
  return last
    ? { starts: last.ends, ends: "20:00" }
    : { starts: "09:00", ends: "18:00" };
}

function withCurrent(choices: number[], current: number): number[] {
  return choices.includes(current)
    ? choices
    : [...choices, current].sort((a, b) => a - b);
}

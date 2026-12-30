/** "20 Dec 2026, 10:00 am" in the viewer's time zone, from the server's ISO time. */
export function formatMoment(isoTime: string): string {
  return new Date(isoTime).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

/** What a datetime-local field holds ("2026-12-20T10:00"), as the moment the server expects. */
export function toIsoMoment(localValue: string): string | null {
  const moment = new Date(localValue);
  return Number.isNaN(moment.getTime()) ? null : moment.toISOString();
}

/** Tomorrow at 10 am, in the form a datetime-local field expects ("2026-12-20T10:00"). */
export function tomorrowAtTen(): string {
  const date = new Date();
  date.setDate(date.getDate() + 1);
  date.setHours(10, 0, 0, 0);
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

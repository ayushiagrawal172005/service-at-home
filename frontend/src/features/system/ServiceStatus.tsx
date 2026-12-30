import { useServiceStatus, type ServiceStatusKind } from "./useServiceStatus";

const STATUS_DISPLAY: Record<
  ServiceStatusKind,
  { dotColor: string; label: string }
> = {
  checking: { dotColor: "bg-slate-300", label: "Checking service status…" },
  operational: { dotColor: "bg-emerald-500", label: "All systems operational" },
  degraded: { dotColor: "bg-amber-500", label: "Some services are degraded" },
  unavailable: { dotColor: "bg-rose-500", label: "Service unavailable" },
};

export function ServiceStatus() {
  const { dotColor, label } = STATUS_DISPLAY[useServiceStatus()];
  return (
    <p role="status" className="flex items-center gap-2">
      <span className={`size-2 rounded-full ${dotColor}`} aria-hidden />
      {label}
    </p>
  );
}

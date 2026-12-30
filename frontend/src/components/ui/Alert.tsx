import { CircleAlert, CircleCheck, Info } from "lucide-react";
import type { ReactNode } from "react";

const TONES = {
  notice: {
    role: "note",
    Icon: Info,
    colours: "bg-amber-50 text-amber-800 ring-amber-200",
  },
  error: {
    role: "alert",
    Icon: CircleAlert,
    colours: "bg-red-50 text-red-800 ring-red-200",
  },
  success: {
    role: "status",
    Icon: CircleCheck,
    colours: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  },
} as const;

interface AlertProps {
  tone: keyof typeof TONES;
  children: ReactNode;
}

export function Alert({ tone, children }: AlertProps) {
  const { role, Icon, colours } = TONES[tone];
  return (
    <div
      role={role}
      className={`flex gap-3 rounded-lg p-3.5 text-sm ring-1 ${colours}`}
    >
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
      <p>{children}</p>
    </div>
  );
}

import { House } from "lucide-react";

export function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <span className="flex size-9 items-center justify-center rounded-xl bg-linear-to-br from-brand-500 to-brand-700 text-white shadow-sm">
        <House className="size-5" aria-hidden />
      </span>
      <span className="text-base font-bold tracking-tight whitespace-nowrap text-slate-900 sm:text-lg">
        Service <span className="font-medium text-brand-600">at</span> Home
      </span>
    </span>
  );
}

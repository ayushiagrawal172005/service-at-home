import type { ReactNode } from "react";
import { formatRupees } from "../../lib/money";

interface PriceBreakdownProps {
  lines: { label: string; amount_paise: number }[];
  totalPaise: number;
  /** A small line under the total. */
  children?: ReactNode;
}

/** The lines of a price and its total, as the server worked them out. */
export function PriceBreakdown({
  lines,
  totalPaise,
  children,
}: PriceBreakdownProps) {
  return (
    <section aria-label="Price breakdown" className="text-sm">
      <dl className="space-y-2">
        {lines.map((line) => (
          <div key={line.label} className="flex justify-between gap-4">
            <dt className="text-slate-600">{line.label}</dt>
            <dd className="text-slate-900">
              {formatRupees(line.amount_paise)}
            </dd>
          </div>
        ))}
        <div className="flex justify-between gap-4 border-t border-slate-200 pt-3 text-base font-semibold text-slate-900">
          <dt>Total</dt>
          <dd>{formatRupees(totalPaise)}</dd>
        </div>
      </dl>
      {children && <p className="mt-2 text-xs text-slate-500">{children}</p>}
    </section>
  );
}

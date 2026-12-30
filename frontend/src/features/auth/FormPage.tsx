import type { ReactNode } from "react";
import { Link } from "react-router";

interface FormPageProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  /** A line under the card pointing to a related page. */
  footer?: { prompt: string; linkText: string; to: string };
}

/** A centred card for short forms such as log in and sign up. */
export function FormPage({ title, subtitle, children, footer }: FormPageProps) {
  return (
    <section className="relative isolate px-6 py-14 sm:py-20">
      <div
        className="absolute inset-x-0 top-0 -z-10 h-72 bg-linear-to-b from-brand-50 to-white"
        aria-hidden
      />
      <div className="mx-auto w-full max-w-md">
        <h1 className="text-center text-3xl font-bold tracking-tight text-slate-900">
          {title}
        </h1>
        <p className="mt-2 text-center text-balance text-slate-600">
          {subtitle}
        </p>
        <div className="mt-8 rounded-2xl bg-white p-6 shadow-xl ring-1 shadow-brand-900/5 ring-slate-200 sm:p-8">
          {children}
        </div>
        {footer && (
          <p className="mt-6 text-center text-sm text-slate-600">
            {footer.prompt}{" "}
            <Link
              to={footer.to}
              className="font-semibold text-brand-600 hover:text-brand-700 hover:underline"
            >
              {footer.linkText}
            </Link>
          </p>
        )}
      </div>
    </section>
  );
}

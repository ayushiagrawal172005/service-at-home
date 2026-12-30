import { ShieldAlert } from "lucide-react";
import { Link, Outlet } from "react-router";
import { useCurrentUser } from "../auth/hooks";

/** Route guard, inside RequireLogin: only administrators see the pages below. */
export function RequireAdmin() {
  const { data: user } = useCurrentUser();
  if (user?.roles.includes("admin")) return <Outlet />;

  return (
    <section className="mx-auto flex max-w-xl flex-col items-center px-6 py-28 text-center">
      <span className="flex size-12 items-center justify-center rounded-full bg-amber-50 text-amber-600">
        <ShieldAlert className="size-6" aria-hidden />
      </span>
      <h1 className="mt-5 text-2xl font-bold tracking-tight text-slate-900">
        Administrators only
      </h1>
      <p className="mt-3 text-slate-600">
        This page is for the Service at Home team. Your account does not have
        access to it.
      </p>
      <Link
        to="/"
        className="mt-8 text-sm font-semibold text-brand-600 hover:text-brand-700"
      >
        Back to home
      </Link>
    </section>
  );
}

import { isRouteErrorResponse, Link, useRouteError } from "react-router";
import { ApiError } from "../api/client";

export function ErrorPage() {
  const error = useRouteError();
  const isNotFound =
    (isRouteErrorResponse(error) || error instanceof ApiError) &&
    error.status === 404;

  return (
    <section className="mx-auto flex max-w-xl flex-col items-center px-6 py-28 text-center">
      <p className="text-sm font-semibold text-brand-600">
        {isNotFound ? "404" : "Error"}
      </p>
      <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
        {isNotFound ? "We couldn't find that page" : "Something went wrong"}
      </h1>
      <p className="mt-4 text-slate-600">
        {isNotFound
          ? "The page may have moved, or the link may be incorrect."
          : "Please refresh the page or try again in a moment."}
      </p>
      <Link
        to="/"
        className="mt-8 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-brand-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
      >
        Back to home
      </Link>
    </section>
  );
}

import { Navigate, Outlet, useLocation } from "react-router";
import { useCurrentUser } from "./hooks";
import type { LogInRedirect } from "./LogInPage";

/** Route guard: visitors who are not logged in are sent to log in first. */
export function RequireLogin() {
  const { data: user, isPending } = useCurrentUser();
  const location = useLocation();

  if (isPending) {
    return (
      <p role="status" className="py-28 text-center text-sm text-slate-500">
        Loading…
      </p>
    );
  }
  if (!user) {
    const redirect: LogInRedirect = {
      from: location.pathname + location.search,
    };
    return <Navigate to="/login" state={redirect} replace />;
  }
  return <Outlet />;
}

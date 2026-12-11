import { NavLink, Outlet } from "react-router";
import type { NavPage } from "../app/navigation";

interface SideNavLayoutProps {
  title: string;
  /** Names the menu for screen readers. */
  label: string;
  pages: NavPage[];
}

/** An area of the app: a side menu (tabs on phones) next to the chosen page. */
export function SideNavLayout({ title, label, pages }: SideNavLayoutProps) {
  return (
    <div className="flex-1 bg-slate-50">
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-14">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          {title}
        </h1>
        <div className="mt-8 grid gap-6 md:grid-cols-[14rem_1fr] md:gap-10">
          <nav
            aria-label={label}
            className="-mx-4 flex gap-1 overflow-x-auto px-4 md:mx-0 md:flex-col md:px-0"
          >
            {pages.map(({ to, label, Icon }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex shrink-0 items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium whitespace-nowrap transition-colors ${
                    isActive
                      ? "bg-white text-brand-700 shadow-sm ring-1 ring-slate-200"
                      : "text-slate-600 hover:bg-white/70 hover:text-slate-900"
                  }`
                }
              >
                <Icon className="size-4" aria-hidden />
                {label}
              </NavLink>
            ))}
          </nav>
          <div className="min-w-0 space-y-6">
            <Outlet />
          </div>
        </div>
      </div>
    </div>
  );
}

import { ChevronDown, LogOut } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router";
import {
  ACCOUNT_PAGES,
  ADMIN_AREA,
  MY_BOOKINGS,
  PROVIDER_AREA,
} from "../../app/navigation";
import { useCurrentUser, useLogOut, type User } from "./hooks";

/** The header's account area: log in / sign up, or the logged-in user's menu. */
export function UserMenu() {
  const { data: user, isPending } = useCurrentUser();
  if (isPending) return null;
  return user ? <AccountMenu user={user} /> : <GuestLinks />;
}

function GuestLinks() {
  return (
    <div className="flex items-center gap-1 text-sm font-semibold whitespace-nowrap">
      <Link
        to="/login"
        className="rounded-lg px-2 py-2 text-slate-700 transition-colors hover:bg-slate-100 sm:px-3"
      >
        Log in
      </Link>
      <Link
        to="/signup"
        className="rounded-lg bg-brand-600 px-3 py-2 text-white shadow-sm transition-colors hover:bg-brand-700 sm:px-3.5"
      >
        Sign up
      </Link>
    </div>
  );
}

function AccountMenu({ user }: { user: User }) {
  const [isOpen, setIsOpen] = useState(false);
  const menu = useCloseOnOutsideClick(isOpen, () => setIsOpen(false));
  const logOut = useLogOut();
  const navigate = useNavigate();
  const areas = user.roles.includes("admin")
    ? [PROVIDER_AREA, ADMIN_AREA]
    : [PROVIDER_AREA];

  function handleLogOut() {
    setIsOpen(false);
    logOut.mutate(undefined, { onSettled: () => navigate("/") });
  }

  return (
    <div ref={menu} className="relative">
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        aria-expanded={isOpen}
        aria-haspopup="menu"
        className="flex items-center gap-2 rounded-full py-1 pr-2 pl-1 text-sm font-semibold text-slate-700 transition-colors hover:bg-slate-100"
      >
        <span
          className="flex size-8 items-center justify-center rounded-full bg-brand-100 text-brand-700"
          aria-hidden
        >
          {initials(user.full_name)}
        </span>
        <span>{user.full_name.split(" ")[0]}</span>
        <ChevronDown className="size-4 text-slate-400" aria-hidden />
      </button>
      {isOpen && (
        <div
          role="menu"
          className="absolute right-0 mt-2 w-64 rounded-xl bg-white p-1.5 shadow-lg ring-1 ring-slate-200"
        >
          <div className="px-3 py-2.5">
            <p className="text-sm font-semibold text-slate-900">
              {user.full_name}
            </p>
            <p className="truncate text-sm text-slate-500">{user.email}</p>
          </div>
          <div className="my-1 border-t border-slate-100" />
          {[[MY_BOOKINGS], ACCOUNT_PAGES, areas].map((group, index) => (
            <div key={index}>
              {index > 0 && <div className="my-1 border-t border-slate-100" />}
              {group.map(({ to, label, Icon }) => (
                <Link
                  key={to}
                  to={to}
                  role="menuitem"
                  onClick={() => setIsOpen(false)}
                  className={MENU_ITEM_CLASSES}
                >
                  <Icon className="size-4 text-slate-400" aria-hidden />
                  {label}
                </Link>
              ))}
            </div>
          ))}
          <div className="my-1 border-t border-slate-100" />
          <button
            type="button"
            role="menuitem"
            onClick={handleLogOut}
            className={MENU_ITEM_CLASSES}
          >
            <LogOut className="size-4 text-slate-400" aria-hidden />
            Log out
          </button>
        </div>
      )}
    </div>
  );
}

const MENU_ITEM_CLASSES =
  "flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm text-slate-700 transition-colors hover:bg-slate-50";

function initials(fullName: string): string {
  const words = fullName.split(" ");
  const first = words[0].charAt(0);
  const last = words.length > 1 ? words[words.length - 1].charAt(0) : "";
  return (first + last).toUpperCase();
}

/** Closes an open popup when the user clicks elsewhere or presses Escape. */
function useCloseOnOutsideClick(isOpen: boolean, close: () => void) {
  const container = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!isOpen) return;
    function handlePointer(event: MouseEvent) {
      if (!container.current?.contains(event.target as Node)) close();
    }
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") close();
    }
    document.addEventListener("mousedown", handlePointer);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handlePointer);
      document.removeEventListener("keydown", handleKey);
    };
  }, [isOpen, close]);
  return container;
}

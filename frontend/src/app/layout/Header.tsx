import { Search } from "lucide-react";
import { Link } from "react-router";
import { Logo } from "../../components/Logo";
import { UserMenu } from "../../features/auth/UserMenu";
import { HeaderSearch } from "../../features/listings/SearchBox";

const NAV_LINKS = [
  { href: "/#services", label: "Services" },
  { href: "/#how-it-works", label: "How it works" },
  { href: "/#for-professionals", label: "For professionals" },
];

export function Header() {
  return (
    <header className="sticky top-0 z-10 border-b border-slate-200/80 bg-white/80 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-2 px-3 sm:px-6">
        <Link to="/" aria-label="Service at Home — home">
          <Logo />
        </Link>
        <div className="flex items-center gap-1 sm:gap-6 lg:gap-8">
          <div className="hidden lg:block">
            <HeaderSearch />
          </div>
          <Link
            to="/search"
            aria-label="Search services"
            className="rounded-full p-1.5 text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900 lg:hidden"
          >
            <Search className="size-5" aria-hidden />
          </Link>
          <nav
            aria-label="Main"
            className="hidden gap-8 text-sm font-medium text-slate-600 md:flex"
          >
            {NAV_LINKS.map(({ href, label }) => (
              <a
                key={href}
                href={href}
                className="transition-colors hover:text-slate-900"
              >
                {label}
              </a>
            ))}
          </nav>
          <UserMenu />
        </div>
      </div>
    </header>
  );
}

import { Link } from "react-router";
import { Logo } from "../../components/Logo";

const NAV_LINKS = [
  { href: "/#how-it-works", label: "How it works" },
  { href: "/#for-professionals", label: "For professionals" },
];

export function Header() {
  return (
    <header className="sticky top-0 z-10 border-b border-slate-200/80 bg-white/80 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
        <Link to="/" aria-label="Service at Home — home">
          <Logo />
        </Link>
        <nav
          aria-label="Main"
          className="hidden gap-8 text-sm font-medium text-slate-600 sm:flex"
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
      </div>
    </header>
  );
}

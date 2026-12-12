import { MapPin, Search } from "lucide-react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router";
import { Button } from "../../components/ui/Button";
import { formValues } from "../../lib/forms";

/** Opens the search page with what was typed. */
function useSearchSubmit() {
  const navigate = useNavigate();
  return (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const values = formValues(event.currentTarget, ["q", "city"]);
    const params = new URLSearchParams();
    for (const [name, value] of Object.entries(values)) {
      if (value.trim()) params.set(name, value.trim());
    }
    navigate(`/search?${params}`);
  };
}

/** The compact search field in the header. */
export function HeaderSearch() {
  const handleSubmit = useSearchSubmit();
  return (
    <form role="search" onSubmit={handleSubmit} className="relative">
      <Search
        className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-slate-400"
        aria-hidden
      />
      <input
        type="search"
        name="q"
        aria-label="Search services"
        placeholder="Search services"
        className="w-44 rounded-full bg-slate-100 py-2 pr-3 pl-9 text-sm text-slate-900 placeholder:text-slate-500 focus:bg-white focus:ring-2 focus:ring-brand-500 focus:outline-none xl:w-60"
      />
    </form>
  );
}

/** The large search on the home page: what and where. */
export function HeroSearch() {
  const handleSubmit = useSearchSubmit();
  return (
    <form
      role="search"
      onSubmit={handleSubmit}
      className="mt-8 flex max-w-xl flex-col gap-2 rounded-2xl bg-white p-2 shadow-lg ring-1 ring-slate-200 sm:flex-row"
    >
      <label className="flex flex-1 items-center gap-2 px-3">
        <Search className="size-5 shrink-0 text-slate-400" aria-hidden />
        <input
          name="q"
          aria-label="What do you need?"
          placeholder="Electrician, home nurse, photographer…"
          className="w-full py-2.5 text-sm text-slate-900 placeholder:text-slate-500 focus:outline-none"
        />
      </label>
      <label className="flex items-center gap-2 border-slate-200 px-3 sm:w-40 sm:border-l">
        <MapPin className="size-5 shrink-0 text-slate-400" aria-hidden />
        <input
          name="city"
          aria-label="City"
          placeholder="City"
          className="w-full py-2.5 text-sm text-slate-900 placeholder:text-slate-500 focus:outline-none"
        />
      </label>
      <Button type="submit" className="sm:w-auto">
        Search
      </Button>
    </form>
  );
}

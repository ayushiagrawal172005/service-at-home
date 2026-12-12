import { BadgeCheck, Briefcase, CalendarCheck, MapPin } from "lucide-react";
import { useParams } from "react-router";
import { WorkingHoursCard } from "../availability/WorkingHours";
import { useSearch } from "../listings/hooks";
import { ListingCard } from "../listings/ListingCard";
import { usePublicProvider } from "./hooks";

/** What customers see about a verified provider. */
export function PublicProviderPage() {
  const { providerId = "" } = useParams();
  const { data: provider } = usePublicProvider(providerId);

  if (!provider) {
    return (
      <p role="status" className="py-28 text-center text-sm text-slate-500">
        Loading…
      </p>
    );
  }

  const facts = [
    { Icon: MapPin, label: "Works in", value: provider.city },
    {
      Icon: Briefcase,
      label: "Experience",
      value: `${provider.years_experience} ${provider.years_experience === 1 ? "year" : "years"}`,
    },
    {
      Icon: CalendarCheck,
      label: "Verified since",
      value: monthAndYear(provider.verified_on),
    },
  ];
  return (
    <div className="flex-1 bg-slate-50">
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 sm:py-14">
        <article className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
          <div className="bg-linear-to-r from-brand-600 to-brand-500 px-6 py-8 text-white sm:px-8">
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
              {provider.display_name}
            </h1>
            <p className="mt-1 text-brand-100">{provider.title}</p>
            <p className="mt-4 inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-sm font-medium ring-1 ring-white/25">
              <BadgeCheck className="size-4" aria-hidden />
              Verified by Service at Home
            </p>
          </div>
          <dl className="grid gap-px border-b border-slate-200 bg-slate-200 sm:grid-cols-3">
            {facts.map(({ Icon, label, value }) => (
              <div
                key={label}
                className="flex items-center gap-3 bg-white px-6 py-4"
              >
                <Icon className="size-5 text-brand-600" aria-hidden />
                <div>
                  <dt className="text-xs font-medium text-slate-500">
                    {label}
                  </dt>
                  <dd className="font-medium text-slate-900">{value}</dd>
                </div>
              </div>
            ))}
          </dl>
          <section className="px-6 py-6 sm:px-8">
            <h2 className="font-semibold text-slate-900">About</h2>
            <p className="mt-2 leading-relaxed whitespace-pre-line text-slate-600">
              {provider.bio}
            </p>
          </section>
        </article>
        <WorkingHoursCard providerId={provider.id} />
        <ProviderServices providerId={provider.id} />
      </div>
    </div>
  );
}

function ProviderServices({ providerId }: { providerId: number }) {
  const { data: results } = useSearch({ provider_id: providerId });

  if (!results?.items.length) return null;
  return (
    <section className="mt-10">
      <h2 className="text-lg font-semibold text-slate-900">Services offered</h2>
      <ul className="mt-4 space-y-4">
        {results.items.map((listing) => (
          <ListingCard key={listing.id} listing={listing} />
        ))}
      </ul>
    </section>
  );
}

function monthAndYear(isoDate: string | null): string {
  if (!isoDate) return "—";
  return new Date(isoDate).toLocaleDateString("en-IN", {
    month: "long",
    year: "numeric",
  });
}

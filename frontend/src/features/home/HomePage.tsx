import {
  ArrowRight,
  BadgeIndianRupee,
  Briefcase,
  CalendarCheck,
  CalendarClock,
  CalendarDays,
  CircleCheck,
  Clock,
  HeartPulse,
  Search,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";
import { Link } from "react-router";
import { categoryLook } from "../catalog/categoryLook";
import { useCategories, type Category } from "../catalog/hooks";
import { HeroSearch } from "../listings/SearchBox";

interface Feature {
  icon: LucideIcon;
  title: string;
  text: string;
}

const TRUST_POINTS = [
  { icon: ShieldCheck, label: "Verified professionals" },
  { icon: BadgeIndianRupee, label: "Full price before you book" },
  { icon: CalendarClock, label: "Book any duration" },
];

const STEPS: Feature[] = [
  {
    icon: Search,
    title: "Find the right professional",
    text: "Browse categories or search by service and city. Compare experience and prices side by side.",
  },
  {
    icon: CalendarCheck,
    title: "Choose your time",
    text: "Pick a date and how long you need them — an hour, a full day, or a fixed job.",
  },
  {
    icon: CircleCheck,
    title: "Get it done",
    text: "The professional confirms your request, and you can follow every step until the job is complete.",
  },
];

const DURATIONS: Feature[] = [
  {
    icon: Clock,
    title: "By the hour",
    text: "An electrician for two hours, or a home nurse for a 12-hour shift.",
  },
  {
    icon: CalendarDays,
    title: "By the day",
    text: "A photographer for your wedding day, or an event manager for the weekend.",
  },
  {
    icon: Briefcase,
    title: "Fixed price",
    text: "A clearly defined job at a set price, agreed before you book.",
  },
];

const PROVIDER_BENEFITS = [
  "List every service you offer, each with its own price",
  "Set your own working hours and block days off",
  "Accept only the bookings that suit you",
  "Get verified once and build trust with every customer",
];

export function HomePage() {
  return (
    <>
      <Hero />
      <ServiceCategories />
      <HowItWorks />
      <BookingDurations />
      <ProviderInvite />
    </>
  );
}

function Hero() {
  return (
    <section className="bg-linear-to-b from-brand-50 to-white">
      <div className="mx-auto grid max-w-6xl items-center gap-14 px-6 py-20 lg:grid-cols-2 lg:py-28">
        <div>
          <span className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-sm font-medium text-brand-700 shadow-sm ring-1 ring-brand-100">
            <span className="size-2 rounded-full bg-brand-500" aria-hidden />
            One platform. Every service.
          </span>
          <h1 className="mt-6 text-4xl font-bold tracking-tight text-balance text-slate-900 sm:text-5xl">
            Trusted professionals,{" "}
            <span className="text-brand-600">
              booked by the hour or by the day
            </span>
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-slate-600">
            From electricians and home nurses to photographers and tutors — find
            verified experts near you, see the full price before you book, and
            follow every step.
          </p>
          <HeroSearch />
          <ul className="mt-8 flex flex-wrap gap-x-6 gap-y-3">
            {TRUST_POINTS.map(({ icon: Icon, label }) => (
              <li
                key={label}
                className="flex items-center gap-2 text-sm font-medium text-slate-700"
              >
                <Icon className="size-5 text-brand-600" aria-hidden />
                {label}
              </li>
            ))}
          </ul>
        </div>
        <ExampleBooking />
      </div>
    </section>
  );
}

function ExampleBooking() {
  return (
    <figure className="relative mx-auto w-full max-w-md">
      <div
        className="absolute -inset-6 -z-10 rounded-3xl bg-brand-200/50 blur-3xl"
        aria-hidden
      />
      <div className="rounded-2xl bg-white p-6 shadow-xl ring-1 ring-slate-200">
        <div className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="flex size-11 items-center justify-center rounded-full bg-rose-50 text-rose-600">
              <HeartPulse className="size-6" aria-hidden />
            </span>
            <div>
              <p className="font-semibold text-slate-900">Home nurse</p>
              <p className="text-sm text-slate-500">12-hour shift · Jaipur</p>
            </div>
          </div>
          <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
            Accepted
          </span>
        </div>
        <dl className="mt-6 space-y-3 border-t border-slate-100 pt-6 text-sm">
          <div className="flex justify-between text-slate-600">
            <dt>12 hours × ₹150</dt>
            <dd>₹1,800</dd>
          </div>
          <div className="flex justify-between border-t border-slate-100 pt-3 text-base font-semibold text-slate-900">
            <dt>Total</dt>
            <dd>₹1,800</dd>
          </div>
        </dl>
        <p className="mt-6 flex items-center gap-2 rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-600">
          <CalendarCheck className="size-4 text-brand-600" aria-hidden />
          Sat, 20 Dec · 8:00 AM – 8:00 PM
        </p>
      </div>
      <figcaption className="mt-4 text-center text-xs font-medium tracking-wide text-slate-400 uppercase">
        Example booking
      </figcaption>
    </figure>
  );
}

function ServiceCategories() {
  const { data: categories } = useCategories();
  if (!categories?.length) return null;
  return (
    <section id="services" className="scroll-mt-16 bg-slate-50">
      <div className="mx-auto max-w-6xl px-6 py-20">
        <SectionHeading
          eyebrow="Services"
          title="What do you need help with?"
          description="Choose a category to see the services in it."
        />
        <ul className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {categories.map((category) => (
            <CategoryCard key={category.id} category={category} />
          ))}
        </ul>
      </div>
    </section>
  );
}

function CategoryCard({ category }: { category: Category }) {
  const { Icon, tint } = categoryLook(category.slug);
  const count = category.subcategories.length;
  return (
    <li>
      <Link
        to={`/categories/${category.slug}`}
        className="group flex h-full flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
      >
        <span
          className={`flex size-11 items-center justify-center rounded-xl ${tint}`}
        >
          <Icon className="size-5" aria-hidden />
        </span>
        <h3 className="mt-4 font-semibold text-slate-900">{category.name}</h3>
        <p className="mt-1 flex-1 text-sm leading-relaxed text-slate-600">
          {category.description}
        </p>
        <p className="mt-4 flex items-center gap-1 text-sm font-medium text-brand-600">
          {count} {count === 1 ? "service" : "services"}
          <ArrowRight
            className="size-4 transition-transform group-hover:translate-x-0.5"
            aria-hidden
          />
        </p>
      </Link>
    </li>
  );
}

function HowItWorks() {
  return (
    <section
      id="how-it-works"
      className="mx-auto max-w-6xl scroll-mt-16 px-6 py-20"
    >
      <SectionHeading
        eyebrow="How it works"
        title="Book a professional in three simple steps"
      />
      <ol className="mt-12 grid gap-6 md:grid-cols-3">
        {STEPS.map((step, index) => (
          <FeatureCard
            key={step.title}
            feature={step}
            label={`Step ${index + 1}`}
          />
        ))}
      </ol>
    </section>
  );
}

function BookingDurations() {
  return (
    <section className="bg-slate-50">
      <div className="mx-auto max-w-6xl px-6 py-20">
        <SectionHeading
          eyebrow="Flexible booking"
          title="Hire for exactly as long as you need"
          description="Every professional sets how they charge, so you always see the price before you confirm."
        />
        <ul className="mt-12 grid gap-6 md:grid-cols-3">
          {DURATIONS.map((duration) => (
            <FeatureCard key={duration.title} feature={duration} />
          ))}
        </ul>
      </div>
    </section>
  );
}

function ProviderInvite() {
  return (
    <section id="for-professionals" className="scroll-mt-16 bg-brand-900">
      <div className="mx-auto grid max-w-6xl gap-10 px-6 py-20 lg:grid-cols-2 lg:items-center">
        <div>
          <p className="text-sm font-semibold tracking-wider text-brand-200 uppercase">
            For professionals
          </p>
          <h2 className="mt-3 text-3xl font-bold tracking-tight text-white">
            Grow your business on your own terms
          </h2>
          <p className="mt-4 text-lg leading-relaxed text-brand-100">
            Reach customers who need your skills — whether you are a plumber, a
            makeup artist or a yoga instructor.
          </p>
          <Link
            to="/provider"
            className="mt-8 inline-flex items-center gap-2 rounded-lg bg-white px-4 py-2.5 text-sm font-semibold text-brand-900 shadow-sm transition-colors hover:bg-brand-50"
          >
            Become a provider
            <ArrowRight className="size-4" aria-hidden />
          </Link>
        </div>
        <ul className="space-y-4">
          {PROVIDER_BENEFITS.map((benefit) => (
            <li key={benefit} className="flex gap-3 text-brand-50">
              <CircleCheck
                className="mt-0.5 size-5 shrink-0 text-emerald-400"
                aria-hidden
              />
              {benefit}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function SectionHeading({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description?: string;
}) {
  return (
    <div className="mx-auto max-w-2xl text-center">
      <p className="text-sm font-semibold tracking-wider text-brand-600 uppercase">
        {eyebrow}
      </p>
      <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
        {title}
      </h2>
      {description && (
        <p className="mt-4 text-lg text-slate-600">{description}</p>
      )}
    </div>
  );
}

function FeatureCard({ feature, label }: { feature: Feature; label?: string }) {
  const { icon: Icon, title, text } = feature;
  return (
    <li className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex items-center gap-3">
        <span className="flex size-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
          <Icon className="size-5" aria-hidden />
        </span>
        {label && (
          <span className="text-sm font-semibold text-slate-400">{label}</span>
        )}
      </div>
      <h3 className="mt-4 text-lg font-semibold text-slate-900">{title}</h3>
      <p className="mt-2 leading-relaxed text-slate-600">{text}</p>
    </li>
  );
}

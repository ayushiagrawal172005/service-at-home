import { ChevronRight, CircleCheck, Clock } from "lucide-react";
import { Link, useParams } from "react-router";
import { categoryLook } from "./categoryLook";
import { useCategory } from "./hooks";

/** One category and the services inside it. */
export function CategoryPage() {
  const { slug = "" } = useParams();
  const { data: category } = useCategory(slug);

  if (!category) {
    return (
      <p role="status" className="py-28 text-center text-sm text-slate-500">
        Loading…
      </p>
    );
  }

  const { Icon, tint } = categoryLook(category.slug);
  return (
    <div className="flex-1 bg-slate-50">
      <section className="border-b border-slate-200 bg-linear-to-b from-brand-50 to-white">
        <div className="mx-auto max-w-6xl px-6 py-12 sm:py-16">
          <nav
            aria-label="Breadcrumb"
            className="flex items-center gap-1.5 text-sm text-slate-500"
          >
            <Link to="/#services" className="hover:text-slate-900">
              All services
            </Link>
            <ChevronRight className="size-4" aria-hidden />
            <span className="text-slate-700">{category.name}</span>
          </nav>
          <div className="mt-6 flex items-start gap-5">
            <span
              className={`flex size-14 shrink-0 items-center justify-center rounded-2xl ${tint}`}
            >
              <Icon className="size-7" aria-hidden />
            </span>
            <div>
              <h1 className="text-3xl font-bold tracking-tight text-slate-900">
                {category.name}
              </h1>
              <p className="mt-2 max-w-2xl text-lg text-slate-600">
                {category.description}
              </p>
            </div>
          </div>
        </div>
      </section>
      <div className="mx-auto max-w-6xl px-6 py-12">
        <p className="flex items-center gap-2 rounded-xl bg-white px-4 py-3 text-sm text-slate-600 ring-1 ring-slate-200">
          <Clock className="size-4 shrink-0 text-brand-600" aria-hidden />
          We are verifying the first professionals here. Booking opens as soon
          as they are approved.
        </p>
        <h2 className="mt-10 text-lg font-semibold text-slate-900">
          Services in this category
        </h2>
        {category.subcategories.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500">
            No services have been added here yet.
          </p>
        ) : (
          <ul className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {category.subcategories.map((service) => (
              <li
                key={service.id}
                className="flex items-center gap-3 rounded-xl bg-white px-4 py-3.5 font-medium text-slate-800 shadow-xs ring-1 ring-slate-200"
              >
                <CircleCheck
                  className="size-5 shrink-0 text-brand-500"
                  aria-hidden
                />
                {service.name}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

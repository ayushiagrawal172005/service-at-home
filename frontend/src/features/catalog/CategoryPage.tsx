import { ArrowRight, ChevronRight, CircleCheck } from "lucide-react";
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
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-semibold text-slate-900">
            Services in this category
          </h2>
          <Link
            to={`/search?category=${category.slug}`}
            className="inline-flex items-center gap-1 text-sm font-semibold text-brand-600 hover:text-brand-700"
          >
            See all professionals
            <ArrowRight className="size-4" aria-hidden />
          </Link>
        </div>
        {category.subcategories.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500">
            No services have been added here yet.
          </p>
        ) : (
          <ul className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {category.subcategories.map((service) => (
              <li key={service.id}>
                <Link
                  to={`/search?category=${service.slug}`}
                  className="flex items-center gap-3 rounded-xl bg-white px-4 py-3.5 font-medium text-slate-800 shadow-xs ring-1 ring-slate-200 transition hover:shadow-md hover:ring-brand-300"
                >
                  <CircleCheck
                    className="size-5 shrink-0 text-brand-500"
                    aria-hidden
                  />
                  <span className="flex-1">{service.name}</span>
                  <ChevronRight
                    className="size-4 shrink-0 text-slate-400"
                    aria-hidden
                  />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

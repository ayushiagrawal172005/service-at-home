import { SearchX } from "lucide-react";
import { Link, useSearchParams } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { SelectField } from "../../components/ui/SelectField";
import { TextField } from "../../components/ui/TextField";
import { formError, formValues } from "../../lib/forms";
import { toPaise } from "../../lib/money";
import { useCategories } from "../catalog/hooks";
import {
  useSearch,
  type PricingModel,
  type SearchFilters,
  type SortOrder,
} from "./hooks";
import { ListingCard } from "./ListingCard";
import { PRICING_MODELS } from "./pricing";

/** The page's address holds the filters, so a search can be shared or bookmarked. */
const FILTER_FIELDS = [
  "q",
  "city",
  "category",
  "type",
  "min",
  "max",
  "sort",
] as const;

const SORTS: { value: SortOrder; label: string }[] = [
  { value: "recommended", label: "Recommended" },
  { value: "price_low", label: "Lowest price" },
  { value: "price_high", label: "Highest price" },
  { value: "experience", label: "Most experienced" },
  { value: "newest", label: "Newest" },
];

export function SearchPage() {
  const [params, setParams] = useSearchParams();
  const { data: results, error, isPending } = useSearch(filtersFrom(params));
  const keyword = params.get("q");

  function applyFilters(form: HTMLFormElement) {
    const next = new URLSearchParams();
    for (const [name, value] of Object.entries(
      formValues(form, FILTER_FIELDS),
    )) {
      if (value.trim()) next.set(name, value.trim());
    }
    setParams(next);
  }

  function goToPage(page: number) {
    const next = new URLSearchParams(params);
    next.set("page", String(page));
    setParams(next);
    window.scrollTo({ top: 0 });
  }

  return (
    <div className="flex-1 bg-slate-50">
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-12">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          {keyword ? `Services matching “${keyword}”` : "Find a service"}
        </h1>
        {results && (
          <p className="mt-1 text-sm text-slate-600" role="status">
            {results.total === 1
              ? "1 service found"
              : `${results.total} services found`}
          </p>
        )}
        <div className="mt-8 grid gap-8 lg:grid-cols-[17rem_1fr]">
          <Filters
            key={params.toString()}
            params={params}
            onApply={applyFilters}
          />
          <section aria-label="Results" className="min-w-0">
            {error && <Alert tone="error">{formError(error, [])}</Alert>}
            {isPending && <p className="text-sm text-slate-500">Loading…</p>}
            {results?.items.length === 0 && <NoResults />}
            <ul className="space-y-4">
              {results?.items.map((listing) => (
                <ListingCard key={listing.id} listing={listing} />
              ))}
            </ul>
            {results && results.pages > 1 && (
              <Pagination
                page={results.page}
                pages={results.pages}
                onChange={goToPage}
              />
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

interface FiltersProps {
  params: URLSearchParams;
  onApply: (form: HTMLFormElement) => void;
}

function Filters({ params, onApply }: FiltersProps) {
  const { data: categories = [] } = useCategories();
  const applyNow = (element: HTMLInputElement | HTMLSelectElement) =>
    element.form && onApply(element.form);

  return (
    <form
      aria-label="Filters"
      onSubmit={(event) => {
        event.preventDefault();
        onApply(event.currentTarget);
      }}
      className="space-y-5 self-start rounded-2xl bg-white p-5 shadow-xs ring-1 ring-slate-200"
    >
      <TextField
        label="Keyword"
        name="q"
        type="search"
        defaultValue={params.get("q") ?? ""}
      />
      <TextField
        label="City"
        name="city"
        defaultValue={params.get("city") ?? ""}
      />
      <SelectField
        label="Category"
        name="category"
        defaultValue={params.get("category") ?? ""}
        onChange={(event) => applyNow(event.currentTarget)}
      >
        <option value="">All categories</option>
        {categories.map((category) => [
          <option key={category.slug} value={category.slug}>
            {category.name}
          </option>,
          ...category.subcategories.map((subcategory) => (
            <option key={subcategory.slug} value={subcategory.slug}>
              {"   "}
              {subcategory.name}
            </option>
          )),
        ])}
      </SelectField>
      <fieldset>
        <legend className="text-sm font-medium text-slate-700">Pricing</legend>
        <div className="mt-2 space-y-1.5">
          {[{ value: "", label: "Any" }, ...PRICING_MODELS].map((option) => (
            <label
              key={option.value}
              className="flex items-center gap-2 text-sm text-slate-700"
            >
              <input
                type="radio"
                name="type"
                value={option.value}
                defaultChecked={(params.get("type") ?? "") === option.value}
                onChange={(event) => applyNow(event.currentTarget)}
                className="size-4 accent-brand-600"
              />
              {option.label}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="grid grid-cols-2 gap-3">
        <TextField
          label="Min price"
          name="min"
          type="number"
          min={0}
          leading="₹"
          defaultValue={params.get("min") ?? ""}
        />
        <TextField
          label="Max price"
          name="max"
          type="number"
          min={0}
          leading="₹"
          defaultValue={params.get("max") ?? ""}
        />
      </div>
      <SelectField
        label="Sort by"
        name="sort"
        defaultValue={params.get("sort") ?? "recommended"}
        onChange={(event) => applyNow(event.currentTarget)}
      >
        {SORTS.map((sort) => (
          <option key={sort.value} value={sort.value}>
            {sort.label}
          </option>
        ))}
      </SelectField>
      <div className="flex items-center gap-3">
        <button
          type="submit"
          className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-brand-700"
        >
          Apply filters
        </button>
        <Link
          to="/search"
          className="text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          Clear all
        </Link>
      </div>
    </form>
  );
}

function NoResults() {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
      <SearchX className="mx-auto size-8 text-slate-400" aria-hidden />
      <p className="mt-3 font-medium text-slate-900">
        No services match your search
      </p>
      <p className="mt-1 text-sm text-slate-600">
        Try fewer words, another city, or a wider price range.
      </p>
      <Link
        to="/search"
        className="mt-4 inline-block text-sm font-semibold text-brand-600 hover:text-brand-700"
      >
        Clear all filters
      </Link>
    </div>
  );
}

interface PaginationProps {
  page: number;
  pages: number;
  onChange: (page: number) => void;
}

function Pagination({ page, pages, onChange }: PaginationProps) {
  const buttonClasses =
    "rounded-lg px-3.5 py-2 text-sm font-medium text-slate-700 ring-1 ring-slate-200 bg-white hover:bg-slate-50 disabled:opacity-40";
  return (
    <nav aria-label="Pages" className="mt-8 flex items-center justify-between">
      <button
        type="button"
        disabled={page <= 1}
        onClick={() => onChange(page - 1)}
        className={buttonClasses}
      >
        Previous
      </button>
      <span className="text-sm text-slate-600">
        Page {page} of {pages}
      </span>
      <button
        type="button"
        disabled={page >= pages}
        onClick={() => onChange(page + 1)}
        className={buttonClasses}
      >
        Next
      </button>
    </nav>
  );
}

/** The page address's filters, in the API's terms (prices in the address are rupees). */
function filtersFrom(params: URLSearchParams): SearchFilters {
  const value = (name: string) => params.get(name) ?? undefined;
  const rupees = (name: string) => {
    const text = params.get(name);
    return text ? toPaise(text) : undefined;
  };
  return {
    q: value("q"),
    category: value("category"),
    city: value("city"),
    min_price_paise: rupees("min"),
    max_price_paise: rupees("max"),
    pricing_model: value("type") as PricingModel | undefined,
    sort: value("sort") as SortOrder | undefined,
    page: params.has("page") ? Number(params.get("page")) : undefined,
  };
}

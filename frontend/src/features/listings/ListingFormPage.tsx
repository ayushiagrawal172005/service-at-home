import { ArrowLeft } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Panel } from "../../components/ui/Panel";
import { SelectField } from "../../components/ui/SelectField";
import { TextArea } from "../../components/ui/TextArea";
import { TextField } from "../../components/ui/TextField";
import { fieldError, formError, formValues } from "../../lib/forms";
import { toPaise } from "../../lib/money";
import { useCategories, type Category } from "../catalog/hooks";
import { useOwnProvider } from "../provider/hooks";
import {
  useOwnListings,
  useSaveListing,
  type OwnListing,
  type PricingModel,
} from "./hooks";
import { durationText, JOB_DURATIONS, PRICING_MODELS, UNITS } from "./pricing";

const FIELDS = [
  "category_id",
  "title",
  "description",
  "price",
  "min_units",
  "max_units",
  "duration_minutes",
  "city",
] as const;

/** The fields the server may blame, as this form names them. */
const SERVER_FIELDS = [...FIELDS, "price_paise", "pricing_model"];

interface ListingFormProps {
  categories: Category[];
  defaultCity: string;
  listing?: OwnListing;
}

/** Adds a service at /provider/listings/new, or edits the one in the address. */
export function ListingFormPage() {
  const { listingId } = useParams();
  const { data: listings } = useOwnListings();
  const { data: categories } = useCategories();
  const { data: provider, isPending } = useOwnProvider();

  // The form starts from these, so it waits for all of them to arrive.
  if (!categories || isPending || (listingId && !listings)) {
    return (
      <p role="status" className="text-sm text-slate-500">
        Loading…
      </p>
    );
  }
  const defaultCity = provider?.city ?? "";
  if (!listingId) {
    return <ListingForm categories={categories} defaultCity={defaultCity} />;
  }
  const listing = listings?.find((own) => String(own.id) === listingId);
  if (!listing) {
    return <Alert tone="error">This service was not found.</Alert>;
  }
  return (
    <ListingForm
      categories={categories}
      defaultCity={defaultCity}
      listing={listing}
    />
  );
}

function ListingForm({ categories, defaultCity, listing }: ListingFormProps) {
  const navigate = useNavigate();
  const save = useSaveListing(listing?.id);
  const [model, setModel] = useState<PricingModel>(
    listing?.pricing_model ?? "hourly",
  );

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = formValues(event.currentTarget, FIELDS);
    const isFixed = model === "fixed";
    save.mutate(
      {
        category_id: Number(values.category_id),
        title: values.title,
        description: values.description,
        pricing_model: model,
        price_paise: toPaise(values.price),
        min_units: isFixed ? 1 : Number(values.min_units),
        max_units: isFixed ? 1 : Number(values.max_units),
        duration_minutes: isFixed ? Number(values.duration_minutes) : null,
        city: values.city,
        is_active: listing?.is_active ?? true,
      },
      { onSuccess: () => navigate("/provider/listings") },
    );
  }

  const error = save.error;
  const problem = formError(error, SERVER_FIELDS);
  return (
    <>
      <Link
        to="/provider/listings"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        <ArrowLeft className="size-4" aria-hidden />
        Your services
      </Link>
      <Panel
        title={listing ? "Edit service" : "Add a service"}
        description="Describe one service clearly, so customers know exactly what they are booking."
      >
        <form onSubmit={handleSubmit} className="space-y-6">
          {problem && <Alert tone="error">{problem}</Alert>}
          <SelectField
            label="Category"
            name="category_id"
            defaultValue={listing?.category.id ?? ""}
            required
            error={fieldError(error, "category_id")}
          >
            <option value="" disabled>
              Choose a category
            </option>
            {categories.map((category) => (
              <optgroup key={category.id} label={category.name}>
                <option value={category.id}>{category.name} (general)</option>
                {category.subcategories.map((subcategory) => (
                  <option key={subcategory.id} value={subcategory.id}>
                    {subcategory.name}
                  </option>
                ))}
              </optgroup>
            ))}
          </SelectField>
          <TextField
            label="Title"
            name="title"
            placeholder="Ceiling fan installation"
            defaultValue={listing?.title}
            required
            minLength={5}
            maxLength={100}
            error={fieldError(error, "title")}
          />
          <TextArea
            label="Description"
            name="description"
            hint="At least 20 characters: what is included, what the customer should have ready."
            defaultValue={listing?.description}
            required
            minLength={20}
            maxLength={2000}
            error={fieldError(error, "description")}
          />
          <fieldset>
            <legend className="text-sm font-medium text-slate-700">
              How do you charge?
            </legend>
            <div className="mt-2 grid gap-3 sm:grid-cols-3">
              {PRICING_MODELS.map((option) => (
                <label
                  key={option.value}
                  className="cursor-pointer rounded-xl p-4 ring-1 ring-slate-300 transition has-checked:bg-brand-50 has-checked:ring-2 has-checked:ring-brand-500"
                >
                  <input
                    type="radio"
                    name="pricing_model"
                    value={option.value}
                    checked={model === option.value}
                    onChange={() => setModel(option.value)}
                    className="sr-only"
                  />
                  <span className="block text-sm font-semibold text-slate-900">
                    {option.label}
                  </span>
                  <span className="mt-0.5 block text-xs text-slate-600">
                    {option.hint}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          <div className="grid gap-5 sm:grid-cols-3">
            <TextField
              label={
                model === "fixed"
                  ? "Price for the job"
                  : `Price per ${UNITS[model][0]}`
              }
              name="price"
              type="number"
              min={1}
              step="0.01"
              leading="₹"
              defaultValue={listing ? listing.price_paise / 100 : ""}
              required
              error={fieldError(error, "price_paise")}
            />
            {model === "fixed" ? (
              <SelectField
                label="How long the job takes"
                name="duration_minutes"
                defaultValue={listing?.duration_minutes ?? 60}
                error={fieldError(error, "duration_minutes")}
              >
                {JOB_DURATIONS.map((minutes) => (
                  <option key={minutes} value={minutes}>
                    {durationText(minutes)}
                  </option>
                ))}
              </SelectField>
            ) : (
              <>
                <TextField
                  label={`Fewest ${UNITS[model][1]}`}
                  name="min_units"
                  type="number"
                  min={1}
                  defaultValue={listing?.min_units ?? 1}
                  required
                  error={fieldError(error, "min_units")}
                />
                <TextField
                  label={`Most ${UNITS[model][1]}`}
                  name="max_units"
                  type="number"
                  min={1}
                  defaultValue={
                    listing?.max_units ?? (model === "hourly" ? 8 : 7)
                  }
                  required
                  error={fieldError(error, "max_units")}
                />
              </>
            )}
          </div>
          <TextField
            label="City"
            name="city"
            defaultValue={listing?.city ?? defaultCity}
            required
            maxLength={60}
            error={fieldError(error, "city")}
          />
          <Button
            type="submit"
            isLoading={save.isPending}
            className="sm:w-auto"
          >
            {listing ? "Save changes" : "Add service"}
          </Button>
        </form>
      </Panel>
    </>
  );
}

import { useId, useState, type FormEvent, type ReactNode } from "react";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Panel } from "../../components/ui/Panel";
import { TextField } from "../../components/ui/TextField";
import { fieldError, formError, formValues } from "../../lib/forms";
import {
  useAddCategory,
  useAdminCategories,
  useUpdateCategory,
  type AdminCategory,
  type CategorySettings,
} from "./hooks";

// The commission field holds a percent; the server names it in basis points.
const NEW_FIELDS = [
  "name",
  "description",
  "parent_id",
  "commission_bps",
] as const;
const EDIT_FIELDS = [
  "name",
  "description",
  "sort_order",
  "commission_bps",
] as const;

/** Where administrators manage the categories customers browse. */
export function AdminCategoriesPage() {
  const { data: categories = [], error } = useAdminCategories();
  return (
    <div className="flex-1 bg-slate-50">
      <div className="mx-auto max-w-4xl space-y-6 px-4 py-10 sm:px-6 sm:py-14">
        <div>
          <p className="text-sm font-semibold text-brand-600">Admin</p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-900">
            Service categories
          </h1>
          <p className="mt-2 text-slate-600">
            Customers browse these categories. Disabled ones are hidden from
            them.
          </p>
        </div>
        {error && <Alert tone="error">{formError(error, [])}</Alert>}
        <NewCategoryForm categories={categories} />
        <Panel
          title="All categories"
          description="Lower positions come first; categories in the same position are sorted by name."
        >
          <ul className="divide-y divide-slate-100">
            {categories.map((category) => (
              <li key={category.id} className="py-2">
                <CategoryRow category={category} />
                {category.subcategories.length > 0 && (
                  <ul className="mt-1 ml-3 border-l border-slate-200 pl-4">
                    {category.subcategories.map((subcategory) => (
                      <li key={subcategory.id}>
                        <CategoryRow category={subcategory} />
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </div>
  );
}

function NewCategoryForm({ categories }: { categories: AdminCategory[] }) {
  const addCategory = useAddCategory();

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = formValues(form, NEW_FIELDS);
    const newCategory = {
      name: values.name,
      description: values.description,
      parent_id: values.parent_id ? Number(values.parent_id) : null,
      commission_bps: toBasisPoints(values.commission_bps),
    };
    addCategory.mutate(newCategory, { onSuccess: () => form.reset() });
  }

  const error = addCategory.error;
  const problem = formError(error, NEW_FIELDS);
  return (
    <Panel
      title="Add a category"
      description="Add a main category, or pick one under “Inside” to add a service to it."
    >
      <form onSubmit={handleSubmit} className="space-y-5">
        {problem && <Alert tone="error">{problem}</Alert>}
        {addCategory.isSuccess && (
          <Alert tone="success">{addCategory.data.name} was added.</Alert>
        )}
        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="Name"
            name="name"
            required
            maxLength={60}
            error={fieldError(error, "name")}
          />
          <SelectField
            label="Inside"
            name="parent_id"
            error={fieldError(error, "parent_id")}
          >
            <option value="">Nothing (a main category)</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </SelectField>
          <TextField
            label="Description (optional)"
            name="description"
            maxLength={300}
            error={fieldError(error, "description")}
          />
          <CommissionField error={fieldError(error, "commission_bps")} />
        </div>
        <Button
          type="submit"
          isLoading={addCategory.isPending}
          className="sm:w-auto"
        >
          Add category
        </Button>
      </form>
    </Panel>
  );
}

function CategoryRow({ category }: { category: AdminCategory }) {
  const [isEditing, setIsEditing] = useState(false);
  const toggle = useUpdateCategory();

  if (isEditing) {
    return (
      <CategoryEditor category={category} onDone={() => setIsEditing(false)} />
    );
  }

  const switchTo = category.is_active ? "Disable" : "Enable";
  const settings = { ...settingsOf(category), is_active: !category.is_active };
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 py-2">
      <div className="min-w-0 flex-1">
        <p className="flex items-center gap-2 font-medium text-slate-900">
          {category.name}
          {!category.is_active && (
            <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-600">
              Disabled
            </span>
          )}
        </p>
        <p className="mt-0.5 text-sm text-slate-500">
          Commission {commissionLabel(category.commission_bps)} · Position{" "}
          {category.sort_order}
        </p>
        {toggle.error && (
          <p className="mt-1 text-sm text-red-600">
            {formError(toggle.error, [])}
          </p>
        )}
      </div>
      <div className="flex gap-1">
        <RowButton
          label={`Edit ${category.name}`}
          onClick={() => setIsEditing(true)}
        >
          Edit
        </RowButton>
        <RowButton
          label={`${switchTo} ${category.name}`}
          onClick={() => toggle.mutate({ id: category.id, settings })}
          disabled={toggle.isPending}
        >
          {switchTo}
        </RowButton>
      </div>
    </div>
  );
}

interface CategoryEditorProps {
  category: AdminCategory;
  onDone: () => void;
}

function CategoryEditor({ category, onDone }: CategoryEditorProps) {
  const update = useUpdateCategory();

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = formValues(event.currentTarget, EDIT_FIELDS);
    const settings: CategorySettings = {
      ...settingsOf(category),
      name: values.name,
      description: values.description,
      sort_order: Number(values.sort_order),
      commission_bps: toBasisPoints(values.commission_bps),
    };
    update.mutate({ id: category.id, settings }, { onSuccess: onDone });
  }

  const error = update.error;
  const problem = formError(error, EDIT_FIELDS);
  return (
    <form
      onSubmit={handleSubmit}
      aria-label={`Edit ${category.name}`}
      className="my-2 space-y-4 rounded-xl bg-slate-50 p-4 ring-1 ring-slate-200"
    >
      {problem && <Alert tone="error">{problem}</Alert>}
      <div className="grid gap-4 sm:grid-cols-2">
        <TextField
          label="Name"
          name="name"
          defaultValue={category.name}
          required
          maxLength={60}
          error={fieldError(error, "name")}
        />
        <TextField
          label="Description"
          name="description"
          defaultValue={category.description}
          maxLength={300}
          error={fieldError(error, "description")}
        />
        <TextField
          label="Position"
          name="sort_order"
          type="number"
          min={0}
          max={999}
          required
          defaultValue={category.sort_order}
          hint="Lower numbers come first."
          error={fieldError(error, "sort_order")}
        />
        <CommissionField
          defaultValue={toPercent(category.commission_bps)}
          error={fieldError(error, "commission_bps")}
        />
      </div>
      <div className="flex gap-2">
        <Button type="submit" isLoading={update.isPending} className="w-auto">
          Save
        </Button>
        <RowButton label="Cancel" onClick={onDone}>
          Cancel
        </RowButton>
      </div>
    </form>
  );
}

function CommissionField(props: { defaultValue?: string; error?: string }) {
  return (
    <TextField
      label="Commission (%)"
      name="commission_bps"
      type="number"
      min={0}
      max={50}
      step={0.01}
      placeholder="Platform default"
      hint="Leave empty to use the platform default."
      {...props}
    />
  );
}

interface SelectFieldProps {
  label: string;
  name: string;
  error?: string;
  children: ReactNode;
}

function SelectField({ label, name, error, children }: SelectFieldProps) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-slate-700">
        {label}
      </label>
      <select
        id={id}
        name={name}
        aria-invalid={error ? true : undefined}
        className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 shadow-xs focus:border-brand-500 focus:ring-4 focus:ring-brand-500/20 focus:outline-none"
      >
        {children}
      </select>
      {error && <p className="mt-1.5 text-sm text-red-600">{error}</p>}
    </div>
  );
}

interface RowButtonProps {
  label: string;
  onClick: () => void;
  disabled?: boolean;
  children: ReactNode;
}

function RowButton({ label, onClick, disabled, children }: RowButtonProps) {
  return (
    <button
      type="button"
      aria-label={label}
      onClick={onClick}
      disabled={disabled}
      className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-700 ring-1 ring-slate-200 transition-colors hover:bg-slate-50 disabled:opacity-50"
    >
      {children}
    </button>
  );
}

function settingsOf(category: AdminCategory): CategorySettings {
  const { name, description, sort_order, is_active, commission_bps } = category;
  return { name, description, sort_order, is_active, commission_bps };
}

/** "12.5" percent becomes 1250 basis points; empty means the platform default. */
function toBasisPoints(percent: string): number | null {
  return percent.trim() === "" ? null : Math.round(Number(percent) * 100);
}

function toPercent(basisPoints: number | null): string {
  return basisPoints === null ? "" : String(basisPoints / 100);
}

function commissionLabel(basisPoints: number | null): string {
  return basisPoints === null ? "platform default" : `${basisPoints / 100}%`;
}

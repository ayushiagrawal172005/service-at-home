import { MapPin } from "lucide-react";
import type { FormEvent } from "react";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Panel } from "../../components/ui/Panel";
import { TextField } from "../../components/ui/TextField";
import { fieldError, formError, formValues } from "../../lib/forms";
import {
  useAddAddress,
  useAddresses,
  useRemoveAddress,
  type Address,
} from "./hooks";

const FIELDS = ["label", "line1", "line2", "city", "state", "pincode"] as const;

export function AddressesPage() {
  return (
    <>
      <SavedAddresses />
      <NewAddressForm />
    </>
  );
}

function SavedAddresses() {
  const { data: addresses, error } = useAddresses();
  const removeAddress = useRemoveAddress();
  const problem = formError(error ?? removeAddress.error, []);

  return (
    <Panel
      title="Saved addresses"
      description="Pick one when you book, instead of typing it each time. You can save up to 10."
    >
      {problem && <Alert tone="error">{problem}</Alert>}
      {addresses?.length === 0 && (
        <p className="rounded-xl border border-dashed border-slate-300 px-4 py-8 text-center text-sm text-slate-500">
          No saved addresses yet. Add your first one below.
        </p>
      )}
      <ul className="space-y-3">
        {addresses?.map((address) => (
          <AddressCard
            key={address.id}
            address={address}
            isRemoving={
              removeAddress.isPending && removeAddress.variables === address.id
            }
            onRemove={() => removeAddress.mutate(address.id)}
          />
        ))}
      </ul>
    </Panel>
  );
}

interface AddressCardProps {
  address: Address;
  isRemoving: boolean;
  onRemove: () => void;
}

function AddressCard({ address, isRemoving, onRemove }: AddressCardProps) {
  const lines = [address.line1, address.line2, address.city]
    .filter(Boolean)
    .join(", ");
  return (
    <li className="flex items-start gap-3 rounded-xl p-4 ring-1 ring-slate-200">
      <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
        <MapPin className="size-4" aria-hidden />
      </span>
      <div className="min-w-0 flex-1">
        <p className="font-medium text-slate-900">{address.label}</p>
        <p className="mt-0.5 text-sm text-slate-600">
          {lines}, {address.state} {address.pincode}
        </p>
      </div>
      <button
        type="button"
        onClick={onRemove}
        disabled={isRemoving}
        aria-label={`Remove ${address.label}`}
        className="rounded-lg px-2.5 py-1.5 text-sm font-medium text-red-600 transition-colors hover:bg-red-50 disabled:opacity-50"
      >
        {isRemoving ? "Removing…" : "Remove"}
      </button>
    </li>
  );
}

function NewAddressForm() {
  const addAddress = useAddAddress();

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    addAddress.mutate(formValues(form, FIELDS), {
      onSuccess: () => form.reset(),
    });
  }

  const error = addAddress.error;
  const problem = formError(error, FIELDS);
  return (
    <Panel title="Add an address">
      <form onSubmit={handleSubmit} className="space-y-5">
        {problem && <Alert tone="error">{problem}</Alert>}
        {addAddress.isSuccess && <Alert tone="success">Address saved.</Alert>}
        <div className="grid gap-5 sm:grid-cols-6">
          <div className="sm:col-span-6">
            <TextField
              label="Label"
              name="label"
              placeholder="Home, Office, Parents' home…"
              required
              maxLength={30}
              error={fieldError(error, "label")}
            />
          </div>
          <div className="sm:col-span-6">
            <TextField
              label="House / flat and street"
              name="line1"
              autoComplete="address-line1"
              required
              maxLength={100}
              error={fieldError(error, "line1")}
            />
          </div>
          <div className="sm:col-span-6">
            <TextField
              label="Area or landmark (optional)"
              name="line2"
              autoComplete="address-line2"
              maxLength={100}
              error={fieldError(error, "line2")}
            />
          </div>
          <div className="sm:col-span-2">
            <TextField
              label="City"
              name="city"
              autoComplete="address-level2"
              required
              error={fieldError(error, "city")}
            />
          </div>
          <div className="sm:col-span-2">
            <TextField
              label="State"
              name="state"
              autoComplete="address-level1"
              required
              error={fieldError(error, "state")}
            />
          </div>
          <div className="sm:col-span-2">
            <TextField
              label="PIN code"
              name="pincode"
              autoComplete="postal-code"
              inputMode="numeric"
              maxLength={7}
              required
              error={fieldError(error, "pincode")}
            />
          </div>
        </div>
        <Button
          type="submit"
          isLoading={addAddress.isPending}
          className="sm:w-auto"
        >
          Save address
        </Button>
      </form>
    </Panel>
  );
}

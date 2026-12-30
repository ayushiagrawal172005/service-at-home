import type { FormEvent } from "react";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Panel } from "../../components/ui/Panel";
import { TextField } from "../../components/ui/TextField";
import { fieldError, formError, formValues } from "../../lib/forms";
import { useCurrentUser } from "../auth/hooks";
import { useUpdateProfile } from "./hooks";

const FIELDS = ["full_name", "city"] as const;
const FIXED_HINT = "This can't be changed yet.";

export function ProfilePage() {
  const { data: user } = useCurrentUser();
  const updateProfile = useUpdateProfile();
  if (!user) return null;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    updateProfile.mutate(formValues(event.currentTarget, FIELDS));
  }

  const problem = formError(updateProfile.error, FIELDS);
  return (
    <Panel
      title="Personal details"
      description="Professionals see your name when you book."
    >
      <form onSubmit={handleSubmit} className="space-y-5">
        {problem && <Alert tone="error">{problem}</Alert>}
        {updateProfile.isSuccess && (
          <Alert tone="success">Your details have been saved.</Alert>
        )}
        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="Full name"
            name="full_name"
            autoComplete="name"
            defaultValue={user.full_name}
            required
            minLength={2}
            maxLength={100}
            error={fieldError(updateProfile.error, "full_name")}
          />
          <TextField
            label="City"
            name="city"
            autoComplete="address-level2"
            defaultValue={user.city}
            required
            minLength={2}
            maxLength={60}
            error={fieldError(updateProfile.error, "city")}
          />
          <TextField
            label="Email"
            name="email"
            value={user.email}
            disabled
            hint={FIXED_HINT}
          />
          <TextField
            label="Mobile number"
            name="phone"
            leading="+91"
            value={user.phone}
            disabled
            hint={FIXED_HINT}
          />
        </div>
        <Button
          type="submit"
          isLoading={updateProfile.isPending}
          className="sm:w-auto"
        >
          Save changes
        </Button>
      </form>
    </Panel>
  );
}

import { useState, type FormEvent } from "react";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Panel } from "../../components/ui/Panel";
import { TextField } from "../../components/ui/TextField";
import { fieldError, formError, formValues } from "../../lib/forms";
import { useChangePassword } from "./hooks";

const FIELDS = [
  "current_password",
  "new_password",
  "confirm_password",
] as const;

export function AccountSecurityPage() {
  const changePassword = useChangePassword();
  const [passwordsDiffer, setPasswordsDiffer] = useState(false);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = formValues(form, FIELDS);
    const differ = values.new_password !== values.confirm_password;
    setPasswordsDiffer(differ);
    if (differ) return;
    changePassword.mutate(
      {
        current_password: values.current_password,
        new_password: values.new_password,
      },
      { onSuccess: () => form.reset() },
    );
  }

  const problem = formError(changePassword.error, FIELDS);
  return (
    <Panel
      title="Change password"
      description="Your other devices will be logged out when you change it."
    >
      <form onSubmit={handleSubmit} className="max-w-md space-y-5">
        {problem && <Alert tone="error">{problem}</Alert>}
        {changePassword.isSuccess && (
          <Alert tone="success">
            Password changed. Your other devices have been logged out.
          </Alert>
        )}
        <TextField
          label="Current password"
          name="current_password"
          type="password"
          autoComplete="current-password"
          required
          error={fieldError(changePassword.error, "current_password")}
        />
        <TextField
          label="New password"
          name="new_password"
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          hint="At least 8 characters, including a letter and a number."
          error={fieldError(changePassword.error, "new_password")}
        />
        <TextField
          label="Confirm new password"
          name="confirm_password"
          type="password"
          autoComplete="new-password"
          required
          error={
            passwordsDiffer ? "The two passwords do not match." : undefined
          }
        />
        <Button
          type="submit"
          isLoading={changePassword.isPending}
          className="sm:w-auto"
        >
          Change password
        </Button>
      </form>
    </Panel>
  );
}

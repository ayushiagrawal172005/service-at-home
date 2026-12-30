import type { FormEvent } from "react";
import { Navigate, useLocation } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { TextField } from "../../components/ui/TextField";
import { FormPage } from "./FormPage";
import { fieldError, formError, formValues } from "../../lib/forms";
import { useCurrentUser, useLogIn } from "./hooks";

const FIELDS = ["identifier", "password"] as const;

/** Where a visitor sent here by a protected page should return to. */
export interface LogInRedirect {
  from?: string;
}

export function LogInPage() {
  const { data: user } = useCurrentUser();
  const logIn = useLogIn();
  const redirect = useLocation().state as LogInRedirect | null;
  if (user) return <Navigate to={redirect?.from ?? "/"} replace />;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    logIn.mutate(formValues(event.currentTarget, FIELDS));
  }

  const problem = formError(logIn.error, FIELDS);
  return (
    <FormPage
      title="Welcome back"
      subtitle="Log in to manage your bookings."
      footer={{
        prompt: "New to Service at Home?",
        linkText: "Create an account",
        to: "/signup",
      }}
    >
      <form onSubmit={handleSubmit} className="space-y-5">
        {problem && <Alert tone="error">{problem}</Alert>}
        <TextField
          label="Email or mobile number"
          name="identifier"
          autoComplete="username"
          required
          error={fieldError(logIn.error, "identifier")}
        />
        <TextField
          label="Password"
          name="password"
          type="password"
          autoComplete="current-password"
          required
          error={fieldError(logIn.error, "password")}
        />
        <Button type="submit" isLoading={logIn.isPending}>
          Log in
        </Button>
      </form>
    </FormPage>
  );
}

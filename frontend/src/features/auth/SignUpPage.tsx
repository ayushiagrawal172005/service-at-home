import type { FormEvent } from "react";
import { Navigate } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { TextField } from "../../components/ui/TextField";
import { FormPage } from "./FormPage";
import { fieldError, formError, formValues } from "../../lib/forms";
import { useCurrentUser, useSignUp } from "./hooks";

const FIELDS = ["full_name", "email", "phone", "city", "password"] as const;

export function SignUpPage() {
  const { data: user } = useCurrentUser();
  const signUp = useSignUp();
  if (user) return <Navigate to="/" replace />;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    signUp.mutate(formValues(event.currentTarget, FIELDS));
  }

  const problem = formError(signUp.error, FIELDS);
  return (
    <FormPage
      title="Create your account"
      subtitle="Book trusted professionals in a few taps."
      footer={{
        prompt: "Already have an account?",
        linkText: "Log in",
        to: "/login",
      }}
    >
      <form onSubmit={handleSubmit} className="space-y-5">
        {problem && <Alert tone="error">{problem}</Alert>}
        <TextField
          label="Full name"
          name="full_name"
          autoComplete="name"
          required
          minLength={2}
          maxLength={100}
          error={fieldError(signUp.error, "full_name")}
        />
        <TextField
          label="Email"
          name="email"
          type="email"
          autoComplete="email"
          required
          error={fieldError(signUp.error, "email")}
        />
        <TextField
          label="Mobile number"
          name="phone"
          type="tel"
          leading="+91"
          inputMode="numeric"
          autoComplete="tel-national"
          placeholder="98765 43210"
          required
          error={fieldError(signUp.error, "phone")}
        />
        <TextField
          label="City"
          name="city"
          autoComplete="address-level2"
          required
          minLength={2}
          maxLength={60}
          error={fieldError(signUp.error, "city")}
        />
        <TextField
          label="Password"
          name="password"
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          hint="At least 8 characters, including a letter and a number."
          error={fieldError(signUp.error, "password")}
        />
        <Button type="submit" isLoading={signUp.isPending}>
          Create account
        </Button>
      </form>
    </FormPage>
  );
}

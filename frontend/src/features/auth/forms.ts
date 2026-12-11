import { ApiError } from "../../api/client";

/** Reads the named text fields of a submitted form. */
export function formValues<Name extends string>(
  form: HTMLFormElement,
  names: readonly Name[],
): Record<Name, string> {
  const data = new FormData(form);
  const entries = names.map((name) => [name, String(data.get(name) ?? "")]);
  return Object.fromEntries(entries) as Record<Name, string>;
}

/** The message to show under a field, when the server blamed that field. */
export function fieldError(error: unknown, field: string): string | undefined {
  return error instanceof ApiError && error.field === field
    ? error.message
    : undefined;
}

/** The message to show above the form, when no visible field is to blame. */
export function formError(
  error: unknown,
  fields: readonly string[],
): string | undefined {
  if (!error) return undefined;
  if (!(error instanceof ApiError)) {
    return "Something went wrong. Please try again.";
  }
  return error.field && fields.includes(error.field)
    ? undefined
    : error.message;
}

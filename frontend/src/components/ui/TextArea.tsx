import { useId, type TextareaHTMLAttributes } from "react";

interface TextAreaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  name: string;
  /** Shown under the field in red; replaces the hint. */
  error?: string;
  hint?: string;
}

/** A multi-line text field, styled like TextField. */
export function TextArea({
  label,
  error,
  hint,
  ...textareaProps
}: TextAreaProps) {
  const id = useId();
  const note = error ?? hint;
  const frameColour = error
    ? "border-red-400 focus:ring-red-500/20"
    : "border-slate-300 focus:border-brand-500 focus:ring-brand-500/20";

  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-slate-700">
        {label}
      </label>
      <textarea
        id={id}
        rows={4}
        aria-invalid={error ? true : undefined}
        aria-describedby={note ? `${id}-note` : undefined}
        className={`mt-1.5 block w-full rounded-lg border bg-white px-3.5 py-2.5 text-sm text-slate-900 shadow-xs transition placeholder:text-slate-400 focus:ring-4 focus:outline-none ${frameColour}`}
        {...textareaProps}
      />
      {note && (
        <p
          id={`${id}-note`}
          className={`mt-1.5 text-sm ${error ? "text-red-600" : "text-slate-500"}`}
        >
          {note}
        </p>
      )}
    </div>
  );
}

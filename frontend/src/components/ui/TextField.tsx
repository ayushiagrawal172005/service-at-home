import { Eye, EyeOff } from "lucide-react";
import { useId, useState, type InputHTMLAttributes } from "react";

interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  name: string;
  /** Shown under the field in red; replaces the hint. */
  error?: string;
  hint?: string;
  /** Fixed text before the input, such as a country code. */
  leading?: string;
}

export function TextField({
  label,
  error,
  hint,
  leading,
  type = "text",
  ...inputProps
}: TextFieldProps) {
  const id = useId();
  const [isRevealed, setIsRevealed] = useState(false);
  const isPassword = type === "password";
  const note = error ?? hint;
  const frameColour = error
    ? "border-red-400 focus-within:ring-red-500/20"
    : "border-slate-300 focus-within:border-brand-500 focus-within:ring-brand-500/20";

  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-slate-700">
        {label}
      </label>
      <div
        className={`mt-1.5 flex items-center rounded-lg border bg-white shadow-xs transition focus-within:ring-4 has-disabled:bg-slate-50 has-disabled:shadow-none ${frameColour}`}
      >
        {leading && (
          <span className="border-r border-slate-200 pr-3 pl-3.5 text-sm text-slate-500">
            {leading}
          </span>
        )}
        <input
          id={id}
          type={isPassword && isRevealed ? "text" : type}
          aria-invalid={error ? true : undefined}
          aria-describedby={note ? `${id}-note` : undefined}
          className="w-full min-w-0 rounded-lg bg-transparent px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none disabled:cursor-not-allowed disabled:text-slate-500"
          {...inputProps}
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setIsRevealed(!isRevealed)}
            aria-label={isRevealed ? "Hide password" : "Show password"}
            className="mr-1 rounded-md p-2 text-slate-400 transition-colors hover:text-slate-600 focus-visible:outline-2 focus-visible:outline-brand-600"
          >
            {isRevealed ? (
              <EyeOff className="size-4" aria-hidden />
            ) : (
              <Eye className="size-4" aria-hidden />
            )}
          </button>
        )}
      </div>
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

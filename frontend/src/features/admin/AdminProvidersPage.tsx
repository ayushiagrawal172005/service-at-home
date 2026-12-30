import { Mail, Phone } from "lucide-react";
import { useState } from "react";
import { Alert } from "../../components/ui/Alert";
import { Panel } from "../../components/ui/Panel";
import { TextField } from "../../components/ui/TextField";
import { fieldError, formError } from "../../lib/forms";
import type { VerificationStatus } from "../provider/hooks";
import {
  useAdminProviders,
  useDecideProvider,
  type AdminProvider,
} from "./hooks";

type Decision = "approve" | "reject" | "suspend";

const FILTERS: { status?: VerificationStatus; label: string }[] = [
  { status: "pending", label: "Waiting" },
  { status: "verified", label: "Verified" },
  { status: "suspended", label: "Suspended" },
  { status: "rejected", label: "Not approved" },
  { label: "All" },
];

const STATUS_BADGES: Record<
  VerificationStatus,
  { label: string; colours: string }
> = {
  pending: {
    label: "Waiting",
    colours: "bg-amber-50 text-amber-700 ring-amber-200",
  },
  verified: {
    label: "Verified",
    colours: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  },
  rejected: {
    label: "Not approved",
    colours: "bg-slate-100 text-slate-600 ring-slate-200",
  },
  suspended: {
    label: "Suspended",
    colours: "bg-red-50 text-red-700 ring-red-200",
  },
};

/** The decisions that fit each status, as the server allows them. */
const ACTIONS: Record<
  VerificationStatus,
  { decision: Decision; label: string }[]
> = {
  pending: [
    { decision: "approve", label: "Approve" },
    { decision: "reject", label: "Reject" },
  ],
  verified: [{ decision: "suspend", label: "Suspend" }],
  suspended: [{ decision: "approve", label: "Reinstate" }],
  rejected: [],
};

/** Where admins record their decision after checking a provider's documents. */
export function AdminProvidersPage() {
  const [filter, setFilter] = useState(FILTERS[0]);
  const { data: providers, error } = useAdminProviders(filter.status);

  return (
    <Panel
      title="Provider verification"
      description="Contact each provider to check their ID and qualifications, then record your decision here. Only verified providers can be booked."
    >
      <div className="mb-6 flex flex-wrap gap-2" aria-label="Show providers">
        {FILTERS.map((option) => (
          <button
            key={option.label}
            type="button"
            aria-pressed={option === filter}
            onClick={() => setFilter(option)}
            className={`rounded-full px-3.5 py-1.5 text-sm font-medium transition-colors ${
              option === filter
                ? "bg-brand-600 text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            {option.label}
          </button>
        ))}
      </div>
      {error && <Alert tone="error">{formError(error, [])}</Alert>}
      {providers?.length === 0 && (
        <p className="rounded-xl border border-dashed border-slate-300 px-4 py-8 text-center text-sm text-slate-500">
          No providers here right now.
        </p>
      )}
      <ul className="space-y-4">
        {providers?.map((provider) => (
          <ProviderReview key={provider.id} provider={provider} />
        ))}
      </ul>
    </Panel>
  );
}

function ProviderReview({ provider }: { provider: AdminProvider }) {
  const [note, setNote] = useState("");
  const decide = useDecideProvider();
  const badge = STATUS_BADGES[provider.status];
  const actions = ACTIONS[provider.status];
  const { full_name, phone, email } = provider.user;

  function record(decision: Decision) {
    decide.mutate({ id: provider.id, request: { decision, note } });
  }

  const problem = formError(decide.error, ["note"]);
  return (
    <li className="rounded-xl p-5 ring-1 ring-slate-200">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="font-semibold text-slate-900">
            {provider.display_name}
          </p>
          <p className="text-sm text-slate-600">
            {provider.title} · {provider.city} · {provider.years_experience}{" "}
            years
          </p>
        </div>
        <span
          className={`rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ${badge.colours}`}
        >
          {badge.label}
        </span>
      </div>
      <p className="mt-3 text-sm leading-relaxed whitespace-pre-line text-slate-700">
        {provider.bio}
      </p>
      <div className="mt-4 flex flex-wrap gap-x-5 gap-y-1 rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-700">
        <span className="font-medium">{full_name}</span>
        <a
          href={`tel:+91${phone}`}
          className="inline-flex items-center gap-1.5 hover:text-brand-700"
        >
          <Phone className="size-3.5" aria-hidden />
          {phone}
        </a>
        <a
          href={`mailto:${email}`}
          className="inline-flex items-center gap-1.5 hover:text-brand-700"
        >
          <Mail className="size-3.5" aria-hidden />
          {email}
        </a>
      </div>
      {provider.verification_note && (
        <p className="mt-3 text-sm text-slate-600">
          <span className="font-medium">Last note:</span>{" "}
          {provider.verification_note}
        </p>
      )}
      {actions.length === 0 ? (
        <p className="mt-4 text-sm text-slate-500">
          Waiting for the provider to update their details.
        </p>
      ) : (
        <div className="mt-4 space-y-3 border-t border-slate-100 pt-4">
          {problem && <Alert tone="error">{problem}</Alert>}
          <TextField
            label={`Note to ${provider.display_name}`}
            name="note"
            value={note}
            onChange={(event) => setNote(event.target.value)}
            maxLength={500}
            hint="The provider sees this. Required to reject or suspend."
            error={fieldError(decide.error, "note")}
          />
          <div className="flex flex-wrap gap-2">
            {actions.map(({ decision, label }) => (
              <button
                key={decision}
                type="button"
                onClick={() => record(decision)}
                disabled={decide.isPending}
                aria-label={`${label} ${provider.display_name}`}
                className={`rounded-lg px-4 py-2 text-sm font-semibold transition-colors disabled:opacity-60 ${
                  decision === "approve"
                    ? "bg-brand-600 text-white hover:bg-brand-700"
                    : "text-red-700 ring-1 ring-red-200 hover:bg-red-50"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      )}
    </li>
  );
}

import { Search } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Alert } from "../../components/ui/Alert";
import { Panel } from "../../components/ui/Panel";
import { TextField } from "../../components/ui/TextField";
import { formError } from "../../lib/forms";
import { useCurrentUser } from "../auth/hooks";
import {
  useAdminUsers,
  useChangeAccount,
  type AdminUser,
  type RoleFilter,
} from "./hooks";

const FILTERS: { role?: RoleFilter; label: string }[] = [
  { label: "Everyone" },
  { role: "provider", label: "Providers" },
  { role: "admin", label: "Admins" },
];

/** Where admins find accounts, and suspend or re-activate them. */
export function AdminUsersPage() {
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState(FILTERS[0]);
  const { data: accounts, error } = useAdminUsers(search, filter.role);

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSearch(String(new FormData(event.currentTarget).get("search") ?? ""));
  }

  return (
    <Panel
      title="Users"
      description="Find an account by name, email or mobile number. Suspending someone logs them out everywhere and hides their services."
    >
      <form onSubmit={handleSearch} className="flex items-end gap-2">
        <div className="flex-1">
          <TextField
            label="Search accounts"
            name="search"
            placeholder="Name, email or mobile"
          />
        </div>
        <button
          type="submit"
          aria-label="Search"
          className="rounded-lg bg-brand-600 p-2.5 text-white shadow-sm transition-colors hover:bg-brand-700"
        >
          <Search className="size-5" aria-hidden />
        </button>
      </form>
      <div className="my-5 flex flex-wrap gap-2" aria-label="Show accounts">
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
      {accounts?.length === 0 && (
        <p className="rounded-xl border border-dashed border-slate-300 px-4 py-8 text-center text-sm text-slate-500">
          No accounts match.
        </p>
      )}
      <ul className="divide-y divide-slate-100">
        {accounts?.map((account) => (
          <AccountRow key={account.id} account={account} />
        ))}
      </ul>
    </Panel>
  );
}

function AccountRow({ account }: { account: AdminUser }) {
  const { data: me } = useCurrentUser();
  const change = useChangeAccount();
  const [isAsking, setIsAsking] = useState(false);
  const [reason, setReason] = useState("");

  function suspend() {
    change.mutate(
      { id: account.id, change: "suspend", reason },
      {
        onSuccess: () => {
          setIsAsking(false);
          setReason("");
        },
      },
    );
  }

  return (
    <li className="py-4 first:pt-0 last:pb-0">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <p className="font-semibold text-slate-900">{account.full_name}</p>
            <Badges account={account} />
          </div>
          <p className="mt-0.5 text-sm break-all text-slate-600">
            {account.email} · {account.phone} · {account.city}
          </p>
        </div>
        {account.is_active ? (
          account.id !== me?.id &&
          !isAsking && (
            <button
              type="button"
              onClick={() => setIsAsking(true)}
              aria-label={`Suspend ${account.full_name}`}
              className="rounded-lg px-3 py-1.5 text-sm font-semibold text-red-700 ring-1 ring-red-200 transition-colors hover:bg-red-50"
            >
              Suspend
            </button>
          )
        ) : (
          <button
            type="button"
            disabled={change.isPending}
            onClick={() =>
              change.mutate({ id: account.id, change: "activate", reason: "" })
            }
            aria-label={`Activate ${account.full_name}`}
            className="rounded-lg px-3 py-1.5 text-sm font-semibold text-brand-700 ring-1 ring-brand-200 transition-colors hover:bg-brand-50 disabled:opacity-60"
          >
            Activate
          </button>
        )}
      </div>
      {isAsking && (
        <div className="mt-3 space-y-3 rounded-xl bg-slate-50 p-4">
          <TextField
            label="Reason (kept in the audit log)"
            name="reason"
            value={reason}
            onChange={(event) => setReason(event.target.value)}
          />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={change.isPending}
              onClick={suspend}
              className="rounded-lg bg-red-600 px-3.5 py-2 text-sm font-semibold text-white transition-colors hover:bg-red-700 disabled:opacity-60"
            >
              Suspend account
            </button>
            <button
              type="button"
              onClick={() => setIsAsking(false)}
              className="rounded-lg px-3.5 py-2 text-sm font-semibold text-slate-700 ring-1 ring-slate-300 transition-colors hover:bg-white"
            >
              Keep active
            </button>
          </div>
        </div>
      )}
      {change.error && (
        <p className="mt-2 text-sm text-red-600">
          {formError(change.error, [])}
        </p>
      )}
    </li>
  );
}

function Badges({ account }: { account: AdminUser }) {
  const badges: [string, string][] = [];
  if (!account.is_active) {
    badges.push(["Suspended", "bg-red-50 text-red-700 ring-red-200"]);
  }
  if (account.is_admin) {
    badges.push(["Admin", "bg-slate-900 text-white ring-slate-900"]);
  }
  if (account.provider_status) {
    badges.push([
      `Provider · ${account.provider_status}`,
      "bg-brand-50 text-brand-700 ring-brand-200",
    ]);
  }
  return badges.map(([label, colours]) => (
    <span
      key={label}
      className={`rounded-full px-2 py-0.5 text-xs font-medium ring-1 ${colours}`}
    >
      {label}
    </span>
  ));
}

import {
  ArrowRight,
  BadgeCheck,
  CircleX,
  Clock,
  ShieldAlert,
  type LucideIcon,
} from "lucide-react";
import type { FormEvent } from "react";
import { Link } from "react-router";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { Panel } from "../../components/ui/Panel";
import { TextArea } from "../../components/ui/TextArea";
import { TextField } from "../../components/ui/TextField";
import { fieldError, formError, formValues } from "../../lib/forms";
import { useCurrentUser } from "../auth/hooks";
import {
  useOwnProvider,
  useSaveProvider,
  type OwnProvider,
  type VerificationStatus,
} from "./hooks";

const FIELDS = [
  "display_name",
  "title",
  "years_experience",
  "city",
  "bio",
] as const;

const STEPS = [
  "Tell customers about your work",
  "Our team contacts you to check your ID and qualifications",
  "Once you are verified, customers can find and book you",
];

interface StatusLook {
  Icon: LucideIcon;
  title: string;
  text: string;
  colours: string;
}

const STATUS_LOOKS: Record<VerificationStatus, StatusLook> = {
  pending: {
    Icon: Clock,
    title: "Waiting for verification",
    text: "Our team will contact you to check your ID and qualifications. Customers can book you once you are verified.",
    colours: "bg-amber-50 text-amber-900 ring-amber-200",
  },
  verified: {
    Icon: BadgeCheck,
    title: "You are verified",
    text: "Customers can see your public profile and book you.",
    colours: "bg-emerald-50 text-emerald-900 ring-emerald-200",
  },
  rejected: {
    Icon: CircleX,
    title: "Not approved yet",
    text: "Update your details below to send them to our team again.",
    colours: "bg-red-50 text-red-900 ring-red-200",
  },
  suspended: {
    Icon: ShieldAlert,
    title: "Suspended",
    text: "Your profile is hidden from customers. Our team will contact you about it.",
    colours: "bg-red-50 text-red-900 ring-red-200",
  },
};

/** Become a provider, then follow verification and keep the profile up to date. */
export function ProviderProfilePage() {
  const { data: provider, isPending, error } = useOwnProvider();

  if (isPending) {
    return (
      <p role="status" className="text-sm text-slate-500">
        Loading…
      </p>
    );
  }
  if (error) return <Alert tone="error">{formError(error, [])}</Alert>;
  if (!provider) return <BecomeProvider />;
  return (
    <>
      <VerificationStatusCard provider={provider} />
      <Panel
        title="Your provider details"
        description="Customers see these on your public profile."
      >
        <ProviderDetailsForm provider={provider} />
      </Panel>
    </>
  );
}

function BecomeProvider() {
  return (
    <Panel
      title="Become a provider"
      description="Offer your skills to customers near you. Every provider is verified before customers can book them."
    >
      <ol className="mb-8 grid gap-3 sm:grid-cols-3">
        {STEPS.map((step, index) => (
          <li
            key={step}
            className="flex gap-3 rounded-xl bg-slate-50 p-4 text-sm text-slate-700"
          >
            <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-brand-600 text-xs font-semibold text-white">
              {index + 1}
            </span>
            {step}
          </li>
        ))}
      </ol>
      <ProviderDetailsForm />
    </Panel>
  );
}

function VerificationStatusCard({ provider }: { provider: OwnProvider }) {
  const { Icon, title, text, colours } = STATUS_LOOKS[provider.status];
  return (
    <section className={`flex gap-4 rounded-2xl p-5 ring-1 ${colours}`}>
      <Icon className="mt-0.5 size-6 shrink-0" aria-hidden />
      <div className="min-w-0 flex-1">
        <h2 className="font-semibold">{title}</h2>
        <p className="mt-1 text-sm opacity-90">{text}</p>
        {provider.verification_note && (
          <p className="mt-3 rounded-lg bg-white/70 px-3 py-2 text-sm">
            <span className="font-medium">Note from our team:</span>{" "}
            {provider.verification_note}
          </p>
        )}
        {provider.status === "verified" && (
          <Link
            to={`/providers/${provider.id}`}
            className="mt-3 inline-flex items-center gap-1 text-sm font-semibold hover:underline"
          >
            View your public profile
            <ArrowRight className="size-4" aria-hidden />
          </Link>
        )}
      </div>
    </section>
  );
}

function ProviderDetailsForm({ provider }: { provider?: OwnProvider }) {
  const { data: user } = useCurrentUser();
  const save = useSaveProvider(!provider);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = formValues(event.currentTarget, FIELDS);
    save.mutate({
      ...values,
      years_experience: Number(values.years_experience),
    });
  }

  const error = save.error;
  const problem = formError(error, FIELDS);
  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      {problem && <Alert tone="error">{problem}</Alert>}
      {provider && save.isSuccess && (
        <Alert tone="success">Your details have been saved.</Alert>
      )}
      <div className="grid gap-5 sm:grid-cols-2">
        <TextField
          label="Name customers see"
          name="display_name"
          hint="Your own name or your business name."
          defaultValue={provider?.display_name ?? user?.full_name}
          required
          maxLength={80}
          error={fieldError(error, "display_name")}
        />
        <TextField
          label="Professional title"
          name="title"
          placeholder="Licensed electrician"
          defaultValue={provider?.title}
          required
          maxLength={80}
          error={fieldError(error, "title")}
        />
        <TextField
          label="Years of experience"
          name="years_experience"
          type="number"
          min={0}
          max={60}
          defaultValue={provider?.years_experience}
          required
          error={fieldError(error, "years_experience")}
        />
        <TextField
          label="City you work in"
          name="city"
          defaultValue={provider?.city ?? user?.city}
          required
          maxLength={60}
          error={fieldError(error, "city")}
        />
      </div>
      <TextArea
        label="About your work"
        name="bio"
        hint="At least 20 characters: your skills, training and the jobs you do."
        defaultValue={provider?.bio}
        required
        minLength={20}
        maxLength={1000}
        error={fieldError(error, "bio")}
      />
      <Button type="submit" isLoading={save.isPending} className="sm:w-auto">
        {provider ? "Save changes" : "Submit for verification"}
      </Button>
    </form>
  );
}

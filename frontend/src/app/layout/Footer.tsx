import { Logo } from "../../components/Logo";
import { ServiceStatus } from "../../features/system/ServiceStatus";

export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-6 py-10 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Logo />
          <p className="mt-2 text-sm text-slate-500">
            One platform. Every service.
          </p>
        </div>
        <div className="flex flex-col gap-2 text-sm text-slate-500 sm:items-end">
          <ServiceStatus />
          <p>© {new Date().getFullYear()} Service at Home</p>
        </div>
      </div>
    </footer>
  );
}

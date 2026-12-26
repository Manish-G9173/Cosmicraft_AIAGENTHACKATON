import { Sprout } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  `rounded-md px-3 py-1.5 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 ${
    isActive
      ? "bg-brand-50 text-brand-800"
      : "text-slate-700 hover:bg-stone-100 hover:text-slate-900"
  }`;

export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-stone-50 text-slate-900">
      <a
        href="#main-content"
        className="visually-hidden fixed left-3 top-3 z-50 rounded-md bg-brand-700 px-4 py-2 text-sm font-medium text-white shadow focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-800"
      >
        Skip to main content
      </a>

      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-700 text-white">
              <Sprout className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <p className="text-base font-semibold leading-tight text-slate-900">
                ClaimSaathi
              </p>
              <p className="text-xs text-slate-600">
                Agricultural Insurance Claim Intelligence
              </p>
            </div>
          </div>

          <nav aria-label="Primary" className="flex items-center gap-1">
            <NavLink to="/" end className={navLinkClass}>
              System Status
            </NavLink>
            <NavLink to="/architecture" className={navLinkClass}>
              Milestones
            </NavLink>
          </nav>
        </div>
      </header>

      <main id="main-content" className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6">
        <Outlet />
      </main>

      <footer className="border-t border-stone-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col justify-between gap-2 px-4 py-4 text-xs text-slate-600 sm:flex-row sm:px-6">
          <p>
            Local development workspace (Milestone 1 — Foundation). ClaimSaathi assists with claim
            preparation and does not replace insurance authorities or guarantee approval.
          </p>
          <p className="font-medium text-slate-700">Deployment: Local only</p>
        </div>
      </footer>
    </div>
  );
}

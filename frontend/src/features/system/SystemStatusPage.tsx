import { AlertCircle, CheckCircle2, RefreshCw, Server, ShieldCheck } from "lucide-react";
import { useEffect } from "react";
import { StatusBadge } from "@/components/StatusBadge";
import { useApiHealth } from "@/hooks/useApiHealth";
import { API_BASE_URL } from "@/services/apiClient";
import { formatComponentName, formatTimestamp } from "@/utils/format";

export function SystemStatusPage() {
  const { healthQuery, readinessQuery, isFetching, refetchAll } = useApiHealth();

  useEffect(() => {
    document.title = "System Status | ClaimSaathi";
  }, []);

  const isConnected = healthQuery.isSuccess;
  const hasError = healthQuery.isError || readinessQuery.isError;
  const health = healthQuery.data;
  const readiness = readinessQuery.data;

  return (
    <div className="space-y-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">
            Milestone 1 · Foundation
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">
            Local Environment Status
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-slate-600">
            Verifies live communication between the React frontend and FastAPI backend. No
            synthetic claim data or mock agent executions are shown on this page.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void refetchAll()}
          disabled={isFetching}
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-brand-700 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-brand-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshCw
            className={`h-4 w-4 ${isFetching ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          <span>{isFetching ? "Checking API…" : "Refresh Status"}</span>
        </button>
      </div>

      <section
        aria-live="polite"
        className="app-card-hover rounded-xl border border-stone-200 bg-white p-5 shadow-xs sm:p-6"
        data-hover-panel
      >
        {healthQuery.isLoading ? (
          <p className="text-sm text-slate-600">Connecting to backend at {API_BASE_URL}…</p>
        ) : hasError ? (
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-700" aria-hidden="true" />
            <div className="space-y-1">
              <h2 className="text-base font-semibold text-red-900">
                Backend API unreachable
              </h2>
              <p className="text-sm text-red-800">
                Could not reach <code className="rounded bg-red-50 px-1 py-0.5">{API_BASE_URL}</code>
                . Make sure the FastAPI server is running locally with Uvicorn, then click Refresh
                Status.
              </p>
            </div>
          </div>
        ) : isConnected && health ? (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            <div className="flex items-start gap-3">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-700" aria-hidden="true" />
              <div>
                <p className="text-xs font-medium text-slate-500">Backend Connection</p>
                <p className="mt-0.5 text-sm font-semibold text-slate-900">Connected (HTTP 200)</p>
                <p className="mt-0.5 text-xs text-slate-600">{health.service} v{health.version}</p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <Server className="mt-0.5 h-5 w-5 shrink-0 text-slate-600" aria-hidden="true" />
              <div>
                <p className="text-xs font-medium text-slate-500">Environment</p>
                <p className="mt-0.5 text-sm font-semibold capitalize text-slate-900">
                  {health.environment}
                </p>
                <p className="mt-0.5 text-xs text-slate-600">Deployment: local only</p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-brand-700" aria-hidden="true" />
              <div>
                <p className="text-xs font-medium text-slate-500">Primary AI Provider</p>
                <p className="mt-0.5 text-sm font-semibold uppercase text-slate-900">
                  {health.primary_ai_provider}
                </p>
                <p className="mt-0.5 text-xs text-slate-600">
                  {health.gemini_configured ? "Ready" : "Keys not configured yet (M5)"}
                </p>
              </div>
            </div>

            <div>
              <p className="text-xs font-medium text-slate-500">Last Verified</p>
              <p className="mt-0.5 text-sm font-semibold text-slate-900">
                {formatTimestamp(health.timestamp)}
              </p>
              <p className="mt-0.5 text-xs text-slate-600">{API_BASE_URL}</p>
            </div>
          </div>
        ) : null}
      </section>

      {readiness ? (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="app-card-hover overflow-x-auto rounded-xl border border-stone-200 bg-white shadow-xs lg:col-span-2" data-hover-panel>
            <div className="border-b border-stone-200 px-5 py-4">
              <h2 className="text-base font-semibold text-slate-900">Subsystem Readiness</h2>
              <p className="mt-0.5 text-xs text-slate-600">
                Non-secret diagnostics from{" "}
                <code className="rounded bg-stone-100 px-1 py-0.5">/api/v1/health/ready</code>
              </p>
            </div>
            <table className="w-full min-w-[520px] border-collapse text-left text-sm">
              <caption className="visually-hidden">
                ClaimSaathi backend subsystem readiness status
              </caption>
              <thead>
                <tr className="border-b border-stone-200 bg-stone-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                  <th scope="col" className="px-5 py-3">
                    Component
                  </th>
                  <th scope="col" className="px-5 py-3">
                    Status
                  </th>
                  <th scope="col" className="px-5 py-3">
                    Target
                  </th>
                  <th scope="col" className="px-5 py-3">
                    Detail
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-100">
                {readiness.components.map((component) => (
                  <tr key={component.name} className="app-card-hover" data-hover-row>
                    <th scope="row" className="whitespace-nowrap px-5 py-3.5 font-medium text-slate-900">
                      {formatComponentName(component.name)}
                    </th>
                    <td className="whitespace-nowrap px-5 py-3.5">
                      <StatusBadge status={component.status} />
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5 text-xs text-slate-600">
                      {component.milestone ?? "—"}
                    </td>
                    <td className="px-5 py-3.5 text-xs leading-relaxed text-slate-600">
                      {component.detail}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="app-card-hover rounded-xl border border-stone-200 bg-white p-5 shadow-xs" data-hover-panel>
            <h2 className="text-base font-semibold text-slate-900">Execution Guardrails</h2>
            <p className="mt-1 text-xs text-slate-600">
              Configured backend safety limits enforced before agent execution begins in Milestone 5.
            </p>
            <dl className="mt-4 divide-y divide-stone-100 text-sm">
              <div className="flex items-center justify-between py-2.5">
                <dt className="text-slate-600">Max agent steps per run</dt>
                <dd className="font-semibold text-slate-900">
                  {readiness.guardrails.agent_max_steps}
                </dd>
              </div>
              <div className="flex items-center justify-between py-2.5">
                <dt className="text-slate-600">Max tool retries</dt>
                <dd className="font-semibold text-slate-900">
                  {readiness.guardrails.agent_max_retries}
                </dd>
              </div>
              <div className="flex items-center justify-between py-2.5">
                <dt className="text-slate-600">Max upload size</dt>
                <dd className="font-semibold text-slate-900">
                  {readiness.guardrails.max_upload_size_mb} MB
                </dd>
              </div>
            </dl>
          </div>
        </div>
      ) : null}
    </div>
  );
}

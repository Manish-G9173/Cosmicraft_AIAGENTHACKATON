import { useState } from "react";
import { Check, Copy, TriangleAlert } from "lucide-react";
import type { ReconciliationReport, ReconciliationStatus } from "@/types/domain";

const statusStyles: Record<ReconciliationStatus, string> = {
  MATCH: "border-emerald-200 bg-emerald-50 text-emerald-900",
  MISMATCH: "border-red-300 bg-red-50 text-red-900",
  WARNING: "border-amber-300 bg-amber-50 text-amber-950",
  MISSING: "border-slate-200 bg-slate-50 text-slate-700",
};

async function copyText(value: string) {
  await navigator.clipboard.writeText(value);
}

export function ReconciliationPanel({ report }: { report: ReconciliationReport }) {
  const [copied, setCopied] = useState<string | null>(null);
  const copy = async (key: string, value: string) => {
    if (!value) return;
    await copyText(value);
    setCopied(key);
    window.setTimeout(() => setCopied((current) => current === key ? null : current), 1400);
  };
  const filledFields = report.portal_autofill_fields.filter((field) => field.value != null && String(field.value).trim());
  const alertCount = report.mismatch_count + report.warning_count + report.rows.filter((row) => row.status === "MISSING").length;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {[
          ["Docs Parsed", report.structured_docs_parsed, "text-sky-800", "bg-sky-50"],
          ["Verified Matches", report.match_count, "text-emerald-800", "bg-emerald-50"],
          ["Mismatches Caught", report.mismatch_count, "text-red-800", "bg-red-50"],
          ["Warnings Flagged", report.warning_count, "text-amber-900", "bg-amber-50"],
        ].map(([label, value, color, background]) => (
          <div key={String(label)} className={`app-card-hover rounded-xl border border-stone-200 ${background} p-4`}>
            <p className="text-[11px] font-bold uppercase tracking-wide text-slate-600">{label}</p>
            <p className={`mt-1 text-2xl font-extrabold ${color}`}>{value}</p>
          </div>
        ))}
      </div>

      {report.warnings.length ? (
        <div className="space-y-2">
          {report.warnings.map((warning, index) => (
            <div key={`${warning.field}-${index}`} className={`app-card-hover flex gap-2 rounded-xl border p-3 text-xs ${warning.severity === "HIGH" ? "border-red-300 bg-red-50 text-red-950" : "border-amber-300 bg-amber-50 text-amber-950"}`}>
              <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" />
              <div><strong>{warning.severity === "HIGH" ? "High integrity warning" : "Document integrity note"}:</strong> {warning.message}</div>
            </div>
          ))}
        </div>
      ) : null}

      <section className="card-elevated app-card-hover overflow-hidden" data-hover-panel>
        <div className="border-b border-stone-200 p-4 sm:p-5">
          <h2 className="text-base font-bold text-slate-900">Cross-Document Reconciliation Matrix</h2>
          <p className="mt-1 text-xs text-slate-600">Values keep their source attached. Review mismatches and warnings against the original records.</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] border-collapse text-left text-xs">
            <thead className="bg-stone-50 text-[10px] font-bold uppercase tracking-wide text-slate-600">
              <tr>
                <th className="px-4 py-3">Field</th><th className="px-4 py-3">Claim / Record Value</th><th className="px-4 py-3">Document Sources</th><th className="px-4 py-3">Result</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {report.rows.map((row) => (
                <tr key={row.field} className={`app-card-hover ${row.status === "MISMATCH" ? "bg-red-50/60" : row.status === "WARNING" ? "bg-amber-50/40" : "bg-white"}`} data-hover-row>
                  <th scope="row" className="px-4 py-3 align-top font-bold text-slate-900">{row.label}</th>
                  <td className="max-w-52 px-4 py-3 align-top break-words text-slate-700">{row.claim_value || <span className="text-slate-400">Not recorded</span>}</td>
                  <td className="px-4 py-3 align-top">
                    {row.sources.length ? <ul className="space-y-1.5">{row.sources.map((source, index) => <li key={`${source.source}-${index}`} className="break-words"><span className="rounded-md border border-stone-200 bg-white px-1.5 py-0.5 font-semibold text-slate-800">{source.doc_type || "Record"}</span> <span className="text-slate-500">{source.source}:</span> <span className="font-medium text-slate-800">{source.value}</span></li>)}</ul> : <span className="text-slate-400">No source values found</span>}
                    <p className="mt-2 text-[11px] leading-relaxed text-slate-600">{row.note}</p>
                  </td>
                  <td className="px-4 py-3 align-top"><span className={`inline-flex rounded-full border px-2.5 py-1 text-[10px] font-extrabold ${statusStyles[row.status]}`}>{row.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card-elevated app-card-hover p-4 sm:p-5" data-hover-panel>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">Official Portal Autofill Cheat-Sheet</h2>
            <p className="mt-1 text-xs text-slate-600">Copy available values into the official PMFBY portal after checking them against your documents.</p>
          </div>
          <button type="button" disabled={!filledFields.length} onClick={() => void copy("all", filledFields.map(({ label, value }) => `${label}: ${value}`).join("\n"))} className="inline-flex items-center gap-2 rounded-lg bg-brand-700 px-3 py-2 text-xs font-bold text-white hover:bg-brand-800 disabled:opacity-50">
            {copied === "all" ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />} Copy All Fields
          </button>
        </div>
        <div className="mt-4 grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
          {report.portal_autofill_fields.map(({ label, value }) => {
            const text = value == null ? "" : String(value);
            return <div key={label} className="app-card-hover flex min-w-0 items-center justify-between gap-2 rounded-lg border border-stone-200 bg-[#fafaf6] p-3">
              <div className="min-w-0"><p className="text-[10px] font-bold uppercase text-slate-500">{label}</p><p className="mt-1 break-words text-xs font-semibold text-slate-900">{text || "Not found in available records"}</p></div>
              <button type="button" disabled={!text} aria-label={`Copy ${label}`} onClick={() => void copy(label, text)} className="shrink-0 rounded-md border border-stone-300 bg-white p-2 text-slate-700 hover:bg-stone-50 disabled:opacity-40">{copied === label ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}</button>
            </div>;
          })}
        </div>
        <p className="mt-3 text-[11px] text-slate-500">{alertCount ? `${alertCount} item(s) need attention before reuse.` : "Check every field before submitting it on the official portal."} ClaimSaathi does not submit claims.</p>
      </section>
    </div>
  );
}

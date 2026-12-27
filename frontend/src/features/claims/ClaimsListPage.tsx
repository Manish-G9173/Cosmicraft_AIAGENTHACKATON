import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Download, FilePlus2 } from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "@/app/AuthContext";
import { ClaimStatusBadge } from "@/components/Badges";
import { ReadinessRing } from "@/components/VisualWidgets";
import { claimApi } from "@/services/claimApi";

export function ClaimsListPage() {
  const { language } = useAuth();
  const { data: claims = [], isLoading } = useQuery({
    queryKey: ["claims"],
    queryFn: claimApi.listClaims,
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">
            {language === "hi" ? "मेरे बीमा दावे" : "My Insurance Claims"}
          </h1>
          <p className="text-sm text-slate-600">
            {language === "hi"
              ? "हर दावे की तैयारी, समय-सीमा, PDF रिपोर्ट और AI जांच देखें।"
              : "Open any claim to upload evidence, view chronological timelines, download PDF reports, or draft an appeal."}
          </p>
        </div>
        <Link
          to="/app/claims/new"
          className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-800"
        >
          <FilePlus2 className="h-4 w-4" />
          <span>{language === "hi" ? "नया दावा बनाएं" : "Report Crop Loss"}</span>
        </Link>
      </div>

      {isLoading ? (
        <p className="text-sm text-slate-600">Loading claims…</p>
      ) : claims.length === 0 ? (
        <div className="card-elevated app-card-hover p-10 text-center text-sm text-slate-600" data-hover-panel>
          No claims yet. Tap <strong>Report Crop Loss</strong> to start.
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {claims.map((claim) => (
            <div key={claim.id} className="card-elevated app-card-hover flex flex-col justify-between p-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-lg font-extrabold text-slate-900">{claim.claim_reference}</span>
                    <ClaimStatusBadge status={claim.status} />
                  </div>
                  <p className="mt-2 text-sm font-semibold text-slate-800">
                    {claim.crop_name} — {claim.damage_cause}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    {claim.farm_name || "No farm linked"} · {claim.scheme_name || "No policy linked"}
                  </p>
                  <p className="mt-2 line-clamp-2 text-xs text-slate-600">
                    {claim.description || "No description provided."}
                  </p>
                </div>

                <ReadinessRing
                  score={claim.readiness_score ?? 0}
                  size={68}
                  stroke={6}
                  label="Ready*"
                />
              </div>

              <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-stone-100 pt-3.5">
                <span className="text-xs text-slate-500">Loss date: {claim.damage_date || "Not set"}</span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => void claimApi.downloadReportPdf(claim.id, claim.claim_reference)}
                    className="inline-flex items-center gap-1 rounded-xl border border-stone-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-700 hover:bg-stone-50"
                  >
                    <Download className="h-3.5 w-3.5" /> PDF
                  </button>
                  <Link
                    to={`/app/claims/${claim.id}`}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-brand-700 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-brand-800"
                  >
                    <span>{language === "hi" ? "खोलें" : "Open Workspace"}</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

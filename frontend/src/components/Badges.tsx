export function ClaimStatusBadge({
  status,
  language = "en",
}: {
  status: string;
  language?: "en" | "hi";
}) {
  const styles: Record<string, string> = {
    CREATED: "bg-slate-100 text-slate-700 border-slate-200",
    COLLECTING_EVIDENCE: "bg-sky-50 text-sky-800 border-sky-200",
    VERIFYING: "bg-indigo-50 text-indigo-800 border-indigo-200",
    ACTION_REQUIRED: "bg-amber-50 text-amber-900 border-amber-300",
    READY_FOR_REVIEW: "bg-emerald-50 text-emerald-800 border-emerald-200",
    APPROVED_BY_FARMER: "bg-green-100 text-green-900 border-green-300",
    SUBMITTED: "bg-teal-50 text-teal-800 border-teal-200",
    UNDER_REVIEW: "bg-blue-50 text-blue-800 border-blue-200",
    ACCEPTED: "bg-emerald-100 text-emerald-900 border-emerald-300",
    REJECTED: "bg-red-50 text-red-800 border-red-200",
  };
  const labelsHi: Record<string, string> = {
    CREATED: "दर्ज",
    COLLECTING_EVIDENCE: "दस्तावेज़ जुटाए जा रहे हैं",
    VERIFYING: "जांच जारी",
    ACTION_REQUIRED: "कार्रवाई ज़रूरी",
    READY_FOR_REVIEW: "समीक्षा के लिए तैयार",
    APPROVED_BY_FARMER: "किसान ने मंज़ूर किया",
    SUBMITTED: "जमा किया गया",
    UNDER_REVIEW: "समीक्षाधीन",
    ACCEPTED: "स्वीकार",
    REJECTED: "अस्वीकृत",
  };
  const label = language === "hi" ? labelsHi[status] || status.replace(/_/g, " ") : status.replace(/_/g, " ");
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${
        styles[status] || "bg-stone-100 text-stone-700 border-stone-200"
      }`}
    >
      {label}
    </span>
  );
}

export function EvidenceStatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    VERIFIED: "bg-emerald-50 text-emerald-800 border-emerald-200",
    CORROBORATED: "bg-sky-50 text-sky-800 border-sky-200",
    UNVERIFIED: "bg-stone-100 text-stone-700 border-stone-300",
    CONTRADICTED: "bg-red-50 text-red-800 border-red-200",
    MISSING: "bg-amber-50 text-amber-900 border-amber-300",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-semibold ${
        styles[status] || "bg-stone-100 text-stone-700 border-stone-200"
      }`}
    >
      {status}
    </span>
  );
}

export function PriorityBadge({
  priority,
  language = "en",
}: {
  priority: string;
  language?: "en" | "hi";
}) {
  const styles: Record<string, string> = {
    CRITICAL: "bg-red-100 text-red-900",
    HIGH: "bg-amber-100 text-amber-900",
    MEDIUM: "bg-sky-100 text-sky-900",
    LOW: "bg-stone-100 text-stone-700",
  };
  const labelsHi: Record<string, string> = {
    CRITICAL: "अत्यंत ज़रूरी",
    HIGH: "उच्च",
    MEDIUM: "मध्यम",
    LOW: "कम",
  };
  return (
    <span className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${styles[priority] || styles.MEDIUM}`}>
      {language === "hi" ? labelsHi[priority] || priority : priority}
    </span>
  );
}

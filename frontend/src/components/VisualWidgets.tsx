import { AlertTriangle, Check, Clock, Compass, ListChecks, ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";

export function ReadinessRing({
  score,
  size = 86,
  stroke = 8,
  label,
}: {
  score: number;
  size?: number;
  stroke?: number;
  label?: string;
}) {
  const clamped = Math.max(0, Math.min(100, score));
  const r = (size - stroke) / 2;
  const circ = 2 * Math.PI * r;
  const offset = circ - (clamped / 100) * circ;
  const strokeColor =
    clamped >= 80 ? "#0f5c36" : clamped >= 50 ? "#d97706" : "#dc2626";

  return (
    <div className="inline-flex flex-col items-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke="#e8eae2"
            strokeWidth={stroke}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke={strokeColor}
            strokeWidth={stroke}
            strokeLinecap="round"
            strokeDasharray={circ}
            strokeDashoffset={offset}
            className="transition-all duration-700 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-lg font-extrabold leading-none text-slate-900">
            {Math.round(clamped)}%
          </span>
        </div>
      </div>
      {label ? (
        <span className="mt-1.5 text-[10px] font-semibold uppercase tracking-wide text-slate-500">
          {label}
        </span>
      ) : null}
    </div>
  );
}

const STEPS = [
  { key: "CREATED", label: "Reported", labelHi: "दर्ज" },
  { key: "COLLECTING_EVIDENCE", label: "Evidence", labelHi: "दस्तावेज़" },
  { key: "VERIFYING", label: "Verifying", labelHi: "जांच" },
  { key: "READY_FOR_REVIEW", label: "Review", labelHi: "समीक्षा" },
  { key: "APPROVED_BY_FARMER", label: "Approved", labelHi: "मंज़ूर" },
  { key: "SUBMITTED", label: "Submitted", labelHi: "जमा" },
];

export function LifecycleStepper({ status, language }: { status: string; language: "en" | "hi" }) {
  const rankMap: Record<string, number> = {
    CREATED: 0,
    COLLECTING_EVIDENCE: 1,
    ACTION_REQUIRED: 1,
    VERIFYING: 2,
    READY_FOR_REVIEW: 3,
    APPROVED_BY_FARMER: 4,
    SUBMITTED: 5,
    UNDER_REVIEW: 5,
    ACCEPTED: 5,
    REJECTED: 2,
  };
  const activeIdx = rankMap[status] ?? 0;

  return (
    <div className="overflow-x-auto pb-1">
      <div className="flex min-w-[480px] items-center justify-between gap-2">
        {STEPS.map((s, idx) => {
          const done = idx < activeIdx || status === "ACCEPTED";
          const current = idx === activeIdx;
          return (
            <div key={s.key} className="flex flex-1 items-center gap-2 last:flex-none">
              <div className="flex flex-col items-center">
                <div
                  className={`flex h-8 w-8 items-center justify-center rounded-full border-2 text-xs font-bold transition-colors ${
                    done
                      ? "border-brand-700 bg-brand-700 text-white"
                      : current
                        ? status === "REJECTED"
                          ? "border-red-600 bg-red-50 text-red-700"
                          : "border-harvest-500 bg-harvest-50 text-harvest-600 ring-4 ring-harvest-100"
                        : "border-stone-300 bg-white text-slate-400"
                  }`}
                >
                  {done ? <Check className="h-4 w-4" /> : idx + 1}
                </div>
                <span
                  className={`mt-1.5 text-[11px] font-semibold ${
                    current ? "text-slate-900" : done ? "text-brand-800" : "text-slate-400"
                  }`}
                >
                  {language === "hi" ? s.labelHi : s.label}
                </span>
              </div>
              {idx < STEPS.length - 1 ? (
                <div
                  className={`mb-5 h-1 flex-1 rounded-full ${
                    idx < activeIdx ? "bg-brand-600" : "bg-stone-200"
                  }`}
                />
              ) : null}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function ThreeQuestionsBanner({
  language,
  whatToDo,
  missingText,
  nextActionText,
  nextActionHref,
  onNextAction,
}: {
  language: "en" | "hi";
  whatToDo: string;
  missingText: string;
  nextActionText: string;
  nextActionHref?: string;
  onNextAction?: () => void;
}) {
  return (
    <div className="app-card-hover grid gap-3 rounded-2xl border border-brand-200/70 bg-gradient-to-br from-brand-900 via-brand-800 to-[#115e4b] p-4 text-white shadow-md sm:p-5 lg:grid-cols-3" data-hover-panel>
      <div className="rounded-xl bg-white/10 p-3.5 backdrop-blur-xs">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-emerald-200">
          <Compass className="h-4 w-4" />
          <span>{language === "hi" ? "1. मुझे क्या करना चाहिए?" : "1. What should I do?"}</span>
        </div>
        <p className="mt-1.5 text-sm font-medium leading-snug text-white">{whatToDo}</p>
      </div>

      <div className="rounded-xl bg-white/10 p-3.5 backdrop-blur-xs">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-amber-200">
          <ListChecks className="h-4 w-4" />
          <span>{language === "hi" ? "2. क्या बाकी / लापता है?" : "2. What is missing?"}</span>
        </div>
        <p className="mt-1.5 text-sm font-medium leading-snug text-white">{missingText}</p>
      </div>

      <div className="flex flex-col justify-between rounded-xl bg-amber-400/15 p-3.5 ring-1 ring-amber-300/40">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-amber-200">
          <AlertTriangle className="h-4 w-4" />
          <span>{language === "hi" ? "3. मेरा अगला कदम" : "3. Next best action"}</span>
        </div>
        {nextActionHref ? (
          <Link
            to={nextActionHref}
            className="mt-2 inline-flex items-center justify-between gap-2 rounded-lg bg-amber-400 px-3.5 py-2 text-xs font-bold text-slate-950 transition hover:bg-amber-300"
          >
            <span className="line-clamp-1">{nextActionText}</span>
            <ArrowRight className="h-4 w-4 shrink-0" />
          </Link>
        ) : (
          <button
            type="button"
            onClick={onNextAction}
            className="mt-2 inline-flex items-center justify-between gap-2 rounded-lg bg-amber-400 px-3.5 py-2 text-left text-xs font-bold text-slate-950 transition hover:bg-amber-300"
          >
            <span className="line-clamp-1">{nextActionText}</span>
            <ArrowRight className="h-4 w-4 shrink-0" />
          </button>
        )}
      </div>
    </div>
  );
}

export function DeadlinePill({ urgency, text }: { urgency?: string; text: string }) {
  const styles: Record<string, string> = {
    OVERDUE: "bg-red-100 text-red-900 border-red-300",
    URGENT: "bg-amber-100 text-amber-950 border-amber-300",
    UPCOMING: "bg-orange-50 text-orange-900 border-orange-200",
    ON_TRACK: "bg-emerald-50 text-emerald-900 border-emerald-200",
    VERIFY_POLICY: "bg-stone-100 text-slate-700 border-stone-300",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-bold ${
        styles[urgency || "VERIFY_POLICY"] || styles.VERIFY_POLICY
      }`}
    >
      <Clock className="h-3.5 w-3.5" />
      <span>{text}</span>
    </span>
  );
}

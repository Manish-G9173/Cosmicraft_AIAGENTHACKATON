import { CheckCircle2, Circle } from "lucide-react";
import { useEffect } from "react";

interface MilestoneItem {
  number: number;
  title: string;
  scope: string;
  complete: boolean;
}

const MILESTONES: MilestoneItem[] = [
  {
    number: 1,
    title: "Foundation",
    scope:
      "Monorepo setup, Git initialization, FastAPI backend, React frontend, health endpoints, Supabase schema draft, tests, and architecture docs.",
    complete: true,
  },
  {
    number: 2,
    title: "Farmer & Claim Management",
    scope:
      "Supabase authentication, farmer profiles, farm management, claim creation, claim lifecycle enforcement, and RLS-protected persistence.",
    complete: false,
  },
  {
    number: 3,
    title: "Document Intelligence",
    scope:
      "Validated uploads (PDF/JPG/PNG), PyMuPDF text extraction, Tesseract OCR fallback, document classification, and provenance tracking.",
    complete: false,
  },
  {
    number: 4,
    title: "Claim Intelligence",
    scope:
      "Deterministic gap detector, contradiction detector, policy analysis, deadline engine, weather corroboration interface, and readiness report.",
    complete: false,
  },
  {
    number: 5,
    title: "Agentic AI Engine",
    scope:
      "AIProviderFactory (Gemini + optional Groq), Orchestrator planning loop, controlled tool registry, 6 specialized agents, memory & execution logs.",
    complete: false,
  },
  {
    number: 6,
    title: "Claim Workflows",
    scope:
      "Claim draft generation, farmer approval gates, agent activity timeline, monitoring, reminders, rejection analysis, and grievance drafts.",
    complete: false,
  },
  {
    number: 7,
    title: "Final Product",
    scope:
      "Full dashboard polish, Hindi & English UX, browser voice input/TTS, security audit, integration tests, and demo readiness.",
    complete: false,
  },
];

export function MilestonesPage() {
  useEffect(() => {
    document.title = "Milestones | ClaimSaathi";
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">
          Incremental Roadmap
        </p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">
          Development Milestones
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-slate-600">
          ClaimSaathi is built and verified one milestone at a time in local development.
        </p>
      </div>

      <ol className="space-y-3">
        {MILESTONES.map((item) => (
          <li
            key={item.number}
            className="app-card-hover flex items-start gap-4 rounded-xl border border-stone-200 bg-white p-5 shadow-xs"
          >
            {item.complete ? (
              <CheckCircle2
                className="mt-0.5 h-5 w-5 shrink-0 text-emerald-700"
                aria-hidden="true"
              />
            ) : (
              <Circle
                className="mt-0.5 h-5 w-5 shrink-0 text-stone-400"
                aria-hidden="true"
              />
            )}
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-base font-semibold text-slate-900">
                  Milestone {item.number}: {item.title}
                </h2>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    item.complete
                      ? "bg-emerald-50 text-emerald-800"
                      : "bg-stone-100 text-stone-600"
                  }`}
                >
                  {item.complete ? "Active / Completed" : "Pending approval"}
                </span>
              </div>
              <p className="text-sm leading-relaxed text-slate-600">{item.scope}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}

import {
  ArrowRight,
  Bot,
  Clock,
  FileCheck2,
  FileSearch,
  Mic,
  Scale,
  ShieldCheck,
  Sprout,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/app/AuthContext";
import { claimApi } from "@/services/claimApi";

export function LandingPage() {
  const navigate = useNavigate();
  const { setSession, user } = useAuth();
  const [loadingDemo, setLoadingDemo] = useState(false);
  const [error, setError] = useState("");

  const handleTryDemo = async () => {
    setError("");
    setLoadingDemo(true);
    try {
      const res = await claimApi.demoLogin();
      setSession(res.access_token, res.user);
      navigate("/app");
    } catch {
      setError("Could not connect to ClaimSaathi server. Please verify the backend is running.");
    } finally {
      setLoadingDemo(false);
    }
  };

  const features = [
    {
      icon: Bot,
      color: "bg-emerald-100 text-brand-800",
      title: "7 Coordinated AI Agents",
      desc: "Orchestrator plans tasks and delegates to Policy, Evidence, Eligibility, Claim, Monitoring & Rejection agents.",
    },
    {
      icon: Clock,
      color: "bg-amber-100 text-amber-900",
      title: "Deadline Guardian",
      desc: "Tracks category-specific reporting windows from your policy, flags urgent/overdue actions & schedules reminders.",
    },
    {
      icon: FileSearch,
      color: "bg-sky-100 text-sky-900",
      title: "Evidence & OCR Intelligence",
      desc: "Upload PDFs or field photos with consent-based GPS metadata, duplicate detection, and chronological timelines.",
    },
    {
      icon: ShieldCheck,
      color: "bg-teal-100 text-teal-900",
      title: "Weather & Contradiction Check",
      desc: "Cross-checks Open-Meteo local weather plus crop, area & date consistency — never guessing field damage.",
    },
    {
      icon: FileCheck2,
      color: "bg-lime-100 text-lime-900",
      title: "Downloadable PDF Reports",
      desc: "Generates structured Claim Readiness Reports & draft crop-loss intimation letters ready to download or share.",
    },
    {
      icon: Scale,
      color: "bg-orange-100 text-orange-900",
      title: "Official Help & Rejection Appeals",
      desc: "Guides you to pmfby.gov.in (Helpline 14447), analyzes rejection letters, and drafts grievance appeals.",
    },
  ];

  return (
    <div className="min-h-screen text-slate-900">
      <header className="sticky top-0 z-20 border-b border-stone-200/80 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-700 text-amber-300 shadow-sm">
              <Sprout className="h-5 w-5" />
            </div>
            <div>
              <p className="text-lg font-extrabold leading-none tracking-tight text-brand-900">
                ClaimSaathi
              </p>
              <p className="text-[11px] font-medium text-slate-500">
                किसान फसल बीमा AI सहायक
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {user ? (
              <Link
                to="/app"
                className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-bold text-white shadow-sm hover:bg-brand-800"
              >
                Open Workspace
              </Link>
            ) : (
              <>
                <Link
                  to="/auth"
                  className="rounded-xl px-3.5 py-2 text-sm font-semibold text-slate-700 hover:bg-stone-100"
                >
                  Sign In
                </Link>
                <button
                  type="button"
                  onClick={() => void handleTryDemo()}
                  disabled={loadingDemo}
                  className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-bold text-white shadow-sm transition hover:bg-brand-800 disabled:opacity-60"
                >
                  {loadingDemo ? "Starting…" : "Try Live Demo"}
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-16">
        {/* Hero Split */}
        <section className="grid items-center gap-10 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <span className="inline-flex items-center gap-2 rounded-full border border-brand-200 bg-brand-50 px-3.5 py-1 text-xs font-bold text-brand-800">
              <Mic className="h-3.5 w-3.5" />
              Voice + Hindi & English · Gemini Multi-Agent AI
            </span>

            <h1 className="mt-5 text-4xl font-extrabold leading-[1.1] tracking-tight text-slate-950 sm:text-5xl">
              Crop loss happens fast.{" "}
              <span className="text-brand-700">ClaimSaathi</span> guides your claim step by step.
            </h1>

            <p className="mt-4 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Speak or type in simple Hindi or English. ClaimSaathi organizes evidence, tracks
              policy deadlines, catches contradictions, builds your readiness PDF, and guides you to
              official channels — without ever faking submissions or promising approval.
            </p>

            {error ? (
              <p className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-800">
                {error}
              </p>
            ) : null}

            <div className="mt-7 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => void handleTryDemo()}
                disabled={loadingDemo}
                className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-6 py-3.5 text-sm font-bold text-white shadow-md shadow-brand-900/15 transition hover:bg-brand-800 disabled:opacity-60"
              >
                <span>{loadingDemo ? "Opening Demo…" : "Launch Demo Farmer Workspace"}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
              <Link
                to="/auth?mode=register"
                className="inline-flex items-center gap-2 rounded-xl border border-stone-300 bg-white px-6 py-3.5 text-sm font-bold text-slate-800 shadow-xs hover:bg-stone-50"
              >
                Create Farmer Account
              </Link>
            </div>
            <p className="mt-3 text-xs text-slate-500">
              Demo includes synthetic wheat rainfall & rejection cases clearly labeled for testing.
            </p>
          </div>

          {/* 3-Question Preview Card */}
          <div className="lg:col-span-5">
            <div className="rounded-3xl bg-gradient-to-br from-brand-900 via-[#0e4e30] to-[#0a3c28] p-6 text-white shadow-2xl shadow-brand-950/20">
              <p className="text-xs font-bold uppercase tracking-wider text-amber-300">
                Every Farmer Gets 3 Clear Answers
              </p>
              <div className="mt-4 space-y-3">
                {[
                  {
                    n: "1",
                    q: "What should I do?",
                    a: "Identify your scheme (e.g. PMFBY), loss category, and exact policy rules in simple Hindi/English.",
                  },
                  {
                    n: "2",
                    q: "What evidence am I missing?",
                    a: "Detect missing land records, photos, receipts, duplicates, or date/area contradictions instantly.",
                  },
                  {
                    n: "3",
                    q: "What is my next action?",
                    a: "Get a prioritized checklist, deadline countdown, PDF readiness report, and official 14447 guidance.",
                  },
                ].map((item) => (
                  <div key={item.n} className="rounded-2xl bg-white/10 p-4 backdrop-blur-xs">
                    <div className="flex items-center gap-2.5">
                      <span className="flex h-6 w-6 items-center justify-center rounded-full bg-amber-400 text-xs font-extrabold text-slate-950">
                        {item.n}
                      </span>
                      <h2 className="text-sm font-bold text-white">{item.q}</h2>
                    </div>
                    <p className="mt-1.5 pl-8 text-xs leading-relaxed text-emerald-100/90">
                      {item.a}
                    </p>
                  </div>
                ))}
              </div>
              <p className="mt-4 text-center text-[11px] font-medium text-emerald-200/80">
                Human-in-the-loop · Never auto-submits without farmer approval
              </p>
            </div>
          </div>
        </section>

        {/* Feature Grid */}
        <section className="mt-16 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((f) => (
            <article key={f.title} className="card-elevated p-6 transition hover:-translate-y-0.5">
              <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${f.color}`}>
                <f.icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-bold text-slate-900">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{f.desc}</p>
            </article>
          ))}
        </section>
      </main>
    </div>
  );
}

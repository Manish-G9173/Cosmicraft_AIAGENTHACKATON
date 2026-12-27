import { Sprout } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "@/app/AuthContext";
import { claimApi } from "@/services/claimApi";

export function AuthPage() {
  const [params] = useSearchParams();
  const [mode, setMode] = useState<"login" | "register">(
    params.get("mode") === "register" ? "register" : "login",
  );
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [language, setLanguage] = useState<"en" | "hi">(() =>
    localStorage.getItem("claimsaathi_lang") === "hi" ? "hi" : "en",
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const { setSession } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const result = mode === "register"
        ? await claimApi.register({ full_name: fullName, email, password, preferred_language: language })
        : await claimApi.login({ email, password });
      setSession(result.access_token, result.user);
      navigate("/app");
    } catch (err: unknown) {
      const message = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(message || "Authentication failed. Check your details and try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-[#f5f6f2] px-4 py-10">
      <div className="mb-6 flex w-full max-w-md items-center justify-between">
        <Link to="/" className="flex items-center gap-2.5">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-700 text-white">
            <Sprout className="h-5 w-5" />
          </span>
          <span className="text-xl font-bold text-slate-900">ClaimSaathi</span>
        </Link>
        <Link to="/" className="text-xs font-semibold text-brand-800 hover:underline">
          ← Back to Home
        </Link>
      </div>

      <section className="w-full max-w-md rounded-2xl border border-stone-200 bg-white p-6 shadow-sm sm:p-7">
        <div className="mb-6 flex rounded-lg bg-stone-100 p-1 text-sm font-medium" role="tablist" aria-label="Account access">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "login"}
            onClick={() => setMode("login")}
            className={`flex-1 rounded-md py-2 ${mode === "login" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"}`}
          >
            Sign In
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "register"}
            onClick={() => setMode("register")}
            className={`flex-1 rounded-md py-2 ${mode === "register" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"}`}
          >
            Register
          </button>
        </div>

        <form onSubmit={(event) => void handleSubmit(event)} className="space-y-4">
          {mode === "register" ? (
            <>
              <div>
                <label htmlFor="full-name" className="block text-xs font-semibold text-slate-700">Full Name / पूरा नाम</label>
                <input
                  id="full-name"
                  autoComplete="name"
                  required
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2.5 text-sm focus:border-brand-700 focus:outline-none"
                  placeholder="Ramesh Kumar"
                />
              </div>
              <div>
                <label htmlFor="preferred-language" className="block text-xs font-semibold text-slate-700">Preferred Language / भाषा</label>
                <select
                  id="preferred-language"
                  value={language}
                  onChange={(event) => setLanguage(event.target.value as "en" | "hi")}
                  className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2.5 text-sm focus:border-brand-700 focus:outline-none"
                >
                  <option value="en">English</option>
                  <option value="hi">हिंदी (Hindi)</option>
                </select>
              </div>
            </>
          ) : null}

          <div>
            <label htmlFor="email" className="block text-xs font-semibold text-slate-700">Email Address</label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2.5 text-sm focus:border-brand-700 focus:outline-none"
              placeholder="farmer@example.com"
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-xs font-semibold text-slate-700">Password</label>
            <input
              id="password"
              type="password"
              autoComplete={mode === "register" ? "new-password" : "current-password"}
              required
              minLength={6}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2.5 text-sm focus:border-brand-700 focus:outline-none"
              placeholder="At least 6 characters"
            />
          </div>

          {error ? <p role="alert" aria-live="assertive" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-800">{error}</p> : null}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-brand-700 py-3 text-sm font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
          >
            {loading ? "Please wait…" : mode === "register" ? "Create Farmer Account" : "Sign In"}
          </button>
        </form>

        <aside className="mt-5 rounded-xl border border-emerald-100 bg-emerald-50/70 p-3 text-[11px] leading-relaxed text-emerald-950">
          <p className="font-bold">Your account stays private</p>
          <p className="mt-1">Passwords are stored using salted PBKDF2 hashing. Account checks keep each farmer’s claim and document records isolated to that account.</p>
        </aside>
      </section>
    </main>
  );
}

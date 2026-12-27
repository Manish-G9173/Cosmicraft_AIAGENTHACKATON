import { useQuery } from "@tanstack/react-query";
import { Bot, Mic, MicOff, Send, Sparkles, Volume2 } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "@/app/AuthContext";
import { useVoiceInput } from "@/hooks/useVoice";
import { claimApi } from "@/services/claimApi";
import type { WorkflowRunResponse } from "@/types/domain";

interface Message {
  role: "user" | "assistant";
  text: string;
  meta?: string;
  claimId?: string | null;
  workflow?: WorkflowRunResponse | null;
}

const QUICK_PROMPTS_HI = [
  "भारी बारिश से मेरी गेहूं की फसल खराब हो गई, क्या करूं?",
  "मुझे कौन-कौन से दस्तावेज़ अपलोड करने बाकी हैं?",
  "PMFBY क्लेम की सूचना कैसे दें?",
];

const QUICK_PROMPTS_EN = [
  "My wheat crop was damaged by heavy rainfall, prepare my claim.",
  "What documents am I missing right now?",
  "How do I submit my loss intimation on the official portal?",
];

export function AssistantPage() {
  const { language } = useAuth();
  const { data: claims = [] } = useQuery({ queryKey: ["claims"], queryFn: claimApi.listClaims });
  const { data: savedHistory = [] } = useQuery({
    queryKey: ["assistant-history"],
    queryFn: claimApi.assistantHistory,
  });

  const [selectedClaimId, setSelectedClaimId] = useState("");
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);

  useEffect(() => {
    if (savedHistory.length > 0 && messages.length === 0) {
      setMessages(
        savedHistory.map((m) => ({
          role: m.role,
          text: m.content,
          meta: m.meta || undefined,
          claimId: m.claim_id,
        })),
      );
    } else if (savedHistory.length === 0 && messages.length === 0) {
      setMessages([
        {
          role: "assistant",
          text:
            language === "hi"
              ? "नमस्ते! मैं ClaimSaathi AI सहायक हूँ। आप बोलकर या लिखकर अपनी फसल के नुकसान, पॉलिसी, समय-सीमा, या दस्तावेज़ों के बारे में पूछ सकते हैं।"
              : "Hello! I am ClaimSaathi AI Assistant. Speak or type in Hindi or English — I will guide what to do, what is missing, and trigger the multi-agent workflow.",
          meta: "Gemini Tool Planner Ready",
        },
      ]);
    }
  }, [savedHistory, language, messages.length]);

  const voice = useVoiceInput(language, (transcript) => {
    setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
  });

  const sendMessage = async (text: string) => {
    const clean = text.trim();
    if (!clean || sending) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", text: clean }]);
    setSending(true);
    try {
      const targetClaim = selectedClaimId || claims[0]?.id || null;
      const res = await claimApi.assistantChat({
        message: clean,
        claim_id: targetClaim,
        language,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          meta: res.workflow_triggered
            ? `Orchestrator (${res.workflow?.steps_executed ?? 0} tool steps)`
            : res.provider,
          claimId: res.workflow_triggered ? targetClaim : null,
          workflow: res.workflow_triggered ? res.workflow : null,
        },
      ]);
    } catch (err: unknown) {
      const axiosErr = err as { code?: string; response?: { status?: number; data?: { detail?: string } } };
      let errorText = "Could not reach ClaimSaathi backend right now. Ensure FastAPI is running on port 8000.";
      if (axiosErr?.code === "ECONNABORTED") {
        errorText = "Gemini AI took too long to respond (timeout). Please try again — your claim data is saved.";
      } else if (axiosErr?.response?.status === 401) {
        errorText = "Your session expired. Please sign in again.";
      } else if (axiosErr?.response?.data?.detail) {
        errorText = `Backend error (${axiosErr.response.status}): ${axiosErr.response.data.detail}`;
      }
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: errorText, meta: axiosErr?.response?.status ? `HTTP ${axiosErr.response.status}` : "error" },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleSend = (e: FormEvent) => {
    e.preventDefault();
    void sendMessage(input);
  };

  const prompts = language === "hi" ? QUICK_PROMPTS_HI : QUICK_PROMPTS_EN;

  return (
    <div className="card-elevated mx-auto flex h-[calc(100vh-9.5rem)] max-w-4xl flex-col overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 bg-gradient-to-r from-brand-900 to-[#115e4b] px-5 py-4 text-white">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-400 text-slate-950">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-base font-extrabold">
              {language === "hi" ? "ClaimSaathi AI सहायक" : "ClaimSaathi AI Assistant"}
            </h1>
            <p className="text-xs text-emerald-100/85">
              Persistent history · Gemini-Planned Tool Workflow · Voice Ready
            </p>
          </div>
        </div>

        <select
          value={selectedClaimId}
          onChange={(e) => setSelectedClaimId(e.target.value)}
          className="rounded-xl border border-white/25 bg-white/10 px-3 py-1.5 text-xs font-semibold text-white focus:outline-none"
        >
          <option value="" className="text-slate-900">Auto-link latest claim</option>
          {claims.map((c) => (
            <option key={c.id} value={c.id} className="text-slate-900">
              {c.claim_reference} — {c.crop_name}
            </option>
          ))}
        </select>
      </div>
      <div className="flex flex-wrap gap-2 border-b border-stone-100 bg-[#fafaf6] px-4 py-2.5">
        {prompts.map((q) => (
          <button
            key={q}
            type="button"
            disabled={sending}
            onClick={() => void sendMessage(q)}
            className="inline-flex items-center gap-1 rounded-full border border-brand-200 bg-white px-3 py-1 text-xs font-medium text-brand-900 transition hover:bg-brand-50 disabled:opacity-50"
          >
            <Sparkles className="h-3 w-3 text-amber-500" />
            <span>{q}</span>
          </button>
        ))}
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-5">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-xs ${
                m.role === "user"
                  ? "bg-brand-700 text-white"
                  : "border border-stone-200 bg-[#fafaf6] text-slate-900"
              }`}
            >
              <p className="whitespace-pre-wrap">{m.text}</p>
              {m.workflow ? (
                <div className="mt-3 rounded-xl border border-brand-200 bg-white p-3 text-xs">
                  <span className="rounded-md bg-brand-700 px-2 py-1 text-[10px] font-bold uppercase text-white">
                    {m.workflow.plan_source === "gemini" ? "Planned by Gemini" : "Backup plan"}
                  </span>
                  <ol className="mt-3 space-y-2">
                    {m.workflow.plan.map((step, stepIndex) => (
                      <li key={`${step.tool}-${stepIndex}`} className="rounded-lg bg-stone-50 p-2.5">
                        <div className="font-semibold text-slate-900">{stepIndex + 1}. {step.title}</div>
                        <div className="mt-1 text-slate-600">{step.agent} agent · <code>{step.tool}()</code></div>
                        <p className="mt-1 text-slate-700">{step.reason}</p>
                      </li>
                    ))}
                  </ol>
                </div>
              ) : null}
              {m.role === "assistant" ? (
                <div className="mt-2 flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
                  {m.meta ? <span className="font-semibold text-brand-800">{m.meta}</span> : null}
                  <button
                    type="button"
                    onClick={() => voice.speak(m.text)}
                    className="inline-flex items-center gap-1 font-bold text-slate-700 hover:text-brand-800"
                  >
                    <Volume2 className="h-3.5 w-3.5" /> Read aloud
                  </button>
                  {m.claimId ? (
                    <Link to={`/app/claims/${m.claimId}`} className="font-bold text-brand-700 hover:underline">
                      View Agent Timeline →
                    </Link>
                  ) : null}
                </div>
              ) : null}
            </div>
          </div>
        ))}
        {sending ? (
          <p className="text-xs font-semibold text-brand-700">
            Running ClaimSaathi AI agents & Gemini…
          </p>
        ) : null}
      </div>

      <form onSubmit={handleSend} className="flex items-center gap-2 border-t border-stone-200 bg-white p-3.5">
        {voice.isSupported ? (
          <button
            type="button"
            aria-label="Tap to speak"
            onClick={voice.startListening}
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border transition ${
              voice.listening
                ? "animate-pulse border-red-400 bg-red-600 text-white"
                : "border-brand-200 bg-brand-50 text-brand-800 hover:bg-brand-100"
            }`}
          >
            {voice.listening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
          </button>
        ) : null}
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={
            language === "hi"
              ? "बोलें या लिखें: जैसे भारी बारिश से फसल खराब हो गई..."
              : "Speak or type in Hindi / English..."
          }
          className="flex-1 rounded-xl border border-stone-300 px-4 py-2.5 text-sm focus:border-brand-700 focus:outline-none"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="inline-flex h-11 items-center gap-1.5 rounded-xl bg-brand-700 px-5 text-sm font-bold text-white hover:bg-brand-800 disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
          <span className="hidden sm:inline">Send</span>
        </button>
      </form>
    </div>
  );
}

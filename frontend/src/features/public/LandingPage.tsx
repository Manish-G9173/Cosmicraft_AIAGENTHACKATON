import {
  ArrowDown,
  ArrowRight,
  Bot,
  Check,
  Clock3,
  FileCheck2,
  FileSearch,
  Scale,
  ShieldCheck,
  Sprout,
  UploadCloud,
} from "lucide-react";
import { useEffect, useState, type CSSProperties, type PointerEvent as ReactPointerEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/app/AuthContext";
import { claimApi } from "@/services/claimApi";

const copy = {
  en: {
    subtitle: "Crop insurance claim preparation, made clearer",
    signIn: "Sign In",
    getStarted: "Get Started",
    dashboard: "Open Dashboard",
    heroEyebrow: "A practical companion for crop-loss claims",
    heroTitle: "A crop loss is hard enough. Get a clear next step.",
    heroDescription: "ClaimSaathi helps you organize documents, spot mismatches, check policy deadlines, and prepare a claim packet in Hindi or English. It never files a claim for you.",
    createAccount: "Create Free Account",
    demoWorkspace: "Launch Demo Farmer Workspace",
    demoDescription: "Explore clearly labeled synthetic claims with area and cause mismatches, policy and loss documents, a 7-day rainfall chart when available, the 24-field portal sheet, and rejection review.",
    demoLoading: "Opening demo workspace…",
    demoUnavailable: "The demo workspace is unavailable right now. Please create an account or sign in.",
    existingAccount: "Already have an account?",
    scrollHint: "See how it works",
    answersTitle: "Three clear answers for every claim",
    answers: [
      ["What should I do?", "See the relevant policy steps and deadline in plain language."],
      ["What is missing or mismatched?", "Compare claim details with your uploaded documents and records."],
      ["What is my next action?", "Get a focused checklist and a preparation report to review."],
    ],
    howTitle: "How it works",
    howDescription: "Move from reporting a loss to a clear, reviewable claim preparation packet.",
    steps: [
      ["Report Crop Loss", "Enter the crop, loss date, cause, and affected area."],
      ["Upload Docs & Photos", "Add policy, land, bank, sowing, and loss evidence."],
      ["Auto-Verify Everything", "Rule checks compare key values, deadlines, and missing evidence."],
      ["Ready PDF & 24-Field Portal Sheet", "Review a downloadable summary and copy available values."],
    ],
    compareTitle: "Why ClaimSaathi vs a plain chatbot?",
    compareDescription: "Purpose-built claim records and checks help keep the review grounded in the documents you provide.",
    compareHeadings: ["What you need", "ClaimSaathi", "Plain chatbot"],
    compareRows: [
      ["Cross-document mismatch audit", "Checks crop, area, cause, and IFSC across records", "You compare files and remember the differences"],
      ["7-day archived rainfall", "Open-Meteo history when district and dates are supported", "No claim-linked archive chart built in"],
      ["Persistent case tracking", "Claim workspace keeps documents, tasks, and timeline together", "Context may depend on chat history"],
      ["PMFBY portal preparation", "24-field copy sheet with sourced values and manual notes", "No generated claim-specific portal sheet"],
      ["Rejection letter review", "Checks recorded facts and prepares an appeal draft", "No connected claim record or evidence audit"],
    ],
    featureTitle: "Built around the work farmers need to do",
    features: [
      [Bot, "7 Specialized AI Agents", "Focused roles plan and carry out evidence, policy, deadline, and claim-preparation steps. Python validates tools and runs required checks."],
      [Clock3, "Deadline Guardian", "Shows policy-based reporting windows and helps you keep track of next actions."],
      [ShieldCheck, "Private & Verified", "Account-scoped claim records with rule-based checks that show which documents support each value."],
      [Scale, "Rejection & Appeal Helper", "Review rejection reasons against saved facts and prepare a grievance or appeal draft."],
    ],
    ctaTitle: "Get your claim details organized before you contact the insurer.",
    ctaDescription: "Create an account to keep your claim preparation in one private workspace.",
    footerDisclaimer: "ClaimSaathi helps prepare and review claim information. It does not submit claims automatically and cannot guarantee approval.",
    officialPortal: "Official PMFBY Portal",
    helpline: "Helpline",
    footerCopyright: "ClaimSaathi · Farmer claim preparation assistant",
    included: "Included",
    compareNote: "A chatbot can help answer questions; ClaimSaathi adds a saved case, document checks, and a structured preparation sheet.",
  },
  hi: {
    subtitle: "फसल बीमा दावे की तैयारी, अब आसान",
    signIn: "साइन इन",
    getStarted: "शुरू करें",
    dashboard: "डैशबोर्ड खोलें",
    heroEyebrow: "फसल नुकसान के दावे के लिए व्यावहारिक साथी",
    heroTitle: "फसल का नुकसान काफी कठिन है। अगला कदम साफ़ जानें।",
    heroDescription: "ClaimSaathi दस्तावेज़ व्यवस्थित करने, उनमें अंतर पहचानने, पॉलिसी की समय-सीमा देखने और हिंदी या अंग्रेज़ी में दावा तैयार करने में मदद करता है। यह आपकी ओर से दावा जमा नहीं करता।",
    createAccount: "मुफ़्त खाता बनाएँ",
    demoWorkspace: "डेमो किसान कार्यक्षेत्र खोलें",
    demoDescription: "स्पष्ट रूप से सिंथेटिक चिह्नित दावों में क्षेत्रफल और नुकसान के कारण के अंतर, पॉलिसी व नुकसान दस्तावेज़, उपलब्ध होने पर 7-दिन का वर्षा चार्ट, 24-फ़ील्ड पोर्टल शीट और अस्वीकृति समीक्षा देखें।",
    demoLoading: "डेमो कार्यक्षेत्र खुल रहा है…",
    demoUnavailable: "डेमो कार्यक्षेत्र अभी उपलब्ध नहीं है। खाता बनाएँ या साइन इन करें।",
    existingAccount: "पहले से खाता है?",
    scrollHint: "जानें यह कैसे काम करता है",
    answersTitle: "हर दावे के लिए तीन साफ़ जवाब",
    answers: [
      ["मुझे क्या करना चाहिए?", "पॉलिसी के ज़रूरी कदम और समय-सीमा सरल भाषा में देखें।"],
      ["क्या कमी या अंतर है?", "दावे की जानकारी को अपलोड किए दस्तावेज़ों और रिकॉर्ड से मिलाएँ।"],
      ["मेरा अगला कदम क्या है?", "ज़रूरी कामों की सूची और समीक्षा के लिए तैयारी रिपोर्ट पाएँ।"],
    ],
    howTitle: "यह कैसे काम करता है",
    howDescription: "नुकसान की जानकारी से समीक्षा योग्य दावा तैयारी तक चार आसान कदम।",
    steps: [
      ["फसल नुकसान बताएँ", "फसल, नुकसान की तारीख, कारण और प्रभावित क्षेत्र दर्ज करें।"],
      ["दस्तावेज़ और फ़ोटो अपलोड करें", "पॉलिसी, ज़मीन, बैंक, बुआई और नुकसान के प्रमाण जोड़ें।"],
      ["स्वचालित जाँच पाएँ", "नियम आधारित जाँच जानकारी, समय-सीमा और दस्तावेज़ों की कमी मिलाती है।"],
      ["PDF और 24-फ़ील्ड पोर्टल शीट पाएँ", "डाउनलोड करने योग्य सारांश देखें और उपलब्ध जानकारी कॉपी करें।"],
    ],
    compareTitle: "ClaimSaathi या सामान्य चैटबॉट?",
    compareDescription: "दस्तावेज़ और अलग-अलग जाँचें समीक्षा को आपके दिए रिकॉर्ड से जोड़कर रखती हैं।",
    compareHeadings: ["ज़रूरत", "ClaimSaathi", "सामान्य चैटबॉट"],
    compareRows: [
      ["दस्तावेज़ों के बीच अंतर", "रिकॉर्ड में फसल, क्षेत्र, कारण और IFSC मिलाता है", "आपको फ़ाइलें खुद मिलाकर अंतर याद रखना होता है"],
      ["7-दिन की पुरानी वर्षा जानकारी", "समर्थित ज़िले और तारीख़ के लिए Open-Meteo रिकॉर्ड", "दावे से जुड़ा वर्षा चार्ट उपलब्ध नहीं"],
      ["दावे का रिकॉर्ड", "दस्तावेज़, काम और समयरेखा एक जगह सहेजता है", "जानकारी चैट इतिहास पर निर्भर हो सकती है"],
      ["PMFBY पोर्टल तैयारी", "स्रोत और मैन्युअल निर्देशों सहित 24-फ़ील्ड शीट", "दावे के लिए तैयार पोर्टल शीट नहीं"],
      ["अस्वीकृति पत्र की समीक्षा", "दर्ज तथ्यों से कारण मिलाकर अपील का मसौदा बनाता है", "जुड़ा हुआ दावा रिकॉर्ड या दस्तावेज़ जाँच नहीं"],
    ],
    featureTitle: "किसान के ज़रूरी कामों के लिए बनाया गया",
    features: [
      [Bot, "7 विशेष AI एजेंट", "अलग भूमिकाएँ दस्तावेज़, पॉलिसी, समय-सीमा और दावा तैयारी के कदम चुनती हैं। Python टूल जाँचता और ज़रूरी नियम चलाता है।"],
      [Clock3, "समय-सीमा सहायक", "पॉलिसी की रिपोर्टिंग अवधि दिखाता है और अगले कदम याद रखने में मदद करता है।"],
      [ShieldCheck, "निजी और स्रोत-जाँचा रिकॉर्ड", "हर खाते के अपने दावे और नियम आधारित जाँच, जिनमें हर जानकारी का स्रोत दिखता है।"],
      [Scale, "अस्वीकृति और अपील सहायक", "अस्वीकृति के कारणों को दर्ज तथ्यों से मिलाकर शिकायत या अपील का मसौदा तैयार करता है।"],
    ],
    ctaTitle: "बीमा कंपनी से बात करने से पहले दावे की जानकारी व्यवस्थित करें।",
    ctaDescription: "अपनी दावा तैयारी को एक निजी कार्यक्षेत्र में रखने के लिए खाता बनाएँ।",
    footerDisclaimer: "ClaimSaathi दावा जानकारी तैयार और जाँचने में मदद करता है। यह अपने आप दावा जमा नहीं करता और मंज़ूरी की गारंटी नहीं देता।",
    officialPortal: "आधिकारिक PMFBY पोर्टल",
    helpline: "हेल्पलाइन",
    footerCopyright: "ClaimSaathi · किसान दावा तैयारी सहायक",
    included: "शामिल",
    compareNote: "चैटबॉट सवालों के जवाब दे सकता है; ClaimSaathi सहेजा हुआ दावा, दस्तावेज़ जाँच और व्यवस्थित तैयारी शीट देता है।",
  },
} as const;

export function LandingPage() {
  const { user, language, setLanguage, setSession } = useAuth();
  const navigate = useNavigate();
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoError, setDemoError] = useState("");
  const [spotlightEnabled, setSpotlightEnabled] = useState(false);
  const [spotlightVisible, setSpotlightVisible] = useState(false);
  const [spotlightPosition, setSpotlightPosition] = useState<{ x: number; y: number } | null>(null);
  const [scrollProgress, setScrollProgress] = useState(0);
  const content = copy[language];

  useEffect(() => {
    const pointerQuery = window.matchMedia(
      "(hover: hover) and (pointer: fine) and (any-pointer: fine) and (not (any-pointer: coarse))",
    );
    const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    const updateSpotlightSupport = () => {
      const enabled = pointerQuery.matches && !motionQuery.matches;
      setSpotlightEnabled(enabled);
      if (!enabled) {
        setSpotlightVisible(false);
        setSpotlightPosition(null);
      }
    };

    updateSpotlightSupport();
    pointerQuery.addEventListener("change", updateSpotlightSupport);
    motionQuery.addEventListener("change", updateSpotlightSupport);
    return () => {
      pointerQuery.removeEventListener("change", updateSpotlightSupport);
      motionQuery.removeEventListener("change", updateSpotlightSupport);
    };
  }, []);

  useEffect(() => {
    const updateScrollProgress = () => {
      const scrollableHeight = document.documentElement.scrollHeight - window.innerHeight;
      const nextProgress =
        scrollableHeight > 0 ? Math.max(0, Math.min(window.scrollY / scrollableHeight, 1)) : 0;
      setScrollProgress((current) => (Math.abs(current - nextProgress) < 0.002 ? current : nextProgress));
    };

    updateScrollProgress();
    window.addEventListener("scroll", updateScrollProgress, { passive: true });
    window.addEventListener("resize", updateScrollProgress);
    return () => {
      window.removeEventListener("scroll", updateScrollProgress);
      window.removeEventListener("resize", updateScrollProgress);
    };
  }, []);

  useEffect(() => {
    const revealRoot = document.querySelector<HTMLElement>("[data-scroll-reveal-root]");
    if (!revealRoot || typeof IntersectionObserver === "undefined") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let observer: IntersectionObserver | undefined;
    try {
      const targets = revealRoot.querySelectorAll<HTMLElement>("[data-scroll-reveal]");
      if (!targets.length) return;

      observer = new IntersectionObserver(
        (entries, activeObserver) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add("scroll-reveal-visible");
              activeObserver.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.12, rootMargin: "0px 0px -4% 0px" },
      );

      revealRoot.classList.add("scroll-reveal-ready");
      targets.forEach((target) => observer?.observe(target));
    } catch {
      revealRoot.classList.remove("scroll-reveal-ready");
      observer?.disconnect();
      return;
    }

    return () => {
      observer?.disconnect();
      revealRoot.classList.remove("scroll-reveal-ready");
      revealRoot.querySelectorAll(".scroll-reveal-visible").forEach((target) => {
        target.classList.remove("scroll-reveal-visible");
      });
    };
  }, []);

  const setPageLanguage = (nextLanguage: "en" | "hi") => {
    setLanguage(nextLanguage);
  };

  const launchDemo = async () => {
    setDemoLoading(true);
    setDemoError("");
    try {
      const session = await claimApi.demoLogin();
      setSession(session.access_token, session.user);
      navigate("/app");
    } catch {
      setDemoError(content.demoUnavailable);
    } finally {
      setDemoLoading(false);
    }
  };

  const moveHeroSpotlight = (event: ReactPointerEvent<HTMLElement>) => {
    if (event.pointerType !== "mouse") {
      setSpotlightVisible(false);
      return;
    }
    if (!spotlightEnabled) return;
    const bounds = event.currentTarget.getBoundingClientRect();
    setSpotlightPosition({ x: event.clientX - bounds.left, y: event.clientY - bounds.top });
    setSpotlightVisible(true);
  };

  const spotlightStyle = spotlightPosition
    ? ({
        "--spotlight-x": `${spotlightPosition.x}px`,
        "--spotlight-y": `${spotlightPosition.y}px`,
        backgroundImage: "url('/hero-field.jpg')",
        maskImage:
          "radial-gradient(circle 180px at var(--spotlight-x) var(--spotlight-y), black 0 125px, transparent 180px)",
        WebkitMaskImage:
          "radial-gradient(circle 180px at var(--spotlight-x) var(--spotlight-y), black 0 125px, transparent 180px)",
      } as CSSProperties)
    : undefined;

  return (
    <div data-scroll-reveal-root className="min-h-screen overflow-x-hidden bg-[#fbfcf8] text-slate-900">
      <header className="sticky top-0 z-30 border-b border-emerald-950/10 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
          <Link to="/" className="flex min-w-0 items-center gap-2.5">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-800 text-lime-300">
              <Sprout className="h-5 w-5" />
            </span>
            <span className="min-w-0">
              <span className="block text-base font-extrabold leading-tight tracking-tight text-brand-950">ClaimSaathi</span>
              <span className="hidden text-[10px] font-medium text-slate-500 sm:block">{content.subtitle}</span>
            </span>
          </Link>

          <nav className="flex shrink-0 items-center gap-2 sm:gap-3" aria-label="Main navigation">
            <div className="flex rounded-full border border-stone-200 bg-stone-50 p-0.5 text-[11px] font-bold">
              <button type="button" aria-pressed={language === "en"} onClick={() => setPageLanguage("en")} className={`rounded-full px-2.5 py-1.5 ${language === "en" ? "bg-brand-800 text-white" : "text-slate-600 hover:text-slate-900"}`}>EN</button>
              <button type="button" aria-pressed={language === "hi"} onClick={() => setPageLanguage("hi")} className={`rounded-full px-2.5 py-1.5 ${language === "hi" ? "bg-brand-800 text-white" : "text-slate-600 hover:text-slate-900"}`}>हिंदी</button>
            </div>
            {user ? (
              <Link to="/app" className="rounded-full bg-brand-800 px-3.5 py-2 text-xs font-bold text-white hover:bg-brand-900 sm:px-4 sm:text-sm">{content.dashboard}</Link>
            ) : (
              <>
                <Link to="/auth" className="hidden rounded-full px-2.5 py-2 text-xs font-bold text-slate-700 hover:bg-stone-100 sm:inline-flex sm:px-3 sm:text-sm">{content.signIn}</Link>
                <Link to="/auth?mode=register" className="rounded-full bg-brand-800 px-3.5 py-2 text-xs font-bold text-white hover:bg-brand-900 sm:px-4 sm:text-sm">{content.getStarted}</Link>
              </>
            )}
          </nav>
        </div>
        <div aria-hidden="true" className="pointer-events-none absolute inset-x-0 bottom-0 h-0.5">
          <div className="h-full origin-left bg-emerald-700" style={{ transform: `scaleX(${scrollProgress})` }} />
        </div>
      </header>

      <main>
        <section
          data-scroll-reveal
          onPointerMove={moveHeroSpotlight}
          onPointerLeave={(event) => {
            if (event.pointerType === "mouse") setSpotlightVisible(false);
          }}
          className="relative isolate overflow-hidden bg-gradient-to-br from-[#eef5e8] via-[#f7f8ed] to-[#f8ead4]"
        >
          <div className="pointer-events-none absolute -right-28 top-0 -z-10 h-80 w-80 rounded-full bg-lime-300/25 blur-3xl" />
          {spotlightEnabled && spotlightPosition ? (
            <div
              aria-hidden="true"
              style={spotlightStyle}
              className={`pointer-events-none absolute inset-0 z-0 bg-cover bg-center transition-opacity duration-200 motion-reduce:hidden ${spotlightVisible ? "opacity-[0.45]" : "opacity-0"}`}
            />
          ) : null}
          <div className="relative z-10 mx-auto grid max-w-7xl items-center gap-10 px-4 py-14 sm:px-6 sm:py-20 lg:grid-cols-12 lg:px-8 lg:py-24">
            <div className="lg:col-span-7">
              <span className="inline-flex items-center gap-2 rounded-full border border-brand-200 bg-white/75 px-3.5 py-1.5 text-xs font-bold text-brand-900">
                <Sprout className="h-4 w-4" /> {content.heroEyebrow}
              </span>
              <h1 className="mt-5 max-w-3xl text-4xl font-extrabold leading-[1.08] tracking-tight text-brand-950 sm:text-5xl lg:text-6xl">{content.heroTitle}</h1>
              <p className="mt-5 max-w-2xl text-base leading-7 text-slate-700 sm:text-lg">{content.heroDescription}</p>
              <div className="mt-7 flex flex-wrap items-center gap-3">
                {!user ? (
                  <button
                    type="button"
                    onClick={() => void launchDemo()}
                    disabled={demoLoading}
                    className="group inline-flex items-center gap-2 rounded-xl bg-brand-800 px-5 py-3 text-sm font-extrabold text-white shadow-lg shadow-emerald-950/10 transition-all duration-200 hover:-translate-y-0.5 hover:bg-brand-900 hover:shadow-xl focus-visible:-translate-y-0.5 focus-visible:bg-brand-900 focus-visible:shadow-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-700/50 disabled:cursor-wait disabled:opacity-70 motion-reduce:transform-none motion-reduce:transition-none"
                  >
                    {demoLoading ? content.demoLoading : content.demoWorkspace}
                    <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-1 group-focus-visible:translate-x-1 motion-reduce:transition-none" />
                  </button>
                ) : null}
                <Link to={user ? "/app" : "/auth?mode=register"} className="group inline-flex items-center gap-2 rounded-xl bg-[#fa7657] px-5 py-3 text-sm font-extrabold text-white shadow-lg shadow-orange-900/10 transition-all duration-200 hover:-translate-y-0.5 hover:bg-[#e96c50] hover:shadow-xl focus-visible:-translate-y-0.5 focus-visible:bg-[#e96c50] focus-visible:shadow-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-orange-700/50 motion-reduce:transform-none motion-reduce:transition-none">
                  {user ? content.dashboard : content.createAccount}<ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-1 group-focus-visible:translate-x-1 motion-reduce:transition-none" />
                </Link>
                {!user ? <p className="text-sm font-medium text-slate-700">{content.existingAccount} <Link to="/auth" className="font-extrabold text-brand-800 underline decoration-brand-300 underline-offset-4 transition-colors duration-200 hover:text-brand-600 focus-visible:text-brand-600 focus-visible:outline-none motion-reduce:transition-none">{content.signIn}</Link></p> : null}
              </div>
              {!user ? <p className="mt-3 max-w-2xl text-xs leading-relaxed text-slate-600">{content.demoDescription}</p> : null}
              {demoError ? <p role="alert" className="mt-2 text-sm font-semibold text-red-700">{demoError}</p> : null}
              <a href="#how-it-works" className="group/scroll mt-8 inline-flex items-center gap-2 text-xs font-bold text-brand-900 transition-colors duration-200 hover:text-brand-600 hover:underline focus-visible:text-brand-600 focus-visible:outline-none motion-reduce:transition-none">
                {content.scrollHint}<ArrowDown className="h-4 w-4 transition-transform duration-200 group-hover/scroll:translate-y-1 group-focus-visible/scroll:translate-y-1 motion-reduce:transition-none" />
              </a>
            </div>

            <div className="lg:col-span-5">
              <div className="rounded-[1.75rem] bg-[#073b2b] p-5 text-white shadow-2xl shadow-emerald-950/20 sm:p-6">
                <div className="flex items-center gap-2 text-lime-300"><Check className="h-5 w-5" /><p className="text-xs font-extrabold uppercase tracking-[0.12em]">{content.answersTitle}</p></div>
                <div className="mt-4 space-y-3">
                  {content.answers.map(([question, answer], index) => (
                    <article key={question} className="rounded-2xl border border-lime-300/30 bg-white/[0.11] p-4 transition-colors duration-200 hover:border-lime-300/60 hover:bg-white/[0.15] motion-reduce:transition-none">
                      <div className="flex items-start gap-3">
                        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-lime-300 text-xs font-extrabold text-emerald-950">{index + 1}</span>
                        <div><h2 className="text-sm font-bold text-white">{question}</h2><p className="mt-1.5 text-xs leading-relaxed text-emerald-100/90">{answer}</p></div>
                      </div>
                    </article>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section data-scroll-reveal id="how-it-works" className="scroll-mt-24 border-b border-stone-200 bg-white py-16 sm:py-20">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="max-w-2xl">
              <p className="text-xs font-extrabold uppercase tracking-[0.15em] text-brand-700">01 / {content.howTitle}</p>
              <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-brand-950 sm:text-4xl">{content.howTitle}</h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">{content.howDescription}</p>
            </div>
            <div className="mt-9 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {content.steps.map(([title, description], index) => {
                const StepIcon = [FileSearch, UploadCloud, ShieldCheck, FileCheck2][index];
                return (
                  <article
                    key={title}
                    data-scroll-reveal
                    style={{ "--scroll-reveal-delay": `${index * 80}ms` } as CSSProperties}
                    tabIndex={0}
                    className="group relative rounded-2xl border border-stone-200 bg-[#fbfcf8] p-5 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:border-emerald-600 hover:bg-emerald-50 hover:shadow-lg focus-visible:-translate-y-1 focus-visible:border-emerald-600 focus-visible:bg-emerald-50 focus-visible:shadow-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600/50 active:scale-[0.99] motion-reduce:transform-none motion-reduce:transition-none"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-3xl font-black tracking-tight text-emerald-900 transition-colors duration-200 group-hover:text-emerald-950 group-focus-visible:text-emerald-950 motion-reduce:transition-none">0{index + 1}</span>
                      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-100 text-brand-800 transition-colors duration-200 group-hover:bg-emerald-200 group-hover:text-emerald-950 group-focus-visible:bg-emerald-200 group-focus-visible:text-emerald-950 motion-reduce:transition-none"><StepIcon className="h-5 w-5" /></span>
                    </div>
                    <h3 className="mt-5 text-base font-extrabold text-slate-900">{title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-slate-600">{description}</p>
                  </article>
                );
              })}
            </div>
          </div>
        </section>

        <section data-scroll-reveal className="bg-[#f4f7f1] py-16 sm:py-20">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="max-w-3xl">
              <p className="text-xs font-extrabold uppercase tracking-[0.15em] text-brand-700">02 / {language === "en" ? "Purpose-built checks" : "दावे के लिए खास जाँचें"}</p>
              <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-brand-950 sm:text-4xl">{content.compareTitle}</h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">{content.compareDescription}</p>
            </div>
            <div className="mt-8 overflow-x-auto rounded-2xl border border-stone-200 bg-white shadow-sm">
              <table className="w-full min-w-[760px] border-collapse text-left text-sm">
                <thead className="bg-[#073b2b] text-white">
                  <tr>{content.compareHeadings.map((heading, index) => <th key={heading} className={`px-5 py-4 text-xs font-extrabold uppercase tracking-wide ${index === 0 ? "w-[25%]" : "w-[37.5%]"}`}>{heading}</th>)}</tr>
                </thead>
                <tbody className="divide-y divide-stone-100">
                  {content.compareRows.map(([capability, saathi, chatbot]) => (
                    <tr key={capability}>
                      <th scope="row" className="px-5 py-4 align-top font-bold text-slate-900">{capability}</th>
                      <td className="px-5 py-4 align-top"><span className="mb-1 inline-flex items-center gap-1 text-[10px] font-extrabold uppercase tracking-wide text-emerald-800"><Check className="h-3.5 w-3.5" />{content.included}</span><p className="text-xs leading-relaxed text-slate-700">{saathi}</p></td>
                      <td className="px-5 py-4 align-top text-xs leading-relaxed text-slate-500">{chatbot}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-xs text-slate-500">{content.compareNote}</p>
          </div>
        </section>

        <section data-scroll-reveal className="bg-white py-16 sm:py-20">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="max-w-2xl">
              <p className="text-xs font-extrabold uppercase tracking-[0.15em] text-brand-700">03 / {language === "en" ? "A steadier way to prepare" : "दावे की बेहतर तैयारी"}</p>
              <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-brand-950 sm:text-4xl">{content.featureTitle}</h2>
            </div>
            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {content.features.map(([FeatureIcon, title, description], index) => (
                <article
                  key={title}
                  data-scroll-reveal
                  style={{ "--scroll-reveal-delay": `${index * 80}ms` } as CSSProperties}
                  tabIndex={0}
                  className="group rounded-2xl border border-stone-200 bg-white p-5 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:border-emerald-600 hover:bg-emerald-50 hover:shadow-lg focus-visible:-translate-y-1 focus-visible:border-emerald-600 focus-visible:bg-emerald-50 focus-visible:shadow-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600/50 active:scale-[0.99] motion-reduce:transform-none motion-reduce:transition-none"
                >
                  <span className={`flex h-11 w-11 items-center justify-center rounded-xl transition-all duration-200 group-hover:brightness-90 group-focus-visible:brightness-90 motion-reduce:transition-none ${["bg-emerald-100 text-emerald-900", "bg-amber-100 text-amber-900", "bg-sky-100 text-sky-900", "bg-violet-100 text-violet-900"][index]}`}><FeatureIcon className="h-5 w-5" /></span>
                  <h3 className="mt-4 text-base font-extrabold text-slate-900">{title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">{description}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section data-scroll-reveal className="px-4 pb-14 sm:px-6 sm:pb-20 lg:px-8">
          <div className="mx-auto flex max-w-7xl flex-col gap-6 rounded-[1.75rem] bg-[#073b2b] px-6 py-9 text-white sm:px-10 sm:py-12 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-2xl">
              <p className="text-xs font-extrabold uppercase tracking-[0.15em] text-lime-300">{language === "en" ? "Start with your own account" : "अपने खाते से शुरुआत करें"}</p>
              <h2 className="mt-3 text-2xl font-extrabold tracking-tight sm:text-3xl">{content.ctaTitle}</h2>
              <p className="mt-3 text-sm leading-relaxed text-emerald-100">{content.ctaDescription}</p>
            </div>
            <div className="flex shrink-0 flex-wrap gap-3">
              <Link to={user ? "/app" : "/auth?mode=register"} className="inline-flex items-center gap-2 rounded-xl bg-lime-300 px-5 py-3 text-sm font-extrabold text-emerald-950 hover:bg-lime-200">{user ? content.dashboard : content.createAccount}<ArrowRight className="h-4 w-4" /></Link>
              {!user ? <Link to="/auth" className="rounded-xl border border-white/30 px-5 py-3 text-sm font-bold text-white hover:bg-white/10">{content.signIn}</Link> : null}
            </div>
          </div>
        </section>
      </main>

      <footer data-scroll-reveal className="border-t border-stone-200 bg-[#f4f7f1]">
        <div className="mx-auto grid max-w-7xl gap-5 px-4 py-7 sm:px-6 md:grid-cols-[1fr_auto] md:items-center lg:px-8">
          <div className="max-w-3xl">
            <p className="text-xs leading-relaxed text-slate-700">{content.footerDisclaimer}</p>
            <p className="mt-2 text-[11px] text-slate-500">{content.footerCopyright}</p>
          </div>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs font-bold">
            <a href="https://pmfby.gov.in/" target="_blank" rel="noreferrer" className="text-brand-800 underline decoration-brand-300 underline-offset-4 hover:text-brand-950">{content.officialPortal}</a>
            <span className="text-slate-700">{content.helpline}: 14447</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

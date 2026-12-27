import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Mic, MicOff, Sparkles } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "@/app/AuthContext";
import { useVoiceInput } from "@/hooks/useVoice";
import { claimApi } from "@/services/claimApi";

const DAMAGE_TYPES = [
  { value: "Heavy Rainfall / Waterlogging", emoji: "🌧️", hi: "भारी बारिश / जलभराव", cat: "LOCALIZED_CALAMITY" },
  { value: "Flood / Inundation", emoji: "🌊", hi: "बाढ़", cat: "MID_SEASON_ADVERSITY" },
  { value: "Hailstorm", emoji: "🧊", hi: "ओलावृष्टि", cat: "LOCALIZED_CALAMITY" },
  { value: "Drought / Dry Spell", emoji: "☀️", hi: "सूखा", cat: "MID_SEASON_ADVERSITY" },
  { value: "Pest / Disease Attack", emoji: "🐛", hi: "कीट / रोग", cat: "PEST_DISEASE" },
  { value: "Post-Harvest Rain Damage", emoji: "🌾", hi: "कटाई के बाद बारिश", cat: "POST_HARVEST" },
];

export function CreateClaimPage() {
  const { language } = useAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const { data: farms = [] } = useQuery({ queryKey: ["farms"], queryFn: claimApi.listFarms });
  const { data: policies = [] } = useQuery({ queryKey: ["policies"], queryFn: claimApi.listPolicies });

  const [farmId, setFarmId] = useState("");
  const [policyId, setPolicyId] = useState("");
  const [cropName, setCropName] = useState("Wheat");
  const [cropSeason, setCropSeason] = useState("Rabi 2026");
  const [cultivationDetails, setCultivationDetails] = useState("");
  const [damageCause, setDamageCause] = useState(DAMAGE_TYPES[0].value);
  const [lossCategory, setLossCategory] = useState(DAMAGE_TYPES[0].cat);
  const [damageDate, setDamageDate] = useState(new Date().toISOString().slice(0, 10));
  const [incidentTime, setIncidentTime] = useState("06:30");
  const [affectedArea, setAffectedArea] = useState("");
  const [description, setDescription] = useState("");
  const [runAgentsNow, setRunAgentsNow] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const voice = useVoiceInput(language, (text) => {
    setDescription((prev) => (prev ? `${prev} ${text}` : text));
  });

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const claim = await claimApi.createClaim({
        farm_id: farmId || null,
        policy_id: policyId || null,
        crop_name: cropName,
        crop_season: cropSeason,
        cultivation_details: cultivationDetails || null,
        damage_cause: damageCause,
        loss_category: lossCategory,
        damage_date: damageDate || null,
        incident_time: incidentTime || null,
        affected_area_hectares: affectedArea ? Number(affectedArea) : null,
        description,
      });
      if (runAgentsNow) {
        const goal = description.trim() || `Prepare insurance claim for ${cropName} damaged by ${damageCause}.`;
        await claimApi.runAgentWorkflow(claim.id, goal);
      }
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["claims"] }),
        qc.invalidateQueries({ queryKey: ["dashboard"] }),
      ]);
      navigate(`/app/claims/${claim.id}`);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(msg || "Could not create claim.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 sm:text-3xl">
          {language === "hi" ? "फसल नुकसान की रिपोर्ट दर्ज करें" : "Report Crop Loss & Start Claim"}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          {language === "hi"
            ? "नुकसान का प्रकार चुनें, तारीख भरें और आवाज़ या लिखकर अपनी समस्या बताएं।"
            : "Tap your damage type, enter basic crop & incident details, or speak directly in Hindi or English."}
        </p>
      </div>

      <form onSubmit={(e) => void handleSubmit(e)} className="card-elevated app-card-hover space-y-6 p-6 sm:p-7" data-hover-panel>
        {/* Step 1: Big Visual Damage Type Picker */}
        <div>
          <p className="text-sm font-bold text-slate-900">
            {language === "hi" ? "1. फसल को नुकसान कैसे हुआ?" : "1. What damaged your crop?"}
          </p>
          <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3">
            {DAMAGE_TYPES.map((d) => {
              const active = damageCause === d.value;
              return (
                <button
                  key={d.value}
                  type="button"
                  onClick={() => {
                    setDamageCause(d.value);
                    setLossCategory(d.cat);
                  }}
                  className={`cursor-pointer flex flex-col items-center gap-1.5 rounded-2xl border-2 p-3.5 text-center transition ${
                    active
                      ? "border-brand-700 bg-brand-50 text-brand-900 shadow-sm"
                      : "border-stone-200 bg-white text-slate-700 hover:border-brand-300"
                  }`}
                >
                  <span className="text-2xl" aria-hidden="true">{d.emoji}</span>
                  <span className="text-xs font-bold leading-tight">
                    {language === "hi" ? d.hi : d.value}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Step 2: Crop & Incident Date/Time */}
        <div className="space-y-4 border-t border-stone-100 pt-5">
          <p className="text-sm font-bold text-slate-900">
            {language === "hi" ? "2. फसल व घटना का विवरण" : "2. Crop, Season & Incident Time"}
          </p>
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="crop-name" className="block text-xs font-semibold text-slate-700">
                {language === "hi" ? "फसल" : "Crop Name"}
              </label>
              <input
                id="crop-name"
                required
                value={cropName}
                onChange={(e) => setCropName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="crop-season" className="block text-xs font-semibold text-slate-700">
                {language === "hi" ? "सीज़न" : "Season"}
              </label>
              <select
                id="crop-season"
                value={cropSeason}
                onChange={(e) => setCropSeason(e.target.value)}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
              >
                <option>Rabi 2026</option>
                <option>Kharif 2026</option>
                <option>Zaid 2026</option>
              </select>
            </div>
            <div>
              <label htmlFor="affected-area" className="block text-xs font-semibold text-slate-700">
                {language === "hi" ? "प्रभावित क्षेत्र (हेक्टेयर)" : "Affected Area (ha)"}
              </label>
              <input
                id="affected-area"
                type="number"
                step="0.01"
                min="0.01"
                placeholder="e.g. 2.0"
                value={affectedArea}
                onChange={(e) => setAffectedArea(e.target.value)}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="damage-date" className="block text-xs font-semibold text-slate-700">
                {language === "hi" ? "नुकसान की तारीख" : "Incident Date"}
              </label>
              <input
                id="damage-date"
                type="date"
                value={damageDate}
                onChange={(e) => setDamageDate(e.target.value)}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="incident-time" className="block text-xs font-semibold text-slate-700">
                {language === "hi" ? "लगभग समय (वैकल्पिक)" : "Approx. Time (optional)"}
              </label>
              <input
                id="incident-time"
                type="time"
                value={incidentTime}
                onChange={(e) => setIncidentTime(e.target.value)}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
              />
            </div>
          </div>
        </div>

        {/* Step 3: Link Farm & Policy */}
        <div className="grid gap-4 border-t border-stone-100 pt-5 sm:grid-cols-2">
          <div>
            <label htmlFor="farm-select" className="block text-xs font-semibold text-slate-700">
              {language === "hi" ? "खेत चुनें" : "Linked Farm"}
            </label>
            <select
              id="farm-select"
              value={farmId}
              onChange={(e) => setFarmId(e.target.value)}
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
            >
              <option value="">-- Select farm (optional) --</option>
              {farms.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.farm_name} ({f.area_hectares} ha)
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="policy-select" className="block text-xs font-semibold text-slate-700">
              {language === "hi" ? "बीमा पॉलिसी चुनें" : "Linked Policy"}
            </label>
            <select
              id="policy-select"
              value={policyId}
              onChange={(e) => setPolicyId(e.target.value)}
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
            >
              <option value="">-- Select policy (optional) --</option>
              {policies.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.scheme_name} ({p.policy_number || "No #"})
                </option>
              ))}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label htmlFor="cultivation" className="block text-xs font-semibold text-slate-700">
              {language === "hi" ? "खेती/बुआई का विवरण (वैकल्पिक)" : "Cultivation Details (sowing date, crop stage, optional)"}
            </label>
            <input
              id="cultivation"
              value={cultivationDetails}
              onChange={(e) => setCultivationDetails(e.target.value)}
              placeholder="e.g. Sown in Nov, grain-filling stage"
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
            />
          </div>
        </div>

        {/* Step 4: Voice / Text Description */}
        <div className="border-t border-stone-100 pt-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label htmlFor="desc" className="text-sm font-bold text-slate-900">
              {language === "hi" ? "3. क्या हुआ, अपने शब्दों में बताएं" : "3. Explain what happened"}
            </label>
            {voice.isSupported ? (
              <button
                type="button"
                aria-label={
                  voice.listening
                    ? language === "hi" ? "सुनना बंद करें" : "Stop listening"
                    : language === "hi" ? "बोलकर लिखें" : "Tap to Speak"
                }
                onClick={() => voice.listening ? voice.stopListening() : voice.startListening()}
                className={`inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-bold transition ${
                  voice.listening
                    ? "animate-pulse bg-red-600 text-white"
                    : "bg-brand-50 text-brand-800 hover:bg-brand-100"
                }`}
              >
                {voice.listening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}
                <span>
                  {voice.listening
                    ? language === "hi" ? "सुनना बंद करें" : "Stop listening"
                    : language === "hi" ? "बोलकर लिखें" : "Tap to Speak"}
                </span>
              </button>
            ) : null}
          </div>
          <textarea
            id="desc"
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder={
              language === "hi"
                ? "उदा: कल रात भारी बारिश से मेरी गेहूं की फसल में पानी भर गया और आधे से ज्यादा खेत खराब हो गया..."
                : "Example: Heavy rainfall flooded my wheat field last night and damaged standing crops across ~2 hectares..."
            }
            className="mt-2 w-full rounded-xl border border-stone-300 px-3.5 py-2.5 text-sm"
          />
        </div>

        <label className="flex items-center gap-3 rounded-xl border border-brand-200 bg-brand-50 p-3.5 text-sm font-medium text-brand-900">
          <input
            type="checkbox"
            checked={runAgentsNow}
            onChange={(e) => setRunAgentsNow(e.target.checked)}
            className="h-4 w-4 rounded border-brand-400 text-brand-700"
          />
          <Sparkles className="h-4 w-4 shrink-0 text-brand-700" />
          <span>
            {language === "hi"
              ? "तुरंत AI एजेंट चलाएं (दस्तावेज़ जांच + समय-सीमा + दावा ड्राफ्ट)"
              : "Immediately run Orchestrator AI agents (gaps, deadlines, readiness & draft)"}
          </span>
        </label>

        {error ? (
          <p className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800">{error}</p>
        ) : null}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-xl bg-brand-700 py-3.5 text-sm font-extrabold text-white shadow-md shadow-brand-900/15 transition hover:bg-brand-800 disabled:opacity-60"
        >
          {submitting
            ? runAgentsNow
              ? "Starting Claim & Running AI Agents…"
              : "Creating Claim…"
            : language === "hi"
              ? "दावा शुरू करें और गाइड पाएं →"
              : "Start Claim & Get Guided Plan →"}
        </button>
      </form>
    </div>
  );
}

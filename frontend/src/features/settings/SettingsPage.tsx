import { useState, type FormEvent } from "react";
import { useAuth } from "@/app/AuthContext";
import { claimApi } from "@/services/claimApi";

export function SettingsPage() {
  const { user, language, setLanguage, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.profile?.full_name || "");
  const [phone, setPhone] = useState(user?.profile?.phone_number || "");
  const [stateName, setStateName] = useState(user?.profile?.state || "");
  const [district, setDistrict] = useState(user?.profile?.district || "");
  const [village, setVillage] = useState(user?.profile?.village || "");
  const [prefLang, setPrefLang] = useState<"en" | "hi">(user?.profile?.preferred_language || language);
  const [notifConsent, setNotifConsent] = useState<boolean>(Boolean(user?.profile?.notification_consent));
  const [savedMsg, setSavedMsg] = useState("");

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setSavedMsg("");
    await claimApi.updateProfile({
      full_name: fullName,
      phone_number: phone,
      state: stateName,
      district,
      village,
      preferred_language: prefLang,
      onboarding_completed: true as unknown as number,
      notification_consent: notifConsent as unknown as number,
    });
    setLanguage(prefLang);
    await refreshUser();
    setSavedMsg("Profile updated successfully.");
  };

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          {language === "hi" ? "किसान प्रोफ़ाइल और सेटिंग्स" : "Farmer Profile & Settings"}
        </h1>
        <p className="text-sm text-slate-600">
          Agents use your location and language preferences when explaining policy clauses and verifying district data.
        </p>
      </div>

      <form onSubmit={(e) => void handleSave(e)} className="app-card-hover space-y-4 rounded-xl border border-stone-200 bg-white p-6 shadow-xs" data-hover-panel>
        <div>
          <label className="block text-xs font-semibold text-slate-700">Full Name</label>
          <input
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Phone Number</label>
            <input
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Preferred Language</label>
            <select
              value={prefLang}
              onChange={(e) => setPrefLang(e.target.value as "en" | "hi")}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            >
              <option value="en">English</option>
              <option value="hi">हिंदी (Hindi)</option>
            </select>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700">State</label>
            <input
              value={stateName}
              onChange={(e) => setStateName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">District</label>
            <input
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Village</label>
            <input
              value={village}
              onChange={(e) => setVillage(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <label className="app-card-hover cursor-pointer flex items-start gap-2.5 rounded-xl border border-stone-200 bg-[#fafaf6] p-3 text-xs text-slate-700">
          <input
            type="checkbox"
            checked={notifConsent}
            onChange={(e) => setNotifConsent(e.target.checked)}
            className="mt-0.5 h-4 w-4 rounded border-stone-300 text-brand-700"
          />
          <span>
            <strong>Notification Consent:</strong> Allow ClaimSaathi to schedule in-app deadline & follow-up reminders for my active insurance claims.
          </span>
        </label>

        {savedMsg ? <p className="text-xs font-semibold text-emerald-700">{savedMsg}</p> : null}

        <button type="submit" className="rounded-lg bg-brand-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-800">
          Save Profile
        </button>
      </form>
    </div>
  );
}

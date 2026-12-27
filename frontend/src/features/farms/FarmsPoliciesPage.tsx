import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, ShieldCheck, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useAuth } from "@/app/AuthContext";
import { claimApi } from "@/services/claimApi";

export function FarmsPoliciesPage() {
  const { language } = useAuth();
  const qc = useQueryClient();
  const { data: farms = [] } = useQuery({ queryKey: ["farms"], queryFn: claimApi.listFarms });
  const { data: policies = [] } = useQuery({ queryKey: ["policies"], queryFn: claimApi.listPolicies });

  const [farmForm, setFarmForm] = useState({
    farm_name: "",
    survey_or_khasra_number: "",
    state: "Haryana",
    district: "Karnal",
    village: "",
    area_hectares: "2.0",
    irrigation_type: "Canal",
  });

  const [policyForm, setPolicyForm] = useState({
    policy_number: "",
    scheme_name: "PMFBY Crop Insurance",
    insurer_name: "",
    crop_name: "Wheat",
    state: "Haryana",
    district: "Karnal",
    coverage_start_date: "",
    coverage_end_date: "",
    sum_insured_inr: "",
    intimation_window_hours: "72",
  });

  const addFarm = async (e: FormEvent) => {
    e.preventDefault();
    await claimApi.createFarm({
      farm_name: farmForm.farm_name,
      survey_or_khasra_number: farmForm.survey_or_khasra_number || null,
      state: farmForm.state,
      district: farmForm.district,
      tehsil_or_block: null,
      village: farmForm.village || null,
      area_hectares: Number(farmForm.area_hectares),
      irrigation_type: farmForm.irrigation_type || null,
    });
    setFarmForm({ ...farmForm, farm_name: "", survey_or_khasra_number: "", village: "" });
    await qc.invalidateQueries({ queryKey: ["farms"] });
  };

  const addPolicy = async (e: FormEvent) => {
    e.preventDefault();
    await claimApi.createPolicy({
      policy_number: policyForm.policy_number || null,
      scheme_name: policyForm.scheme_name,
      insurer_name: policyForm.insurer_name || null,
      crop_name: policyForm.crop_name || null,
      state: policyForm.state || null,
      district: policyForm.district || null,
      coverage_start_date: policyForm.coverage_start_date || null,
      coverage_end_date: policyForm.coverage_end_date || null,
      sum_insured_inr: policyForm.sum_insured_inr ? Number(policyForm.sum_insured_inr) : null,
      intimation_window_hours: policyForm.intimation_window_hours ? Number(policyForm.intimation_window_hours) : null,
    });
    setPolicyForm({ ...policyForm, policy_number: "", insurer_name: "", sum_insured_inr: "" });
    await qc.invalidateQueries({ queryKey: ["policies"] });
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          {language === "hi" ? "खेत और बीमा पॉलिसियाँ" : "Farms & Insurance Policies"}
        </h1>
        <p className="text-sm text-slate-600">
          Save farm land records and insurance policy terms so the Evidence and Eligibility agents can cross-verify every claim.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Farms */}
        <section className="app-card-hover space-y-4 rounded-xl border border-stone-200 bg-white p-5 shadow-xs" data-hover-panel>
          <h2 className="text-lg font-semibold text-slate-900">Registered Farms ({farms.length})</h2>
          <form onSubmit={(e) => void addFarm(e)} className="grid gap-3 rounded-lg bg-stone-50 p-4 sm:grid-cols-2">
            <input
              required
              placeholder="Farm name (e.g. West Plot)"
              value={farmForm.farm_name}
              onChange={(e) => setFarmForm({ ...farmForm, farm_name: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm sm:col-span-2"
            />
            <input
              placeholder="Khasra / Survey No."
              value={farmForm.survey_or_khasra_number}
              onChange={(e) => setFarmForm({ ...farmForm, survey_or_khasra_number: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <input
              required
              type="number"
              step="0.01"
              min="0.01"
              placeholder="Area (hectares)"
              value={farmForm.area_hectares}
              onChange={(e) => setFarmForm({ ...farmForm, area_hectares: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="District"
              value={farmForm.district}
              onChange={(e) => setFarmForm({ ...farmForm, district: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="State"
              value={farmForm.state}
              onChange={(e) => setFarmForm({ ...farmForm, state: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-brand-700 py-2 text-sm font-semibold text-white hover:bg-brand-800 sm:col-span-2"
            >
              <Plus className="h-4 w-4" /> Add Farm Parcel
            </button>
          </form>

          <ul className="space-y-2.5">
            {farms.map((f) => (
              <li key={f.id} className="app-card-hover flex items-start justify-between rounded-lg border border-stone-200 p-3.5 text-sm" data-hover-row>
                <div>
                  <p className="font-semibold text-slate-900">{f.farm_name}</p>
                  <p className="text-xs text-slate-600">
                    {f.area_hectares} ha · Khasra: {f.survey_or_khasra_number || "N/A"} · {f.district}, {f.state}
                  </p>
                </div>
                <button
                  type="button"
                  aria-label={`Delete ${f.farm_name}`}
                  onClick={() => void claimApi.deleteFarm(f.id).then(() => qc.invalidateQueries({ queryKey: ["farms"] }))}
                  className="rounded p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-700"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </li>
            ))}
          </ul>
        </section>

        {/* Policies */}
        <section className="app-card-hover space-y-4 rounded-xl border border-stone-200 bg-white p-5 shadow-xs" data-hover-panel>
          <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
            <ShieldCheck className="h-5 w-5 text-brand-700" />
            <span>Insurance Policies ({policies.length})</span>
          </h2>
          <form onSubmit={(e) => void addPolicy(e)} className="grid gap-3 rounded-lg bg-stone-50 p-4 sm:grid-cols-2">
            <input
              required
              placeholder="Scheme Name"
              value={policyForm.scheme_name}
              onChange={(e) => setPolicyForm({ ...policyForm, scheme_name: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm sm:col-span-2"
            />
            <input
              placeholder="Policy Number"
              value={policyForm.policy_number}
              onChange={(e) => setPolicyForm({ ...policyForm, policy_number: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <input
              placeholder="Insured Crop"
              value={policyForm.crop_name}
              onChange={(e) => setPolicyForm({ ...policyForm, crop_name: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <input
              type="date"
              value={policyForm.coverage_start_date}
              onChange={(e) => setPolicyForm({ ...policyForm, coverage_start_date: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <input
              type="date"
              value={policyForm.coverage_end_date}
              onChange={(e) => setPolicyForm({ ...policyForm, coverage_end_date: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <input
              type="number"
              placeholder="Notification Window (hrs)"
              value={policyForm.intimation_window_hours}
              onChange={(e) => setPolicyForm({ ...policyForm, intimation_window_hours: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <input
              type="number"
              placeholder="Sum Insured (INR)"
              value={policyForm.sum_insured_inr}
              onChange={(e) => setPolicyForm({ ...policyForm, sum_insured_inr: e.target.value })}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-brand-700 py-2 text-sm font-semibold text-white hover:bg-brand-800 sm:col-span-2"
            >
              <Plus className="h-4 w-4" /> Add Policy
            </button>
          </form>

          <ul className="space-y-2.5">
            {policies.map((p) => (
              <li key={p.id} className="app-card-hover rounded-lg border border-stone-200 p-3.5 text-sm" data-hover-row>
                <p className="font-semibold text-slate-900">{p.scheme_name}</p>
                <p className="mt-0.5 text-xs text-slate-600">
                  Policy #: {p.policy_number || "N/A"} · Crop: {p.crop_name || "Any"} · {p.district || ""}, {p.state || ""}
                </p>
                <p className="mt-0.5 text-xs text-slate-500">
                  Window: {p.coverage_start_date || "?"} to {p.coverage_end_date || "?"} · Intimation:{" "}
                  {p.extracted_conditions?.intimation_window_hours || "Unspecified"} hrs
                </p>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}

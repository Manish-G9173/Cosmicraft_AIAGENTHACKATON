import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { claimApi } from "@/services/claimApi";
import type { WeatherResult } from "@/types/domain";

export function WeatherChartCard({ claimId }: { claimId: string }) {
  const [weather, setWeather] = useState<WeatherResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = async () => {
    setLoading(true);
    setError(null);
    try {
      setWeather(await claimApi.checkWeather(claimId));
    } catch {
      setError("Could not retrieve the Open-Meteo archive right now.");
      setWeather(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [claimId]);

  return (
    <section className="card-elevated app-card-hover p-5" data-hover-panel>
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-slate-900">7-Day Historical Weather</h2>
          <p className="mt-1 text-xs text-slate-600">Daily district rainfall near the reported incident date.</p>
        </div>
        <button type="button" onClick={() => void refresh()} disabled={loading} className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-stone-300 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-stone-50 disabled:opacity-50">
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} /> Refresh
        </button>
      </div>

      <div role="status" className={`mt-3 rounded-lg border p-3 text-xs ${error ? "border-red-200 bg-red-50 text-red-900" : "border-sky-200 bg-sky-50 text-sky-950"}`}>
        <strong>{loading ? "Loading weather records…" : error || weather?.status || "Weather unavailable"}</strong>
        {!loading && !error && weather?.summary ? <p className="mt-1">{weather.summary}</p> : null}
      </div>

      {weather?.series?.length ? (
        <div className="mt-4 h-56 w-full" aria-label="Daily rainfall chart">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={weather.series} margin={{ top: 8, right: 4, left: -22, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="date" tickFormatter={(value: string) => value.slice(5)} tick={{ fontSize: 10 }} />
              <YAxis unit=" mm" tick={{ fontSize: 10 }} />
              <Tooltip formatter={(value) => [`${String(value ?? 0)} mm`, "Rainfall"]} labelFormatter={(label) => `Date: ${String(label)}`} />
              <Bar dataKey="precipitation_mm" name="Rainfall" radius={[4, 4, 0, 0]}>
                {weather.series.map((item) => <Cell key={item.date} fill={item.is_incident_date ? "#d97706" : "#0284c7"} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : !loading && !error ? (
        <p className="mt-4 rounded-lg border border-dashed border-stone-300 p-4 text-center text-xs text-slate-500">No historical observations are available for this location and date.</p>
      ) : null}

      <p className="mt-3 text-[11px] italic text-slate-500">{weather?.disclaimer || "Weather data cannot independently prove field-level damage."}</p>
    </section>
  );
}

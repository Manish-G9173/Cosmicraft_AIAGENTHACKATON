export type ComponentState =
  | "ok"
  | "configured"
  | "not_configured"
  | "degraded"
  | "error";

export interface ComponentStatus {
  name: string;
  status: ComponentState;
  detail: string;
  milestone: string | null;
}

export interface HealthResponse {
  status: "ok";
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  milestone: string;
  deployment_mode: "local_only";
  primary_ai_provider: string;
  supabase_configured: boolean;
  gemini_configured: boolean;
  groq_configured: boolean;
}

export interface ReadinessResponse {
  overall_status: "ready_for_local_dev" | "degraded";
  service: string;
  version: string;
  timestamp: string;
  guardrails: Record<string, number>;
  components: ComponentStatus[];
}

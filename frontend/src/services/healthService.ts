import { apiClient } from "@/services/apiClient";
import type { HealthResponse, ReadinessResponse } from "@/types/health";

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await apiClient.get<HealthResponse>("/health");
  return response.data;
}

export async function fetchReadiness(): Promise<ReadinessResponse> {
  const response = await apiClient.get<ReadinessResponse>("/health/ready");
  return response.data;
}

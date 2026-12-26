import { useQuery } from "@tanstack/react-query";
import { fetchHealth, fetchReadiness } from "@/services/healthService";

export function useApiHealth() {
  const healthQuery = useQuery({
    queryKey: ["system", "health"],
    queryFn: fetchHealth,
    retry: 1,
    refetchOnWindowFocus: false,
  });

  const readinessQuery = useQuery({
    queryKey: ["system", "readiness"],
    queryFn: fetchReadiness,
    retry: 1,
    refetchOnWindowFocus: false,
  });

  const refetchAll = async () => {
    await Promise.all([healthQuery.refetch(), readinessQuery.refetch()]);
  };

  return {
    healthQuery,
    readinessQuery,
    isFetching: healthQuery.isFetching || readinessQuery.isFetching,
    refetchAll,
  };
}

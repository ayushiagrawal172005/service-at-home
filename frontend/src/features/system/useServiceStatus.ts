import { useQuery } from "@tanstack/react-query";
import { getJson } from "../../api/client";
import type { components } from "../../api/schema";

type HealthReport = components["schemas"]["HealthReport"];

export type ServiceStatusKind =
  "checking" | "operational" | "degraded" | "unavailable";

export function useServiceStatus(): ServiceStatusKind {
  const { data, isError } = useQuery({
    queryKey: ["health"],
    queryFn: () => getJson<HealthReport>("/api/health"),
    refetchInterval: 60_000,
  });
  if (isError) return "unavailable";
  if (!data) return "checking";
  return data.status === "ok" ? "operational" : "degraded";
}

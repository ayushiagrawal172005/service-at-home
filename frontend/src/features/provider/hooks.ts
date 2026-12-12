import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError, getJson, postJson, putJson } from "../../api/client";
import type { components } from "../../api/schema";

type Schemas = components["schemas"];
export type OwnProvider = Schemas["OwnProviderView"];
export type ProviderDetails = Schemas["ProviderDetailsRequest"];
export type VerificationStatus = Schemas["VerificationStatus"];

const OWN_PROVIDER_KEY = ["own-provider"];
const OWN_PROFILE_PATH = "/api/providers/profile";

/** The user's provider profile, or null before they become a provider. */
export function useOwnProvider() {
  return useQuery({
    queryKey: OWN_PROVIDER_KEY,
    queryFn: fetchOwnProvider,
    retry: false,
  });
}

async function fetchOwnProvider(): Promise<OwnProvider | null> {
  try {
    return await getJson<OwnProvider>("/api/providers/me");
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

/** Creates the provider profile when there is none yet, otherwise updates it. */
export function useSaveProvider(isNew: boolean) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (details: ProviderDetails) =>
      isNew
        ? postJson<OwnProvider>(OWN_PROFILE_PATH, details)
        : putJson<OwnProvider>(OWN_PROFILE_PATH, details),
    onSuccess: (provider) =>
      queryClient.setQueryData(OWN_PROVIDER_KEY, provider),
  });
}

/** A verified provider's public profile; anything else is thrown to the error page. */
export function usePublicProvider(providerId: string) {
  return useQuery({
    queryKey: ["providers", providerId],
    queryFn: () =>
      getJson<Schemas["PublicProviderView"]>(`/api/providers/${providerId}`),
    retry: false,
    throwOnError: true,
  });
}

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getJson, postJson, putJson } from "../../api/client";
import type { components } from "../../api/schema";
import { CATALOGUE_KEY } from "../catalog/hooks";

type Schemas = components["schemas"];
export type AdminCategory = Schemas["AdminCategoryView"];
export type CategorySettings = Schemas["CategoryUpdate"];
export type AdminProvider = Schemas["AdminProviderView"];

const ADMIN_CATEGORIES_PATH = "/api/admin/categories";
const ADMIN_PROVIDERS_PATH = "/api/admin/providers";
const ADMIN_PROVIDERS_KEY = ["admin-providers"];

/** Providers with the given status, oldest first; every provider without one. */
export function useAdminProviders(status?: Schemas["VerificationStatus"]) {
  const query = status ? `?status=${status}` : "";
  return useQuery({
    queryKey: [...ADMIN_PROVIDERS_KEY, status ?? "all"],
    queryFn: () => getJson<AdminProvider[]>(ADMIN_PROVIDERS_PATH + query),
  });
}

export function useDecideProvider() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      id,
      request,
    }: {
      id: number;
      request: Schemas["VerificationRequest"];
    }) =>
      putJson<AdminProvider>(`${ADMIN_PROVIDERS_PATH}/${id}/verify`, request),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ADMIN_PROVIDERS_KEY }),
  });
}

export function useAdminCategories() {
  return useQuery({
    queryKey: [...CATALOGUE_KEY, "admin"],
    queryFn: () => getJson<AdminCategory[]>(ADMIN_CATEGORIES_PATH),
  });
}

export function useAddCategory() {
  return useCatalogueChange((body: Schemas["NewCategory"]) =>
    postJson<AdminCategory>(ADMIN_CATEGORIES_PATH, body),
  );
}

export function useUpdateCategory() {
  return useCatalogueChange(
    ({ id, settings }: { id: number; settings: CategorySettings }) =>
      putJson<AdminCategory>(`${ADMIN_CATEGORIES_PATH}/${id}`, settings),
  );
}

/** A change that refreshes the admin list and what customers browse. */
function useCatalogueChange<Input, Output>(
  change: (input: Input) => Promise<Output>,
) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: change,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: CATALOGUE_KEY }),
  });
}

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getJson, postJson, putJson } from "../../api/client";
import type { components } from "../../api/schema";
import { CATALOGUE_KEY } from "../catalog/hooks";

type Schemas = components["schemas"];
export type AdminCategory = Schemas["AdminCategoryView"];
export type CategorySettings = Schemas["CategoryUpdate"];

const ADMIN_CATEGORIES_PATH = "/api/admin/categories";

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

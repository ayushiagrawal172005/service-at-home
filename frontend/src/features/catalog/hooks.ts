import { useQuery } from "@tanstack/react-query";
import { getJson } from "../../api/client";
import type { components } from "../../api/schema";

export type Category = components["schemas"]["CategoryView"];

/** Every catalogue query starts with this key, so one change refreshes them all. */
export const CATALOGUE_KEY = ["categories"];

export function useCategories() {
  return useQuery({
    queryKey: CATALOGUE_KEY,
    queryFn: () => getJson<Category[]>("/api/categories"),
  });
}

/** One category; a missing one is thrown to the page's error screen. */
export function useCategory(slug: string) {
  return useQuery({
    queryKey: [...CATALOGUE_KEY, "page", slug],
    queryFn: () => getJson<Category>(`/api/categories/${slug}`),
    retry: false,
    throwOnError: true,
  });
}

import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { getJson, postJson, putJson } from "../../api/client";
import type { components } from "../../api/schema";

type Schemas = components["schemas"];
export type Listing = Schemas["ListingView"];
export type OwnListing = Schemas["OwnListingView"];
export type ListingSettings = Schemas["ListingUpdate"];
export type PricingModel = Schemas["PricingModel"];
export type SortOrder = Schemas["SortOrder"];
export type Quote = Schemas["QuoteView"];
type QuoteRequest = Schemas["QuoteRequest"];

/** Search filters as the API names them; empty ones are left out. */
export interface SearchFilters {
  q?: string;
  category?: string;
  city?: string;
  min_price_paise?: number;
  max_price_paise?: number;
  pricing_model?: PricingModel;
  provider_id?: number;
  sort?: SortOrder;
  page?: number;
}

const LISTINGS_KEY = ["listings"];
const SERVICES_PATH = "/api/services";

export function useSearch(filters: SearchFilters) {
  return useQuery({
    queryKey: [...LISTINGS_KEY, "search", filters],
    queryFn: () =>
      getJson<Schemas["SearchResults"]>(SERVICES_PATH + queryString(filters)),
    // Keeps showing the old results while new ones load, so the page does not jump.
    placeholderData: keepPreviousData,
  });
}

/** A listing customers can see; anything else is thrown to the error page. */
export function useListing(listingId: string) {
  return useQuery({
    queryKey: [...LISTINGS_KEY, "one", listingId],
    queryFn: () => getJson<Listing>(`${SERVICES_PATH}/${listingId}`),
    retry: false,
    throwOnError: true,
  });
}

export function useOwnListings() {
  return useQuery({
    queryKey: [...LISTINGS_KEY, "mine"],
    queryFn: () => getJson<OwnListing[]>(`${SERVICES_PATH}/mine`),
  });
}

/** The server's price breakdown for a booking; nothing is asked until `request` is set. */
export function useQuote(request: QuoteRequest | null) {
  return useQuery({
    queryKey: ["quote", request],
    queryFn: () => postJson<Quote>("/api/bookings/quote", request),
    enabled: request !== null,
    // Keeps showing the last price while a new one loads, so the panel does not flicker.
    placeholderData: keepPreviousData,
    retry: false,
  });
}

/** Creates a listing, or updates the one with this ID. */
export function useSaveListing(listingId?: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (settings: ListingSettings) =>
      listingId
        ? putJson<OwnListing>(`${SERVICES_PATH}/${listingId}`, settings)
        : postJson<OwnListing>(SERVICES_PATH, settings),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: LISTINGS_KEY }),
  });
}

/** Everything a provider can change about a listing, as it is now. */
export function settingsOf(listing: OwnListing): ListingSettings {
  return {
    category_id: listing.category.id,
    title: listing.title,
    description: listing.description,
    pricing_model: listing.pricing_model,
    price_paise: listing.price_paise,
    min_units: listing.min_units,
    max_units: listing.max_units,
    duration_minutes: listing.duration_minutes,
    city: listing.city,
    is_active: listing.is_active,
  };
}

function queryString(filters: SearchFilters): string {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(filters)) {
    if (value !== undefined && value !== "") params.set(name, String(value));
  }
  const text = params.toString();
  return text ? `?${text}` : "";
}

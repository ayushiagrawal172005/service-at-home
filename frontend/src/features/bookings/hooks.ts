import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getJson, postJson, putJson } from "../../api/client";
import type { components } from "../../api/schema";

type Schemas = components["schemas"];
export type Booking = Schemas["BookingView"];
export type BookingStatus = Schemas["BookingStatus"];
export type BookingAction = Schemas["Action"];
/** Who someone is to a booking: its customer, its provider or an admin. */
export type Party = Schemas["Party"];
/** Bookings you made, or bookings customers made with you. */
export type Side = Schemas["Side"];

const BOOKINGS_KEY = ["bookings"];
const BOOKINGS_PATH = "/api/bookings";

export function useBookings(side: Side) {
  return useQuery({
    queryKey: [...BOOKINGS_KEY, "list", side],
    queryFn: () => getJson<Booking[]>(`${BOOKINGS_PATH}?as=${side}`),
  });
}

/** One booking you are part of; anything else is thrown to the error page. */
export function useBooking(bookingId: string) {
  return useQuery({
    queryKey: [...BOOKINGS_KEY, "one", bookingId],
    queryFn: () => getJson<Booking>(`${BOOKINGS_PATH}/${bookingId}`),
    retry: false,
    throwOnError: true,
  });
}

export function useRequestBooking() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (request: Schemas["BookingRequest"]) =>
      postJson<Booking>(BOOKINGS_PATH, request),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: BOOKINGS_KEY }),
  });
}

export function useMoveBooking(bookingId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      action,
      reason,
    }: {
      action: BookingAction;
      reason: string;
    }) =>
      putJson<Booking>(`${BOOKINGS_PATH}/${bookingId}/${action}`, { reason }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: BOOKINGS_KEY }),
  });
}

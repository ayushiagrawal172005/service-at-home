import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { deleteJson, getJson, postJson, putJson } from "../../api/client";
import type { components } from "../../api/schema";

type Schemas = components["schemas"];
export type OwnAvailability = Schemas["OwnAvailabilityView"];
export type WorkingHours = Schemas["WorkingHoursEntry"];

/** In the API's order: weekday 0 is Monday. */
export const WEEKDAYS = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
];

const OWN_KEY = ["own-availability"];
const OWN_PATH = "/api/providers/availability";

export function useOwnAvailability() {
  return useQuery({
    queryKey: OWN_KEY,
    queryFn: () => getJson<OwnAvailability>(OWN_PATH),
  });
}

/** Replaces the whole week and the booking policy. */
export function useSaveAvailability() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (update: Schemas["AvailabilityUpdate"]) =>
      putJson<OwnAvailability>(OWN_PATH, update),
    onSuccess: (saved) => queryClient.setQueryData(OWN_KEY, saved),
  });
}

export function useBlockTime() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (block: Schemas["BlockRequest"]) =>
      postJson(`${OWN_PATH}/blocks`, block),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: OWN_KEY }),
  });
}

export function useUnblockTime() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (blockId: number) =>
      deleteJson(`${OWN_PATH}/blocks/${blockId}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: OWN_KEY }),
  });
}

export function usePublicAvailability(providerId: number) {
  return useQuery({
    queryKey: ["availability", providerId],
    queryFn: () =>
      getJson<Schemas["AvailabilityView"]>(
        `/api/providers/${providerId}/availability`,
      ),
  });
}

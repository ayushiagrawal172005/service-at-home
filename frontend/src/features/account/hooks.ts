import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { deleteJson, getJson, postJson, putJson } from "../../api/client";
import type { components } from "../../api/schema";
import { CURRENT_USER_KEY, type User } from "../auth/hooks";

type Schemas = components["schemas"];
export type Address = Schemas["AddressView"];

const ADDRESSES_KEY = ["addresses"];
const ADDRESSES_PATH = "/api/users/addresses";

export function useUpdateProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: Schemas["ProfileUpdate"]) =>
      putJson<User>("/api/users/profile", body),
    onSuccess: (user) => queryClient.setQueryData(CURRENT_USER_KEY, user),
  });
}

export function useAddresses() {
  return useQuery({
    queryKey: ADDRESSES_KEY,
    queryFn: () => getJson<Address[]>(ADDRESSES_PATH),
  });
}

export function useAddAddress() {
  return useAddressChange((body: Schemas["AddressRequest"]) =>
    postJson<Address>(ADDRESSES_PATH, body),
  );
}

export function useRemoveAddress() {
  return useAddressChange((addressId: number) =>
    deleteJson(`${ADDRESSES_PATH}/${addressId}`),
  );
}

function useAddressChange<Input, Output>(
  change: (input: Input) => Promise<Output>,
) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: change,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ADDRESSES_KEY }),
  });
}

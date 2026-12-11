import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError, getJson, postJson } from "../../api/client";
import type { components } from "../../api/schema";

type Schemas = components["schemas"];
export type User = Schemas["UserView"];

export const CURRENT_USER_KEY = ["current-user"];

/** The logged-in user, or null when nobody is logged in. */
export function useCurrentUser() {
  return useQuery({
    queryKey: CURRENT_USER_KEY,
    queryFn: fetchCurrentUser,
    retry: false,
    staleTime: 60_000,
  });
}

async function fetchCurrentUser(): Promise<User | null> {
  try {
    return await getJson<User>("/api/auth/me");
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

export function useSignUp() {
  return useSessionStart<Schemas["SignUpRequest"]>("/api/auth/register");
}

export function useLogIn() {
  return useSessionStart<Schemas["LoginRequest"]>("/api/auth/login");
}

function useSessionStart<Body>(path: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: Body) => postJson<User>(path, body),
    onSuccess: (user) => queryClient.setQueryData(CURRENT_USER_KEY, user),
  });
}

export function useLogOut() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => postJson<void>("/api/auth/logout"),
    // Even if the session had already ended, the user is logged out now.
    onSettled: () => queryClient.setQueryData(CURRENT_USER_KEY, null),
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (body: Schemas["ChangePasswordRequest"]) =>
      postJson<void>("/api/auth/change-password", body),
  });
}

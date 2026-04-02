import { useQuery } from "@tanstack/react-query";
import { api, writeCsrfToken } from "./api";
import type { User } from "./api";

export const useAuth = () => {
  return useQuery({
    queryKey: ["me"],
    queryFn: async () => {
      try {
        return await api<User>("/auth/me");
      } catch {
        return null;
      }
    },
    retry: false,
  });
};

type PasswordLoginResponse = {
  redirect: string;
  csrf: string;
};

export async function loginWithPassword(email: string, password: string): Promise<string> {
  const response = await api<PasswordLoginResponse>(
    "/auth/login/password",
    { body: JSON.stringify({ email, password }) },
    "POST",
  );
  if (response.csrf) {
    writeCsrfToken(response.csrf);
  }
  return response.redirect || "/";
}

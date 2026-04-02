import { useAuth } from "../../lib/auth";

/**
 * Enables protected resource queries only when the session has been revalidated.
 * This prevents firing /api/v1 requests with stale auth state.
 */
export function useProtectedQueryEnabled(enabled = true): boolean {
  const { data: user, isLoading } = useAuth();
  return enabled && !isLoading && Boolean(user);
}

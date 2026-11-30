"use client";

/**
 * AuthGuard — Route protection component.
 *
 * Wraps pages that require authentication.
 * If the user has no token in localStorage, they are redirected to /login.
 * If the token exists but the user data is still loading, shows a brief loading state.
 */

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { getAuthToken } from "@/lib/auth";
import { useAuth } from "@/hooks/useAuth";

interface AuthGuardProps {
  children: React.ReactNode;
  /** Optional loading component to show while checking auth. */
  loadingFallback?: React.ReactNode;
}

export default function AuthGuard({
  children,
  loadingFallback,
}: AuthGuardProps) {
  const router = useRouter();
  const { loading } = useAuth();
  const [authChecked, setAuthChecked] = useState(false);
  const [hasToken, setHasToken] = useState(false);

  useEffect(() => {
    const token = Boolean(getAuthToken());
    setHasToken(token);
    setAuthChecked(true);

    if (!token) {
      const currentPath = window.location.pathname + window.location.search;
      const redirect = encodeURIComponent(currentPath);
      router.replace(`/login?redirect=${redirect}`);
    }
  }, [router]);

  // Keep the server render and the first browser render identical. Browser-only
  // sessionStorage is checked after mount, then protected content can render.
  if (!authChecked || (hasToken && loading)) {
    return (
      loadingFallback ?? (
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="flex flex-col items-center gap-3">
            <div className="h-8 w-8 animate-spin rounded-full border-4 border-[#0069ff] border-t-transparent" />
            <p className="text-sm text-gray-500">Verifying session...</p>
          </div>
        </div>
      )
    );
  }

  // A redirect is underway when there is no session token.
  if (!hasToken) return null;

  return <>{children}</>;
}
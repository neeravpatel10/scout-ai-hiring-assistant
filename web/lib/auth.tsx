"use client";
import { createContext, useContext, type ReactNode } from "react";
import { ErrorBox, Loading } from "@/components/common";
import { api } from "./api";
import type { User } from "./types";
import { useApi } from "./use-api";

/** What a hiring manager may NOT do is enforced by the API (403); the UI only hides or disables those controls. */
export const MANAGER_STAGES = ["new", "screened", "shortlisted", "interview"];
export const ROLE_LABEL: Record<string, string> = { recruiter: "Recruiter", hiring_manager: "Hiring manager" };
export const RECRUITER_ONLY = "Recruiter only";

const AuthContext = createContext<User | null>(null);

/** The signed-in user. Pages render only once /api/auth/me answers; a 401 goes to /login (lib/api.ts). */
export function AuthProvider({ children }: { children: ReactNode }) {
  const me = useApi("me", api.me);
  if (!me.data) {
    return (
      <div className="mx-auto max-w-3xl p-8">
        {me.error ? <ErrorBox error={me.error} onRetry={me.reload} /> : <Loading what="Checking your sign-in" />}
      </div>
    );
  }
  return <AuthContext.Provider value={me.data}>{children}</AuthContext.Provider>;
}

export function useUser(): User | null {
  return useContext(AuthContext);
}

/** True for a recruiter, and outside the signed-in area (no user), so shared components keep working. */
export function useIsRecruiter(): boolean {
  const user = useUser();
  return !user || user.role === "recruiter";
}

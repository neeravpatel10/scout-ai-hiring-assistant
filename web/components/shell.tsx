"use client";
import type { ReactNode } from "react";
import { usePathname } from "next/navigation";
import { AuthProvider } from "@/lib/auth";
import { Header } from "./header";
import { Sidebar } from "./sidebar";

/** The login page stands alone; every other page needs a signed-in user and gets the sidebar and the header. */
export function Shell({ children }: { children: ReactNode }) {
  if (usePathname() === "/login") return <>{children}</>;
  return (
    <AuthProvider>
      <div className="flex min-h-full w-full">
        <div className="shrink-0 border-r border-line bg-white">
          <Sidebar />
        </div>
        <div className="flex min-w-0 flex-1 flex-col">
          <Header />
          <main className="mx-auto w-full max-w-7xl flex-1 px-8 py-8">{children}</main>
        </div>
      </div>
    </AuthProvider>
  );
}

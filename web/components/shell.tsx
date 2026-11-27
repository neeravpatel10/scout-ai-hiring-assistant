"use client";
import type { ReactNode } from "react";
import { usePathname } from "next/navigation";
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar";
import { AuthProvider } from "@/lib/auth";
import { ArrivalToasts } from "./arrival-toasts";
import { CommandPalette } from "./command-palette";
import { Header } from "./header";
import { AppSidebar } from "./sidebar";

/** The login page stands alone; every other page needs a signed-in user and gets the sidebar, header and palette. */
export function Shell({ children }: { children: ReactNode }) {
  if (usePathname() === "/login") return <>{children}</>;
  return (
    <AuthProvider>
      <SidebarProvider>
        <AppSidebar />
        <SidebarInset className="min-w-0 bg-background">
          <Header />
          {/* SidebarInset is the <main>; this is its content column */}
          <div className="mx-auto w-full max-w-[1400px] flex-1 px-8 py-8">{children}</div>
        </SidebarInset>
        <CommandPalette />
        <ArrivalToasts />
      </SidebarProvider>
    </AuthProvider>
  );
}

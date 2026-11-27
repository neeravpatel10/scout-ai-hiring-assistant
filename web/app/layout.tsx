import { Suspense } from "react";
import type { Metadata } from "next";
import "@fontsource-variable/inter"; // self-hosted (OFL): builds and runs offline, no Google Fonts call
import "@fontsource-variable/plus-jakarta-sans";
import { Providers } from "@/components/providers";
import { Shell } from "@/components/shell";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Scout · hiring assistant", template: "%s · Scout" },
  description: "An AI hiring assistant that shows its evidence: code ranks, the model scores, a person approves every email.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // next-themes sets the theme class on <html> before React hydrates
    <html lang="en" className="h-full antialiased" suppressHydrationWarning>
      <body className="min-h-full">
        <Providers>
          {/* the path is runtime data under Cache Components: the shell picks login vs app after prerendering */}
          <Suspense fallback={null}>
            <Shell>{children}</Shell>
          </Suspense>
        </Providers>
      </body>
    </html>
  );
}

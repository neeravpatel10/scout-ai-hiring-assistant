import { Suspense } from "react";
import type { Metadata } from "next";
import { Shell } from "@/components/shell";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Scout · hiring assistant", template: "%s · Scout" },
  description: "An AI hiring assistant that shows its evidence: code ranks, the model scores, a person approves every email.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="flex min-h-full">
        {/* the path is runtime data under Cache Components: the shell picks login vs app after prerendering */}
        <Suspense fallback={null}>
          <Shell>{children}</Shell>
        </Suspense>
      </body>
    </html>
  );
}

import type { Metadata } from "next";
import { Header } from "@/components/header";
import { Sidebar } from "@/components/sidebar";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Scout · hiring assistant", template: "%s · Scout" },
  description: "An AI hiring assistant that shows its evidence: code ranks, the model scores, a person approves every email.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="flex min-h-full">
        <div className="shrink-0 border-r border-line bg-white">
          <Sidebar />
        </div>
        <div className="flex min-w-0 flex-1 flex-col">
          <Header />
          <main className="mx-auto w-full max-w-7xl flex-1 px-8 py-8">{children}</main>
        </div>
      </body>
    </html>
  );
}

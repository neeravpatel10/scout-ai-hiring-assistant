"use client";
import { Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";

/** Light (the default, for a projector) or dark. The icon swaps by CSS, so the server and client render the same. */
export function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme();
  return (
    <button type="button" onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
      className="inline-flex size-9 items-center justify-center rounded-lg border border-input hover:bg-muted" aria-label="Toggle dark mode" title="Toggle dark mode">
      <Sun size={18} className="dark:hidden" aria-hidden />
      <Moon size={18} className="hidden dark:block" aria-hidden />
    </button>
  );
}

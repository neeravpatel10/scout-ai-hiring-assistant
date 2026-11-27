"use client";
import { Moon, Sun } from "@/components/icons";
import { useTheme } from "next-themes";

/** Light (the default, for a projector) or dark. The icon swaps by CSS, so the server and client render the same. */
export function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme();
  return (
    <button type="button" onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
      className="grid size-9 shrink-0 place-items-center rounded-lg text-muted-foreground hover:bg-subtle hover:text-foreground"
      aria-label="Toggle dark mode" title="Toggle dark mode">
      <Sun size={20} className="dark:hidden" />
      <Moon size={20} className="hidden dark:block" />
    </button>
  );
}

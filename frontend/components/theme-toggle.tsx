"use client";

import { useLayoutEffect, useSyncExternalStore } from "react";
import { Moon, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";
import { applyTheme } from "@/lib/theme";

// Follows the class on <html>, which the <head> script set before paint.
function subscribe(onChange: () => void) {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributeFilter: ["class"] });
  return () => observer.disconnect();
}
const isDark = () => document.documentElement.classList.contains("dark");

export function ThemeToggle() {
  const dark = useSyncExternalStore(subscribe, isDark, () => false);
  // React's dev remount resets <html> classes; put the theme back. A no-op in production.
  useLayoutEffect(applyTheme, []);

  function toggle() {
    const next = dark ? "light" : "dark";
    document.documentElement.classList.toggle("dark", !dark);
    try {
      localStorage.setItem("theme", next);
    } catch {}
  }

  return (
    <Button variant="ghost" size="icon" onClick={toggle} aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}>
      {dark ? <Sun /> : <Moon />}
    </Button>
  );
}

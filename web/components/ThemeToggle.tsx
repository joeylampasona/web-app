"use client";

import { useEffect, useState } from "react";
import { apply, readChoice, resolve, setChoice, subscribe, type Theme } from "@/lib/theme";
import { NavIcon } from "./NavIcon";

/**
 * The masthead's edition switch: Day or Night.
 *
 * Two labelled halves rather than one icon that flips. The old button showed
 * a sun in dark mode and a moon in light — the thing you would get, not the
 * thing you had — which half its readers took the other way round. The
 * stored choice, the resolution of "system" and the persistence all live in
 * lib/theme, so this and the settings page cannot drift apart.
 */
export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme | null>(null);

  useEffect(() => {
    const sync = () => {
      const next = resolve(readChoice());
      setTheme(next);
      apply(next);
    };
    sync();
    return subscribe(sync);
  }, []);

  // Pressing a half always picks a side; "follow the device" lives in settings.
  return (
    <span className="edition" role="group" aria-label="Edition">
      <button type="button" aria-pressed={theme === "light"} onClick={() => setChoice("light")}>
        <NavIcon name="sun" size={13} />Day
      </button>
      <button type="button" aria-pressed={theme === "dark"} onClick={() => setChoice("dark")}>
        <NavIcon name="moon" size={13} />Night
      </button>
    </span>
  );
}

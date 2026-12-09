// The stored choice wins; with none, follow the system setting. Storage can
// throw (private windows), so that falls back to the system setting too.
// Self-contained: it is also inlined as a <head> script that runs before paint.
export function applyTheme() {
  let stored = null;
  try {
    stored = localStorage.getItem("theme");
  } catch {}
  const dark = stored ? stored === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.classList.toggle("dark", dark);
}

export const themeScript = `(${applyTheme.toString()})()`;

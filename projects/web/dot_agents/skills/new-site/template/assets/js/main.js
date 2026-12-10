// Theme switch. The early script in <head> (_partials/theme-script.html) applies a stored choice
// before first paint; this module reveals the switch, keeps aria-checked in step and stores a choice
// only on click, so the system's scheme is never pinned on load. Both share the localStorage key
// "theme" and the values "light" and "dark": change them together.
const STORAGE_KEY = "theme";
const root = document.documentElement;
const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");
const colorScheme = document.querySelector('meta[name="color-scheme"]');
const toggles = document.querySelectorAll(".theme-switch");

function currentTheme() {
  if (root.classList.contains("dark")) return "dark";
  if (root.classList.contains("light")) return "light";
  return darkQuery.matches ? "dark" : "light";
}

function syncToggles(theme) {
  for (const toggle of toggles) {
    toggle.setAttribute("aria-checked", String(theme === "dark"));
  }
}

function applyTheme(theme) {
  root.classList.toggle("dark", theme === "dark");
  root.classList.toggle("light", theme === "light");
  if (colorScheme) colorScheme.content = theme;
  syncToggles(theme);
  try {
    localStorage.setItem(STORAGE_KEY, theme);
  } catch {
    // Storage blocked: the choice lasts for this page only.
  }
}

syncToggles(currentTheme());

darkQuery.addEventListener("change", () => {
  if (!root.classList.contains("dark") && !root.classList.contains("light")) {
    syncToggles(currentTheme());
  }
});

for (const toggle of toggles) {
  toggle.addEventListener("click", () => {
    applyTheme(currentTheme() === "dark" ? "light" : "dark");
  });
  toggle.hidden = false;
}

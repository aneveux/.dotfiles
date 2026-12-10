// Theme switch: Latte by day, Mocha by night. js/theme-init.js, inline in <head>, applies a stored
// choice before first paint; this module reveals the switches, keeps aria-checked in step and stores
// a choice on click only, so the system's scheme is never pinned on load. Both files share the key
// and the values "latte" and "mocha": change them together.
//
// Two states (the system's, and its opposite): a click that lands back on the system's theme removes
// the stored value, so the page follows the system again. A stored value is never dropped later,
// even when the system comes to match it.
//
// Where same-document view transitions exist, the new theme grows from the switch as a circle over
// the old one, and the switch's icon spins (css/components/theme-switch.css). Without view
// transitions, or under reduced motion, the theme changes at once.
const STORAGE_KEY = "antoine-design:theme";
const SCHEMES = { latte: "light", mocha: "dark" };
const REVEAL_ATTRIBUTE = "data-theme-reveal";
const root = document.documentElement;
const colorScheme = document.querySelector('meta[name="color-scheme"]');
const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const switches = document.querySelectorAll(".theme-switch");

function isTheme(value) {
  return Object.hasOwn(SCHEMES, value);
}

function systemTheme() {
  return darkQuery.matches ? "mocha" : "latte";
}

function renderedTheme() {
  return isTheme(root.dataset.theme) ? root.dataset.theme : systemTheme();
}

function syncSwitches() {
  const checked = String(renderedTheme() === "mocha");
  for (const control of switches) {
    control.setAttribute("aria-checked", checked);
  }
}

function pin(theme) {
  if (theme) {
    root.dataset.theme = theme;
  } else {
    delete root.dataset.theme;
  }
  if (colorScheme) {
    colorScheme.content = theme ? SCHEMES[theme] : "light dark";
  }
  syncSwitches();
}

function store(theme) {
  try {
    if (theme) {
      localStorage.setItem(STORAGE_KEY, theme);
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  } catch {
    // Storage blocked: the choice lasts for this page only.
  }
}

function token(name) {
  return getComputedStyle(root).getPropertyValue(name).trim();
}

// MDN's circular reveal: the new snapshot is clipped to a circle that grows from the switch until it
// covers the farthest corner of the window.
function reveal(origin) {
  const radius = Math.hypot(
    Math.max(origin.x, window.innerWidth - origin.x),
    Math.max(origin.y, window.innerHeight - origin.y),
  );
  const at = `at ${origin.x}px ${origin.y}px`;
  return root.animate(
    { clipPath: [`circle(0 ${at})`, `circle(${radius}px ${at})`] },
    {
      duration: Number.parseFloat(token("--duration-reveal")),
      easing: token("--ease-in-out"),
      pseudoElement: "::view-transition-new(root)",
    },
  );
}

function switchTheme(update, origin) {
  if (typeof document.startViewTransition !== "function" || reducedMotion.matches) {
    update();
    return;
  }
  root.setAttribute(REVEAL_ATTRIBUTE, "");
  const transition = document.startViewTransition(update);
  transition.ready.then(() => reveal(origin)).catch(() => {});
  transition.finished.finally(() => root.removeAttribute(REVEAL_ATTRIBUTE));
}

function toggle(event) {
  const target = renderedTheme() === "mocha" ? "latte" : "mocha";
  const override = target === systemTheme() ? null : target;
  const control = event.currentTarget;
  const box = control.getBoundingClientRect();
  control.classList.add("theme-switch--spin");
  store(override);
  switchTheme(() => pin(override), { x: box.left + box.width / 2, y: box.top + box.height / 2 });
}

darkQuery.addEventListener("change", syncSwitches);

window.addEventListener("storage", (event) => {
  if (event.key === STORAGE_KEY) {
    pin(isTheme(event.newValue) ? event.newValue : null);
  }
});

for (const control of switches) {
  control.addEventListener("click", toggle);
  control.addEventListener("animationend", () => control.classList.remove("theme-switch--spin"));
  control.hidden = false;
}
syncSwitches();

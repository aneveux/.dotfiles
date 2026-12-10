// Preview only, never copied into a site: "Simulate load" shows the glider loader while it is
// pressed, as a page would while something loads.
const trigger = document.querySelector("#simulate-load");
const loader = document.querySelector("#loader");

trigger?.addEventListener("click", () => {
  const loading = trigger.getAttribute("aria-pressed") !== "true";
  trigger.setAttribute("aria-pressed", String(loading));
  if (loader) {
    loader.hidden = !loading;
  }
});

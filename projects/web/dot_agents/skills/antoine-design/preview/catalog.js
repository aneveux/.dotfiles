// Preview only, never copied into a site: "Simulate load" shows the glider loader while it is
// pressed, as a page would while something loads: the glider shows, and the loading text goes into
// the live region, which stays in the page.
const trigger = document.querySelector("#simulate-load");
const loader = document.querySelector("#loader");
const glider = loader?.querySelector(".glider-loader__glider");
const label = loader?.querySelector(".glider-loader__label");

trigger?.addEventListener("click", () => {
  const loading = trigger.getAttribute("aria-pressed") !== "true";
  trigger.setAttribute("aria-pressed", String(loading));
  if (glider && label) {
    glider.hidden = !loading;
    label.textContent = loading ? "Loading" : "";
  }
});

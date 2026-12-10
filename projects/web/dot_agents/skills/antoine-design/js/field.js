// Fields (.field__input): aria-invalid and the error's place in the accessible description follow
// the field's native validity, as :user-invalid shows it (css/components/field.css). The markup names
// the error by its id in data-error, never in aria-describedby: text that aria-describedby references
// is read even while hidden, so the script lists it there only while the field is invalid, and
// without script nothing describes a valid field with its error. A field the server marks
// aria-invalid="true", its error already in aria-describedby, keeps that state until the visitor
// edits it. An error that appears as the visitor leaves or changes a field is announced by one polite
// live region for the page, a moment later, so it doesn't talk over the next field; after a failed
// submit, focus on the first invalid field reads its error instead.
const FIELD = ".field__input";
// Long enough for a screen reader to name the field that takes focus next.
const ANNOUNCE_DELAY_MS = 500;
const serverErrors = new WeakSet();
const edited = new WeakSet();
const announced = new WeakSet();
const fields = document.querySelectorAll(FIELD);
let region = null;
let announceTimer = 0;
let announcedField = null;

function isField(target) {
  return target instanceof Element && target.matches(FIELD);
}

function linkError(field, shown) {
  const id = field.dataset.error;
  if (!id) {
    return;
  }
  const ids = (field.getAttribute("aria-describedby") ?? "")
    .split(/\s+/)
    .filter((token) => token && token !== id);
  if (shown) {
    ids.push(id);
  }
  if (ids.length) {
    field.setAttribute("aria-describedby", ids.join(" "));
  } else {
    field.removeAttribute("aria-describedby");
  }
}

// Text as a screen reader reads it: what aria-hidden hides is left out.
function spoken(node) {
  const copy = node.cloneNode(true);
  for (const hidden of copy.querySelectorAll('[aria-hidden="true"]')) {
    hidden.remove();
  }
  return copy.textContent.replace(/\s+/g, " ").trim();
}

function announce(field) {
  const error = field.dataset.error ? document.getElementById(field.dataset.error) : null;
  if (!region || !error) {
    return;
  }
  const label = field.labels?.[0];
  const text = `${label ? `${spoken(label)}: ` : ""}${spoken(error)}`;
  window.clearTimeout(announceTimer);
  region.textContent = "";
  announcedField = field;
  announceTimer = window.setTimeout(() => {
    region.textContent = text;
  }, ANNOUNCE_DELAY_MS);
}

function isInvalid(field) {
  if (serverErrors.has(field)) {
    return true;
  }
  return field.matches(":user-invalid") || (edited.has(field) && !field.validity.valid);
}

function sync(field, speak = false) {
  const invalid = isInvalid(field);
  field.setAttribute("aria-invalid", String(invalid));
  linkError(field, invalid);
  if (invalid) {
    if (speak && !announced.has(field)) {
      announced.add(field);
      announce(field);
    }
    return;
  }
  announced.delete(field);
  if (announcedField === field) {
    window.clearTimeout(announceTimer);
    region.textContent = "";
    announcedField = null;
  }
}

if ([...fields].some((field) => field.dataset.error)) {
  region = document.createElement("div");
  region.className = "visually-hidden";
  region.setAttribute("aria-live", "polite");
  document.body.append(region);
}

for (const field of fields) {
  if (field.getAttribute("aria-invalid") === "true") {
    serverErrors.add(field);
    announced.add(field);
  }
  sync(field);
}

// blur and invalid don't bubble: listen in the capture phase.
document.addEventListener("blur", (event) => isField(event.target) && sync(event.target, true), true);
document.addEventListener("change", (event) => isField(event.target) && sync(event.target, true), true);
document.addEventListener("input", (event) => {
  if (!isField(event.target)) {
    return;
  }
  // A server's error holds until the visitor edits the field; from then on its native validity
  // decides, at once rather than on leaving the field.
  if (serverErrors.delete(event.target)) {
    edited.add(event.target);
  }
  sync(event.target);
});
document.addEventListener(
  "invalid",
  (event) => {
    if (isField(event.target)) {
      announced.add(event.target);
      sync(event.target);
    }
  },
  true,
);
// A reset clears :user-invalid after its event: sync once it has.
document.addEventListener(
  "reset",
  (event) => {
    window.setTimeout(() => {
      for (const field of event.target.querySelectorAll(FIELD)) {
        sync(field);
      }
    });
  },
  true,
);

const errorSummary = document.querySelector("[data-form-errors]");
if (errorSummary) {
  window.addEventListener("load", () => requestAnimationFrame(() => errorSummary.focus()), { once: true });
}

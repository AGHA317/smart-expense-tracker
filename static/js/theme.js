/* Theme toggle: persists choice in localStorage and applies on load. */
(function () {
  const KEY = "set-theme";
  const root = document.documentElement;

  function apply(theme) {
    root.setAttribute("data-theme", theme);
    document.querySelectorAll("[data-theme-icon]").forEach(el => {
      el.textContent = theme === "dark" ? "☀️" : "🌙";
    });
    document.querySelectorAll("[data-theme-label]").forEach(el => {
      el.textContent = theme === "dark" ? "Light mode" : "Dark mode";
    });
  }

  // Restore on load
  const stored = localStorage.getItem(KEY);
  const prefersDark = window.matchMedia &&
    window.matchMedia("(prefers-color-scheme: dark)").matches;
  apply(stored || (prefersDark ? "dark" : "light"));

  window.toggleTheme = function () {
    const current = root.getAttribute("data-theme") || "light";
    const next = current === "dark" ? "light" : "dark";
    apply(next);
    localStorage.setItem(KEY, next);
    // Notify charts to re-render with new colors
    document.dispatchEvent(new CustomEvent("themechange", { detail: next }));
  };
})();

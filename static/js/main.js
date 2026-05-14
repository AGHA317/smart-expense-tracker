/* Sidebar drawer + minor UX glue. */
(function () {
  const sidebar = document.querySelector(".sidebar");
  const toggle  = document.querySelector(".sidebar-toggle");
  const scrim   = document.querySelector(".scrim");

  function open()  { sidebar?.classList.add("open"); scrim?.classList.add("show"); }
  function close() { sidebar?.classList.remove("open"); scrim?.classList.remove("show"); }

  toggle?.addEventListener("click", () => sidebar.classList.contains("open") ? close() : open());
  scrim?.addEventListener("click", close);
  sidebar?.querySelectorAll(".nav-item").forEach(a => a.addEventListener("click", close));

  // Auto-dismiss flash messages after 4s
  setTimeout(() => {
    document.querySelectorAll(".flash").forEach(f => {
      f.style.transition = "opacity 0.4s ease, transform 0.4s ease";
      f.style.opacity = "0";
      f.style.transform = "translateX(20px)";
      setTimeout(() => f.remove(), 400);
    });
  }, 4000);

  // Confirm destructive form actions
  document.querySelectorAll("form[data-confirm]").forEach(form => {
    form.addEventListener("submit", e => {
      const msg = form.dataset.confirm || "Are you sure?";
      if (!confirm(msg)) e.preventDefault();
    });
  });
})();

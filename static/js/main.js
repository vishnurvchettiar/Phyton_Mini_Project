/**
 * Interactive UI controller:
 * - Collapsible sidebar (goes inside on click, expands on click, persists state)
 * - Animated KPI count-up & telemetry progress bars (respects reduced motion)
 * - Live table search, season filter pills, and dismissible flash toasts
 */
document.addEventListener("DOMContentLoaded", () => {
  const body = document.body;
  const toggleButtons = document.querySelectorAll("[data-sidebar-toggle]");
  const backdrop = document.getElementById("sidebar-backdrop");
  const STORAGE_KEY = "smartAgri.sidebarCollapsed";
  const isMobile = () => window.matchMedia("(max-width: 960px)").matches;
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function syncToggleAria() {
    const expanded = isMobile()
      ? body.classList.contains("sidebar-open")
      : !body.classList.contains("sidebar-collapsed");
    toggleButtons.forEach((btn) => {
      btn.setAttribute("aria-expanded", String(expanded));
      const label = btn.querySelector("[data-toggle-label]");
      if (label) {
        label.textContent = expanded ? "Hide Panel" : "Show Panel";
      }
    });
  }

  if (!isMobile() && localStorage.getItem(STORAGE_KEY) === "true") {
    body.classList.add("sidebar-collapsed");
  }
  syncToggleAria();

  function toggleSidebar() {
    if (isMobile()) {
      body.classList.toggle("sidebar-open");
    } else {
      const collapsed = body.classList.toggle("sidebar-collapsed");
      localStorage.setItem(STORAGE_KEY, String(collapsed));
    }
    syncToggleAria();
  }

  toggleButtons.forEach((btn) => btn.addEventListener("click", toggleSidebar));

  if (backdrop) {
    backdrop.addEventListener("click", () => {
      body.classList.remove("sidebar-open");
      syncToggleAria();
    });
  }

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && body.classList.contains("sidebar-open")) {
      body.classList.remove("sidebar-open");
      syncToggleAria();
    }
  });

  window.addEventListener("resize", () => {
    if (!isMobile()) {
      body.classList.remove("sidebar-open");
    }
    syncToggleAria();
  });

  // Animated KPI count-up
  document.querySelectorAll("[data-count]").forEach((el) => {
    const raw = Number(el.getAttribute("data-count"));
    if (Number.isNaN(raw)) return;
    const suffix = el.getAttribute("data-suffix") || "";
    const decimals = Number(el.getAttribute("data-decimals") || "0");
    if (prefersReducedMotion) {
      el.textContent =
        raw.toLocaleString(undefined, {
          minimumFractionDigits: decimals,
          maximumFractionDigits: decimals,
        }) + suffix;
      return;
    }

    const duration = 680;
    const start = performance.now();
    function step(now) {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const val = raw * eased;
      el.textContent =
        val.toLocaleString(undefined, {
          minimumFractionDigits: decimals,
          maximumFractionDigits: decimals,
        }) + suffix;
      if (progress < 1) {
        requestAnimationFrame(step);
      }
    }
    requestAnimationFrame(step);
  });

  // Animated horizontal telemetry bars
  requestAnimationFrame(() => {
    document.querySelectorAll("[data-bar-width]").forEach((bar) => {
      bar.style.width = bar.getAttribute("data-bar-width");
    });
  });

  // Table search filtering with live match count
  document.querySelectorAll("[data-table-filter]").forEach((input) => {
    const targetId = input.getAttribute("data-table-filter");
    const table = document.getElementById(targetId);
    if (!table) return;
    const counter = document.querySelector(`[data-filter-count="${targetId}"]`);

    const applyFilter = () => {
      const term = input.value.trim().toLowerCase();
      const rows = table.querySelectorAll("tbody tr");
      let visible = 0;
      rows.forEach((row) => {
        const text = row.textContent.toLowerCase();
        const show = text.includes(term);
        row.style.display = show ? "" : "none";
        if (show) visible += 1;
      });
      if (counter) {
        counter.textContent = `${visible} of ${rows.length} shown`;
      }
    };

    input.addEventListener("input", applyFilter);
    applyFilter();
  });

  // Season/category pill filters
  document.querySelectorAll("[data-pill-group]").forEach((group) => {
    const targetId = group.getAttribute("data-pill-group");
    const table = document.getElementById(targetId);
    if (!table) return;

    group.querySelectorAll("[data-pill-value]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const value = btn.getAttribute("data-pill-value");
        group.querySelectorAll("[data-pill-value]").forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");

        table.querySelectorAll("tbody tr").forEach((row) => {
          const rowCat = row.getAttribute("data-filter-value") || "";
          row.style.display = value === "All" || rowCat === value ? "" : "none";
        });
      });
    });
  });

  // Dismissible flash messages
  document.querySelectorAll(".flash [data-flash-close]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const flash = btn.closest(".flash");
      if (flash) flash.remove();
    });
  });

  // Submit button visual feedback
  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("submit", () => {
      const submitBtn = form.querySelector('button[type="submit"]');
      if (submitBtn && !submitBtn.disabled) {
        submitBtn.dataset.originalText = submitBtn.textContent;
        submitBtn.textContent = "Processing...";
        submitBtn.style.opacity = "0.8";
      }
    });
  });
});

/**
 * Lightweight client-side table search filter and regex form feedback helpers.
 */
document.addEventListener("DOMContentLoaded", () => {
  const filterInputs = document.querySelectorAll("[data-table-filter]");
  filterInputs.forEach((input) => {
    const targetId = input.getAttribute("data-table-filter");
    const table = document.getElementById(targetId);
    if (!table) return;

    input.addEventListener("input", () => {
      const term = input.value.trim().toLowerCase();
      const rows = table.querySelectorAll("tbody tr");
      rows.forEach((row) => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? "" : "none";
      });
    });
  });
});

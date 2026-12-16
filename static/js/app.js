document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("form[data-confirm]").forEach(form => {
    form.addEventListener("submit", event => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  const search = document.getElementById("tableSearch");
  const table = document.getElementById("complaintsTable");
  if (search && table) {
    search.addEventListener("input", () => {
      const term = search.value.toLowerCase();
      table.querySelectorAll("tbody tr").forEach(row => {
        row.hidden = !row.innerText.toLowerCase().includes(term);
      });
    });
  }
});

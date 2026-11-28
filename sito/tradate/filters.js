(function () {
  const list = document.getElementById("elenco-notizie");
  if (!list) return;
  const items = [...list.querySelectorAll("li")];
  const town = document.getElementById("filtro-comune");
  const category = document.getElementById("filtro-categoria");
  const search = document.getElementById("cerca-notizie");
  const towns = [...new Set(items.map(item => item.dataset.comune).filter(Boolean))].sort((a, b) => a.localeCompare(b, "it"));
  const categories = [...new Set(items.map(item => item.dataset.categoria).filter(Boolean))].sort((a, b) => a.localeCompare(b, "it"));
  towns.forEach(value => town.add(new Option(value, value)));
  categories.forEach(value => category.add(new Option(value, value)));

  function applyFilters() {
    const query = search.value.trim().toLocaleLowerCase("it");
    let count = 0;
    items.forEach(item => {
      const matches = (!query || item.innerText.toLocaleLowerCase("it").includes(query)) &&
        (!town.value || item.dataset.comune === town.value) &&
        (!category.value || item.dataset.categoria === category.value);
      item.hidden = !matches;
      if (matches) count++;
    });
    document.getElementById("risultati-news").textContent = `${count} ${count === 1 ? "notizia trovata" : "notizie trovate"}`;
    document.getElementById("nessun-risultato-news").hidden = count !== 0;
  }

  search.addEventListener("input", applyFilters);
  town.addEventListener("change", applyFilters);
  category.addEventListener("change", applyFilters);
  document.querySelectorAll("[data-quick-category]").forEach(link => link.addEventListener("click", () => {
    category.value = link.dataset.quickCategory;
    applyFilters();
  }));
  items.forEach(item => {
    if (!item.dataset.data) return;
    const time = document.createElement("time");
    time.dateTime = item.dataset.data;
    time.textContent = `Pubblicato il ${new Intl.DateTimeFormat("it-IT", { day: "numeric", month: "short", year: "numeric" }).format(new Date(`${item.dataset.data}T12:00:00`))}`;
    const meta = item.querySelector(".meta");
    if (meta && !meta.querySelector("time")) meta.insertBefore(time, meta.querySelector("a"));
  });
  applyFilters();
})();

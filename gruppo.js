(() => {
  "use strict";

  const byId = id => document.getElementById(id);
  const idPattern = /^[a-z0-9][a-z0-9-]{0,63}$/;
  const operationalStates = new Set(["active", "resolved", "archived"]);
  const validCoordinate = (value, min, max) => value !== "" && Number.isFinite(Number(value)) && Number(value) >= min && Number(value) <= max;

  function node(tag, text, className) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = String(text);
    if (className) el.className = className;
    return el;
  }

  function dateLabel(value) {
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? "Data non disponibile" : new Intl.DateTimeFormat("it-IT", {
      dateStyle: "medium", timeStyle: "short"
    }).format(date);
  }

  function validatedRows(data) {
    if (!data || !Array.isArray(data.reports) || !Array.isArray(data.municipalities) || !Array.isArray(data.categories)) return [];
    const municipalities = new Map(data.municipalities.filter(c => c && /^\d{6}$/.test(c.istat_code)).map(c => [c.istat_code, c]));
    const categories = new Map(data.categories.filter(c => c && idPattern.test(c.id)).map(c => [c.id, c]));
    return data.reports.filter(r => r && r.moderation_status === "approved"
      && operationalStates.has(r.operational_status) && idPattern.test(r.id)
      && typeof r.title === "string" && r.title.trim().length > 0 && r.title.length <= 120
      && typeof r.description === "string" && r.description.length <= 3000
      && municipalities.has(r.municipality_istat_code) && categories.has(r.category_id)
      && !Number.isNaN(new Date(r.created_at).getTime()))
      .map(r => ({...r, municipality: municipalities.get(r.municipality_istat_code), category: categories.get(r.category_id)}));
  }

  function setupFeed(data, rows) {
    const feed = byId("gruppo-feed");
    if (!feed) return;
    const town = byId("gruppo-comune");
    const category = byId("gruppo-categoria");
    const order = byId("gruppo-ordine");
    const status = byId("gruppo-esito");
    const empty = byId("gruppo-vuoto");
    for (const municipality of data.municipalities) {
      if (!municipality || !/^\d{6}$/.test(municipality.istat_code) || typeof municipality.name !== "string") continue;
      const option = node("option", municipality.name);
      option.value = municipality.istat_code;
      town.appendChild(option);
    }
    for (const item of data.categories) {
      if (!item || !idPattern.test(item.id) || typeof item.name !== "string") continue;
      const option = node("option", item.name);
      option.value = item.id;
      category.appendChild(option);
    }

    function render() {
      const selectedTown = town.value;
      const selectedCategory = category.value;
      const direction = order.value;
      const visible = rows.filter(r => (!selectedTown || r.municipality_istat_code === selectedTown)
        && (!selectedCategory || r.category_id === selectedCategory));
      visible.sort((a, b) => direction === "oldest"
        ? new Date(a.created_at) - new Date(b.created_at)
        : new Date(b.created_at) - new Date(a.created_at));
      feed.replaceChildren(...visible.map(reportCard));
      status.textContent = `${visible.length} ${visible.length === 1 ? "segnalazione di esempio" : "segnalazioni di esempio"}`;
      empty.hidden = visible.length !== 0;
    }

    town.addEventListener("change", render);
    category.addEventListener("change", render);
    order.addEventListener("change", render);
    render();
  }

  function operationalLabel(state) {
    return {active: "Attiva", resolved: "Risolta", archived: "Archiviata"}[state] || "Stato non disponibile";
  }

  function reportCard(report) {
    const card = node("article", undefined, `gruppo-card${report.important === true ? " gruppo-card-important" : ""}`);
    const meta = node("div", undefined, "gruppo-meta");
    if (report.important === true) meta.appendChild(node("span", "Importante", "gruppo-chip gruppo-chip-important"));
    meta.appendChild(node("span", report.category.name, "gruppo-chip"));
    meta.appendChild(node("span", report.municipality.name, "gruppo-chip"));
    const state = operationalLabel(report.operational_status);
    meta.appendChild(node("span", state, `gruppo-chip gruppo-stato-${report.operational_status}`));
    card.appendChild(meta);
    card.appendChild(node("h2", report.title));
    card.appendChild(node("p", report.description));
    const byline = node("div", undefined, "gruppo-meta");
    const time = node("time", dateLabel(report.created_at));
    time.dateTime = report.created_at;
    byline.appendChild(time);
    byline.appendChild(node("span", "Esempio anonimo"));
    card.appendChild(byline);
    const link = node("a", "Apri il dettaglio →", "gruppo-link-dettaglio");
    link.href = `gruppo-dettaglio.html?id=${encodeURIComponent(report.id)}`;
    card.appendChild(link);
    return card;
  }

  function setupDetail(rows) {
    const host = byId("gruppo-dettaglio");
    if (!host) return;
    const id = new URLSearchParams(window.location.search).get("id") || "";
    const report = idPattern.test(id) ? rows.find(r => r.id === id) : null;
    host.replaceChildren();
    if (!report) {
      host.appendChild(node("p", "Segnalazione non disponibile o non pubblica."));
      return;
    }
    const detail = node("article", undefined, "gruppo-dettaglio");
    const meta = node("div", undefined, "gruppo-meta");
    if (report.important === true) meta.appendChild(node("span", "Importante", "gruppo-chip gruppo-chip-important"));
    meta.appendChild(node("span", report.category.name, "gruppo-chip"));
    meta.appendChild(node("span", report.municipality.name, "gruppo-chip"));
    meta.appendChild(node("span", operationalLabel(report.operational_status), `gruppo-chip gruppo-stato-${report.operational_status}`));
    detail.appendChild(meta);
    detail.appendChild(node("h1", report.title));
    detail.appendChild(node("p", report.description, "gruppo-dettaglio-testo"));
    const time = node("time", `Segnalata il ${dateLabel(report.created_at)} · aggiornata il ${dateLabel(report.updated_at || report.created_at)}`);
    time.dateTime = report.created_at;
    detail.appendChild(time);
    detail.appendChild(node("p", "Autore: esempio anonimo", "fonte"));
    if (report.location && validCoordinate(String(report.location.latitude), -90, 90)
      && validCoordinate(String(report.location.longitude), -180, 180)) {
      detail.appendChild(node("p", `Posizione indicativa: ${Number(report.location.latitude).toFixed(5)}, ${Number(report.location.longitude).toFixed(5)}`, "fonte"));
    }
    host.appendChild(detail);
  }

  function setupForm(data) {
    const form = byId("gruppo-form");
    if (!form) return;
    const town = byId("segnalazione-comune");
    const category = byId("segnalazione-categoria");
    const message = byId("gruppo-form-esito");
    const files = byId("segnalazione-immagini");
    const fileMessage = byId("gruppo-file-esito");
    for (const municipality of data.municipalities) {
      if (!municipality || !/^\d{6}$/.test(municipality.istat_code) || typeof municipality.name !== "string") continue;
      const option = node("option", municipality.name);
      option.value = municipality.istat_code;
      town.appendChild(option);
    }
    for (const item of data.categories) {
      if (!item || !idPattern.test(item.id) || typeof item.name !== "string") continue;
      const option = node("option", item.name);
      option.value = item.id;
      category.appendChild(option);
    }

    files.addEventListener("change", () => {
      const selected = Array.from(files.files || []);
      const allowed = new Set(["image/jpeg", "image/png", "image/webp"]);
      const valid = selected.length <= 3 && selected.every(file => allowed.has(file.type) && file.size <= 5 * 1024 * 1024);
      fileMessage.textContent = valid
        ? (selected.length ? `${selected.length} immagine/i selezionata/e; non verranno caricate in questa anteprima.` : "Le immagini non vengono caricate o conservate in questa anteprima.")
        : "Seleziona al massimo 3 immagini JPEG, PNG o WebP, ciascuna entro 5 MB.";
      files.dataset.valid = String(valid);
    });

    form.addEventListener("submit", event => {
      event.preventDefault();
      const title = byId("segnalazione-titolo").value.trim();
      const description = byId("segnalazione-descrizione").value.trim();
      const latitude = byId("segnalazione-lat").value.trim();
      const longitude = byId("segnalazione-lon").value.trim();
      const errors = [];
      if (title.length < 8 || title.length > 100) errors.push("Il titolo deve contenere da 8 a 100 caratteri.");
      if (description.length < 20 || description.length > 2000) errors.push("La descrizione deve contenere da 20 a 2.000 caratteri.");
      if (!data.municipalities.some(c => c.istat_code === town.value)) errors.push("Seleziona un comune valido.");
      if (!data.categories.some(c => c.id === category.value)) errors.push("Seleziona una categoria valida.");
      if ((latitude === "") !== (longitude === "")) errors.push("Inserisci entrambe le coordinate oppure lascia vuoti entrambi i campi.");
      if (latitude !== "" && !validCoordinate(latitude, -90, 90)) errors.push("La latitudine deve essere compresa tra −90 e 90.");
      if (longitude !== "" && !validCoordinate(longitude, -180, 180)) errors.push("La longitudine deve essere compresa tra −180 e 180.");
      if (files.dataset.valid === "false") errors.push("Controlla formato, numero e dimensione delle immagini.");
      message.dataset.esito = errors.length ? "errore" : "ok";
      message.textContent = errors.length
        ? errors.join(" ")
        : "Campi validi. La segnalazione NON è stata inviata né salvata: invio, account e revisione saranno disponibili dopo l’attivazione del backend.";
    });
  }

  async function init() {
    const feed = byId("gruppo-feed");
    const detail = byId("gruppo-dettaglio");
    const form = byId("gruppo-form");
    if (!feed && !detail && !form) return;
    try {
      const response = await fetch("gruppo-data.json", {credentials: "same-origin"});
      if (!response.ok) throw new Error("data unavailable");
      const data = await response.json();
      const rows = validatedRows(data);
      if (feed) setupFeed(data, rows);
      if (detail) setupDetail(rows);
      if (form) setupForm(data);
    } catch (_) {
      const status = byId("gruppo-esito") || byId("gruppo-dettaglio") || byId("gruppo-form-esito");
      if (status) status.textContent = "I dati dimostrativi non sono disponibili. Ricarica la pagina.";
    }
  }

  init();
})();

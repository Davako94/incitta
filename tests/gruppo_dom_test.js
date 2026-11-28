const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Element {
  constructor(id = "") {
    this.id = id;
    this.children = [];
    this.listeners = {};
    this.dataset = {};
    this.value = "";
    this.hidden = false;
    this.files = [];
    this.className = "";
    this._text = "";
  }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(""); }
  appendChild(child) { this.children.push(child); return child; }
  replaceChildren(...children) { this.children = children; this._text = ""; }
  addEventListener(type, callback) { this.listeners[type] = callback; }
}

const baseData = JSON.parse(fs.readFileSync("sito/gruppo-data.json", "utf8"));
const javascript = fs.readFileSync("sito/gruppo.js", "utf8");
assert.equal(javascript.includes("innerHTML"), false, "dynamic content must use safe DOM text APIs");
assert.equal(javascript.includes("localStorage"), false, "the browser must not pretend to persist reports");

function startPage(ids, data, query = "") {
  const elements = Object.fromEntries(ids.map(id => [id, new Element(id)]));
  const document = {
    getElementById: id => elements[id] || null,
    createElement: tag => new Element(tag),
  };
  vm.runInNewContext(javascript, {
    document,
    window: {location: {search: query}},
    URLSearchParams,
    fetch: async () => ({ok: true, json: async () => data}),
    Intl,
    Date,
    Set,
    Number,
    Array,
    String,
    encodeURIComponent,
  });
  return new Promise(resolve => setImmediate(() => resolve(elements)));
}

async function main() {
  const data = structuredClone(baseData);
  data.reports.push({...data.reports[0], id: "demo-pending-hidden", title: "Non pubblicare", moderation_status: "pending"});
  const feed = await startPage([
    "gruppo-feed", "gruppo-comune", "gruppo-categoria", "gruppo-ordine", "gruppo-esito", "gruppo-vuoto",
  ], data);
  assert.equal(feed["gruppo-feed"].children.length, 4, "only approved examples are public");
  assert.equal(feed["gruppo-comune"].children.length, 136, "filter includes every active municipality");
  assert.equal(feed["gruppo-categoria"].children.length, 9, "filter includes all stable categories");
  const first = feed["gruppo-feed"].children[0];
  assert.equal(first.children[1].textContent, data.reports[0].title, "feed sorts newest first");
  const important = feed["gruppo-feed"].children.find(card => card.className.includes("gruppo-card-important"));
  assert.ok(important, "important item is visually highlighted without changing chronology");
  assert.equal(important.children[0].children[0].textContent, "Importante");
  feed["gruppo-comune"].value = "012127";
  feed["gruppo-comune"].listeners.change();
  assert.equal(feed["gruppo-feed"].children.length, 1, "municipality filter uses ISTAT code");
  feed["gruppo-categoria"].value = "traffic";
  feed["gruppo-categoria"].listeners.change();
  assert.equal(feed["gruppo-feed"].children.length, 0, "category filter combines with municipality filter");
  feed["gruppo-comune"].value = "";
  feed["gruppo-categoria"].value = "";
  feed["gruppo-ordine"].value = "oldest";
  feed["gruppo-ordine"].listeners.change();
  assert.equal(feed["gruppo-feed"].children[0].children[1].textContent, "Esempio: materiale ingombrante vicino a un cestino");

  const detail = await startPage(["gruppo-dettaglio"], data, "?id=demo-varese-001");
  assert.match(detail["gruppo-dettaglio"].textContent, /attenzione in un sottopasso/);
  const hiddenDetail = await startPage(["gruppo-dettaglio"], data, "?id=demo-pending-hidden");
  assert.equal(hiddenDetail["gruppo-dettaglio"].textContent, "Segnalazione non disponibile o non pubblica.");

  const formIds = ["gruppo-form", "segnalazione-comune", "segnalazione-categoria", "gruppo-form-esito", "segnalazione-immagini", "gruppo-file-esito", "segnalazione-titolo", "segnalazione-descrizione", "segnalazione-lat", "segnalazione-lon"];
  const form = await startPage(formIds, baseData);
  form["gruppo-form"].listeners.submit({preventDefault() {}});
  assert.match(form["gruppo-form-esito"].textContent, /Il titolo deve contenere/);
  form["segnalazione-titolo"].value = "Segnalazione di prova";
  form["segnalazione-descrizione"].value = "Descrizione sufficientemente lunga per superare il controllo dei campi.";
  form["segnalazione-comune"].value = "012089";
  form["segnalazione-categoria"].value = "traffic";
  form["segnalazione-lat"].value = "45.7";
  form["segnalazione-lon"].value = "";
  form["segnalazione-immagini"].files = [{type: "image/gif", size: 1024}];
  form["segnalazione-immagini"].listeners.change();
  assert.match(form["gruppo-file-esito"].textContent, /JPEG, PNG o WebP/);
  form["gruppo-form"].listeners.submit({preventDefault() {}});
  assert.match(form["gruppo-form-esito"].textContent, /entrambe le coordinate/);
  form["segnalazione-immagini"].files = [];
  form["segnalazione-immagini"].listeners.change();
  form["segnalazione-lon"].value = "8.8";
  form["gruppo-form"].listeners.submit({preventDefault() {}});
  assert.match(form["gruppo-form-esito"].textContent, /NON è stata inviata né salvata/);
  assert.equal(form["gruppo-form-esito"].dataset.esito, "ok");
  console.log("GRUPPO_DOM_OK: feed, filtri, ordine, dettaglio, moderazione e validazione modulo");
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});

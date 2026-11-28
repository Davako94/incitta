const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Element {
  constructor(tagName) {
    this.tagName = tagName;
    this.children = [];
    this.listeners = {};
    this.value = "";
    this.className = "";
    this.hidden = false;
    this._text = "";
  }

  set textContent(value) {
    this._text = String(value);
    this.children = [];
  }

  get textContent() {
    return this._text + this.children.map(child => child.textContent).join("");
  }

  appendChild(child) {
    this.children.push(child);
    return child;
  }

  append(...children) {
    this.children.push(...children);
  }

  replaceChildren(...children) {
    this.children = children.flatMap(child => child.tagName === "#fragment" ? child.children : [child]);
  }

  addEventListener(type, callback) {
    this.listeners[type] = callback;
  }
}

const elements = Object.fromEntries(
  ["form-ricerca", "q", "comune", "risultati-ricerca", "esito-ricerca"]
    .map(id => [id, new Element(id)])
);
const document = {
  getElementById: id => elements[id],
  createElement: tagName => new Element(tagName),
  createDocumentFragment: () => new Element("#fragment"),
};
const rows = [
  {
    comune: "Lonate Ceppino",
    comuneSlug: "lonate-ceppino",
    tipo: "Notizia",
    titolo: '<img src=x onerror="alert(1)">',
    testo: "incidente",
    url: "javascript:alert(1)",
  },
  {
    comune: "Tradate",
    comuneSlug: "tradate",
    tipo: "Avviso",
    titolo: "Avviso <b>sicuro come testo</b>",
    testo: "lavori stradali",
    url: "https://example.com/notizia",
  },
];

vm.runInNewContext(fs.readFileSync("sito/ricerca.js", "utf8"), {
  document,
  URL,
  URLSearchParams,
  fetch: async () => ({ ok: true, json: async () => rows }),
});

async function main() {
  await elements["form-ricerca"].listeners.submit({ preventDefault() {} });
  const results = elements["risultati-ricerca"].children;
  assert.equal(results.length, 2);
  const firstHeading = results[0].children[0].children[0];
  assert.equal(firstHeading.children.length, 0, "javascript URL must not become a link");
  assert.equal(firstHeading.textContent, rows[0].titolo, "untrusted title remains literal text");
  const secondHeading = results[1].children[0].children[0];
  const link = secondHeading.children[0];
  assert.equal(link.href, "https://example.com/notizia");
  assert.equal(link.textContent, rows[1].titolo);
  assert.equal(link.rel, "noopener noreferrer");
  assert.equal(elements["esito-ricerca"].textContent, "2 risultati");
  console.log("SEARCH_DOM_OK: external text is inert; only HTTP(S) links are created");
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});

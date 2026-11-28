#!/usr/bin/env python3
"""InCittà: scopri | raccogli | genera | aggiungi <slug> <url> <titolo> [tipo] [fonte]"""
import json, os, sys, re, html, shutil, email.utils, datetime as dt
import urllib.request, urllib.error, urllib.robotparser, urllib.parse
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
from threading import Lock

try:
    import truststore; truststore.inject_into_ssl()
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
UA = "InCittaBot/0.1 (contatto: tua-email@esempio.it)"
MESI = ["gen","feb","mar","apr","mag","giu","lug","ago","set","ott","nov","dic"]
GIORNI = ["lun","mar","mer","gio","ven","sab","dom"]
TIPI = {"avviso":"Avviso","viabilita":"Viabilità","lavori":"Lavori","ordinanze":"Ordinanze","eventi":"Eventi","bandi":"Bandi"}
CUR = ' aria-current="page"'
esc = html.escape

MAX_URL_LENGTH = 2048
MAX_SEARCH_TITLE = 500
MAX_SEARCH_TEXT = 5000
_SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")

def testo_campo(valore, limite):
    """Restituisce testo semplice e limitato, mai markup HTML."""
    if not isinstance(valore, str): return ""
    valore = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", valore)
    return valore.strip()[:limite]

def slug_sicuro(valore):
    return isinstance(valore, str) and len(valore) <= 80 and _SLUG_RE.fullmatch(valore) is not None

def url_http_sicuro(valore):
    """Consente link assoluti HTTP(S), escludendo schemi attivi e URL ambigui."""
    if not isinstance(valore, str) or len(valore) > MAX_URL_LENGTH:
        return ""
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7f or ch == "\\" for ch in valore):
        return ""
    try:
        parsed = urllib.parse.urlsplit(valore)
        host = parsed.hostname
        parsed.port  # forza la validazione del numero di porta
    except ValueError:
        return ""
    if (parsed.scheme.lower() not in ("http", "https") or not host
            or parsed.username is not None or parsed.password is not None):
        return ""
    return valore

def data_iso_sicura(valore):
    if not isinstance(valore, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valore):
        return ""
    try:
        dt.date.fromisoformat(valore)
    except ValueError:
        return ""
    return valore

def valida_comuni(cfg):
    if not isinstance(cfg, list):
        raise ValueError("comuni.json deve contenere un elenco di comuni")
    slugs = [c.get("slug") for c in cfg if isinstance(c, dict)]
    if len(slugs) != len(cfg) or any(not slug_sicuro(s) for s in slugs):
        raise ValueError("comuni.json contiene un comune o uno slug non valido")
    if len(set(slugs)) != len(slugs):
        raise ValueError("comuni.json contiene slug duplicati")
    if any(not testo_campo(c.get("nome"), 120) for c in cfg):
        raise ValueError("comuni.json contiene un nome comune non valido")

def voce_ricerca(comune, slug, tipo, titolo, testo, url):
    slug = testo_campo(slug, 80)
    comune = testo_campo(comune, 120)
    tipo = testo_campo(tipo, 100)
    titolo = testo_campo(titolo, MAX_SEARCH_TITLE)
    testo = testo_campo(testo, MAX_SEARCH_TEXT)
    if not slug_sicuro(slug) or not comune or not tipo or not titolo:
        return None
    return {"comune": comune, "comuneSlug": slug, "tipo": tipo,
            "titolo": titolo, "testo": testo, "url": url_http_sicuro(url)}

RICERCA_JS = r'''const form=document.getElementById('form-ricerca');
const q=document.getElementById('q');
const comune=document.getElementById('comune');
const out=document.getElementById('risultati-ricerca');
const status=document.getElementById('esito-ricerca');
const params=new URLSearchParams(typeof window!=='undefined'?window.location.search:'');
if(params.has('q'))q.value=params.get('q')||'';
if(params.has('comune'))comune.value=params.get('comune')||'';
const SLUG_RE=/^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const cleanText=(value,limit)=>typeof value==='string'
  ? value.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g,'').trim().slice(0,limit)
  : '';
function safeUrl(value){
  if(typeof value!=='string'||value.length>2048||/[\u0000-\u0020\u007f\\]/.test(value))return '';
  try{
    const url=new URL(value);
    if(!['http:','https:'].includes(url.protocol)||!url.hostname||url.username||url.password)return '';
    return url.href;
  }catch{return '';}
}
function normalizeRow(value){
  if(!value||typeof value!=='object'||Array.isArray(value))return null;
  const row={
    comune:cleanText(value.comune,120),
    comuneSlug:cleanText(value.comuneSlug,80),
    tipo:cleanText(value.tipo,100),
    titolo:cleanText(value.titolo,500),
    testo:cleanText(value.testo,5000),
    url:safeUrl(value.url)
  };
  if(!row.comune||!SLUG_RE.test(row.comuneSlug)||!row.tipo||!row.titolo)return null;
  return row;
}
function resultCard(row){
  const article=document.createElement('article');
  article.className='avviso news';
  const body=document.createElement('div');
  const heading=document.createElement('h3');
  if(row.url){
    const link=document.createElement('a');
    link.href=row.url;
    link.rel='noopener noreferrer';
    link.textContent=row.titolo;
    heading.appendChild(link);
  }else{
    heading.textContent=row.titolo;
  }
  const meta=document.createElement('div');
  meta.className='meta';
  for(const value of [row.comune,row.tipo]){
    const item=document.createElement('span');
    item.textContent=value;
    meta.appendChild(item);
  }
  body.append(heading,meta);
  article.appendChild(body);
  return article;
}
function render(matches){
  const fragment=document.createDocumentFragment();
  if(matches.length){
    matches.forEach(row=>fragment.appendChild(resultCard(row)));
  }else{
    const message=document.createElement('p');
    message.textContent='Nessun risultato. Prova un altro termine o comune.';
    fragment.appendChild(message);
  }
  out.replaceChildren(fragment);
}
let rows=[];
let loaded=false;
const dataReady=fetch('ricerca.json')
  .then(response=>{if(!response.ok)throw new Error('Ricerca non disponibile');return response.json();})
  .then(data=>{if(!Array.isArray(data))throw new Error('Indice di ricerca non valido');rows=data.map(normalizeRow).filter(Boolean);loaded=true;})
  .catch(()=>{rows=[];loaded=false;});
async function search(){
  await dataReady;
  if(!loaded){status.textContent='Ricerca momentaneamente non disponibile.';out.replaceChildren();return;}
  const term=q.value.trim().toLocaleLowerCase('it');
  const town=comune.value;
  const matches=rows.filter(row=>(!town||row.comuneSlug===town)&&
    (!term||row.titolo.toLocaleLowerCase('it').includes(term)||row.testo.toLocaleLowerCase('it').includes(term)));
  status.textContent=matches.length+' risultati';
  render(matches);
}
form.addEventListener('submit',async event=>{event.preventDefault();await search();});
if(params.has('q')||params.has('comune'))search();'''
from meteo import dati_meteo, riquadro_meteo, pagina_meteo, icona, tipo as tipo_meteo, DESC as DESC_METEO

def carica(nome, default):
    p = os.path.join(BASE, nome)
    if not nome or not os.path.exists(p): return default
    with open(p, encoding="utf-8") as f: return json.load(f)

def scrivi_file(percorso, testo):
    with open(percorso, "w", encoding="utf-8") as f: f.write(testo)

def salva(nome, dati):
    p = os.path.join(BASE, nome); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f: json.dump(dati, f, ensure_ascii=False, indent=1)

_CACHE_HTTP = {}
_CACHE_ROBOTS = {}
_CACHE_LOCK = Lock()

def scarica(url):
    url = url_http_sicuro(url)
    if not url: raise ValueError("È consentito scaricare solo URL HTTP o HTTPS validi")
    with _CACHE_LOCK:
        if url in _CACHE_HTTP: return _CACHE_HTTP[url]
    u = urllib.parse.urlparse(url); origine = f"{u.scheme}://{u.netloc}"
    with _CACHE_LOCK: r = _CACHE_ROBOTS.get(origine)
    if r is None:
        r = urllib.robotparser.RobotFileParser()
        try:
            txt = urllib.request.urlopen(urllib.request.Request(f"{origine}/robots.txt", headers={"User-Agent": UA}), timeout=15).read().decode("utf-8", "replace")
            r.parse(txt.splitlines())
        except urllib.error.HTTPError as e:
            if e.code == 404: r.parse([])
            else:
                with _CACHE_LOCK: _CACHE_ROBOTS[origine] = ("errore", e.code)
                raise PermissionError(f"robots.txt non leggibile (errore {e.code}): {url}")
        except Exception as e:
            with _CACHE_LOCK: _CACHE_ROBOTS[origine] = ("rete", str(e))
            raise PermissionError(f"robots.txt non raggiungibile ({e}): {url}" + (" - prova: pip install truststore" if "CERTIFICATE" in str(e) else ""))
        with _CACHE_LOCK: _CACHE_ROBOTS[origine] = r
    elif isinstance(r, tuple):
        raise PermissionError(f"robots.txt non leggibile o irraggiungibile ({r[1]}): {url}")
    if not r.can_fetch(UA, url): raise PermissionError("robots.txt vieta questa pagina: " + url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    testo = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    with _CACHE_LOCK: _CACHE_HTTP[url] = testo
    return testo

class Link(HTMLParser):
    def __init__(s): super().__init__(); s.out = []; s.h = None; s.t = []
    def handle_starttag(s, tag, a):
        if tag == "a": s.h = dict(a).get("href"); s.t = []
    def handle_data(s, d):
        if s.h: s.t.append(d)
    def handle_endtag(s, tag):
        if tag == "a" and s.h: s.out.append((" ".join("".join(s.t).split()), s.h)); s.h = None

class MetadatiArticolo(HTMLParser):
    """Legge metadati strutturati e il titolo HTML, mai abstract o descrizioni."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.times = []
        self.jsonld = []
        self.title_parts = []
        self.in_title = False
        self.in_jsonld = False
        self.script_parts = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): v for k, v in attrs if k}
        if tag == "meta":
            key = (a.get("property") or a.get("name") or a.get("itemprop") or "").strip().lower()
            value = a.get("content") or a.get("value") or ""
            if key and value: self.meta.setdefault(key, []).append(value.strip())
        elif tag == "time" and a.get("datetime"):
            self.times.append(a["datetime"].strip())
        elif tag == "title":
            self.in_title = True
        elif tag == "script" and "ld+json" in a.get("type", "").lower():
            self.in_jsonld = True
            self.script_parts = []

    def handle_data(self, data):
        if self.in_title: self.title_parts.append(data)
        if self.in_jsonld: self.script_parts.append(data)

    def handle_endtag(self, tag):
        if tag == "title": self.in_title = False
        elif tag == "script" and self.in_jsonld:
            self.jsonld.append("".join(self.script_parts))
            self.in_jsonld = False
            self.script_parts = []

def normalizza_data_articolo(valore):
    """Normalizza date ISO/RFC strutturate; rifiuta testo libero ambiguo."""
    if not isinstance(valore, str): return ""
    valore = valore.strip()
    if not valore: return ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", valore):
        try: return dt.date.fromisoformat(valore).isoformat()
        except ValueError: return ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}[Tt ].+", valore):
        try: return dt.datetime.fromisoformat(valore.replace("Z", "+00:00")).date().isoformat()
        except ValueError: return ""
    try:
        return email.utils.parsedate_to_datetime(valore).date().isoformat()
    except (TypeError, ValueError, OverflowError):
        return ""

def _date_published_json(value, key="datePublished"):
    found = []
    if isinstance(value, dict):
        if key in value:
            vals = value[key] if isinstance(value[key], list) else [value[key]]
            found.extend(normalizza_data_articolo(v) for v in vals)
        for child in value.values(): found.extend(_date_published_json(child, key))
    elif isinstance(value, list):
        for child in value: found.extend(_date_published_json(child, key))
    return [v for v in found if v]

def estrai_metadati_articolo(pagina):
    parser = MetadatiArticolo()
    try: parser.feed(pagina); parser.close()
    except Exception: pass
    og_title = next((testo_campo(v, MAX_SEARCH_TITLE) for v in parser.meta.get("og:title", []) if testo_campo(v, MAX_SEARCH_TITLE)), "")
    html_title = testo_campo(" ".join(parser.title_parts), MAX_SEARCH_TITLE)
    meta_date = []
    for key in ("article:published_time", "datepublished", "publish_date", "pubdate"):
        meta_date.extend(parser.meta.get(key, []))
    json_dates, event_dates = [], []
    for raw in parser.jsonld:
        try: obj = json.loads(raw)
        except (TypeError, ValueError): continue
        json_dates.extend(_date_published_json(obj, "datePublished"))
        event_dates.extend(_date_published_json(obj, "startDate"))
        event_dates.extend(_date_published_json(obj, "eventStartDate"))
    time_dates = [normalizza_data_articolo(v) for v in parser.times]
    other_dates = []
    for key in ("date", "dc.date", "datecreated"):
        other_dates.extend(parser.meta.get(key, []))
    published = next((d for d in (normalizza_data_articolo(v) for v in meta_date) if d), "")
    if not published: published = next((d for d in json_dates if d), "")
    if not published: published = next((d for d in time_dates if d), "")
    if not published: published = next((d for d in (normalizza_data_articolo(v) for v in other_dates) if d), "")
    event_date = next((d for d in event_dates if d), "") or next((d for d in time_dates if d), "")
    return {"titolo": og_title or html_title, "data": published, "data_evento": event_date}

def metadati_articolo(url=None, pagina=None):
    try:
        html_pagina = pagina if pagina is not None else scarica(url)
        return estrai_metadati_articolo(html_pagina)
    except Exception:
        return {"titolo": "", "data": "", "data_evento": ""}

def trova_feed(pagina, base):
    tags = re.findall(r"<link[^>]+>", pagina)
    return [urllib.parse.urljoin(base, re.search(r'href="([^"]+)"', t).group(1)) for t in tags
            if re.search(r"(rss|atom)\+xml", t) and re.search(r'href="([^"]+)"', t)]

def data_feed(t):
    return normalizza_data_articolo(t)

def leggi_feed(testo):
    voci = []
    for it in ET.fromstring(testo).iter():
        if it.tag.split("}")[-1] in ("item", "entry"):
            d = {c.tag.split("}")[-1]: (c.text or "").strip() for c in it}
            link = d.get("link") or next((c.get("href") for c in it if c.tag.endswith("link") and c.get("href")), "")
            # `updated` non è una data di pubblicazione: non usarla come fallback.
            voci.append((d.get("title", ""), link, data_feed(d.get("pubDate") or d.get("published") or "")))
    return voci

def gotify(msg):
    u, k = os.environ.get("GOTIFY_URL"), os.environ.get("GOTIFY_TOKEN")
    if u and k:
        d = json.dumps({"title": "InCittà", "message": msg}).encode()
        urllib.request.urlopen(urllib.request.Request(f"{u}/message?token={k}", d, {"Content-Type": "application/json"}), timeout=10)

def scopri(slug, url=None):
    if not slug_sicuro(slug): raise ValueError("Slug comune non valido")
    c = next(c for c in carica("comuni.json", {"comuni": []})["comuni"] if c["slug"] == slug)
    u0 = url or c["sito"]; pagina = scarica(u0)
    print("Feed trovati:", trova_feed(pagina, u0) or "nessuno")
    p = Link(); p.feed(pagina)
    for t, h in p.out:
        if len(t) > 20: print(t[:70], "->", urllib.parse.urljoin(u0, h))

def testo_pulito(frammento):
    t = re.sub(r"<br\s*/?>", "\n", frammento)
    return html.unescape(re.sub(r"<[^>]+>", "", t)).strip()

def leggi_telegram(pagina):
    voci = []
    for blocco in pagina.split('data-post="')[1:]:
        post = blocco.split('"', 1)[0]
        m = re.search(r'js-message_text[^>]*>(.*?)</div>', blocco, re.S)
        if not m: continue
        testo = testo_pulito(m.group(1)); d = re.search(r'<time[^>]*datetime="([^"]+)"', blocco)
        if testo: voci.append((testo, "https://t.me/" + post, d.group(1)[:10] if d else ""))
    return voci

REGOLE = [("viabilita", ("strada", "interrotta", "chiusa", "incidente", "viabilità", "traffico")),
          ("lavori", ("lavori stradali", "asfaltatura", "cantiere", "manutenzione")),
          ("ordinanze", ("ordinanza", "divieto", "ordinanze")),
          ("eventi", ("evento", "festa", "concerto", "mercatino", "sagra", "manifestazione")),
          ("bandi", ("bando", "contributo", "concorso", "avviso pubblico"))]

REGOLE_CATEGORIE_NEWS = (
    ("incidenti", "Incidenti", "⚠", ("incidente", "incidenti", "scontro", "tamponamento", "investito", "investita", "feriti", "ferito", "ferita", "mortale", "travolto", "ribaltamento")),
    ("strade", "Strade", "↗", ("strada", "strade", "traffico", "viabilità", "cantiere stradale", "chiusura stradale", "asfaltatura", "autostrada", "svincolo", "ferrovia", "treno")),
    ("salute", "Salute", "＋", ("salute", "sanità", "ospedale", "ospedali", "asst", "medico", "medici", "ambulatorio", "vaccino", "pronto soccorso")),
    ("lavoro", "Lavoro", "▤", ("lavoro", "lavoratori", "occupazione", "assunzioni", "licenziamenti", "sciopero", "sindacati", "azienda", "aziendale")),
    ("scuola", "Scuola", "▣", ("scuola", "scuole", "studenti", "insegnanti", "università", "istituto scolastico", "asilo")),
    ("sport", "Sport", "●", ("sport", "calcio", "basket", "pallavolo", "campionato", "gara", "partita", "hockey", "ciclismo", "ciclocross")),
    ("eventi", "Eventi", "✦", ("evento", "festa", "concerto", "sagra", "festival", "mostra", "spettacolo", "teatro", "rassegna", "mercatino")),
    ("ambiente", "Ambiente", "♧", ("ambiente", "ambientale", "parco", "verde", "lago", "inquinamento", "clima", "natura", "fauna", "bosco", "maltempo", "allagamento")),
    ("cronaca", "Cronaca", "◉", ("cronaca", "arresto", "arrestati", "omicidio", "furto", "rapina", "carabinieri", "polizia", "truffa", "indagine", "denuncia", "sequestro", "aggressione")),
    ("comune", "Comune", "⌂", ("comune", "sindaco", "giunta", "consiglio comunale", "municipio", "delibera", "ordinanza", "servizi comunali", "tari")),
)

def indovina_tipo(testo):
    for tipo, chiavi in REGOLE:
        if corrisponde(testo, chiavi): return tipo
    return "avviso"

def normalizza(testo):
    return unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode("ascii").lower()

def corrisponde(testo, parole, parole_tutte=None):
    t = normalizza(testo)
    def contiene_parola(p):
        p = normalizza(p).strip()
        return bool(p and re.search(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])", t))
    if parole_tutte and not all(contiene_parola(p) for p in parole_tutte): return False
    return not parole or any(contiene_parola(p) for p in parole)

def classifica_categoria_news(titolo):
    """Classificazione editoriale deterministica; l'ordine risolve sovrapposizioni."""
    for categoria, etichetta, icona_categoria, parole in REGOLE_CATEGORIE_NEWS:
        if corrisponde(titolo, parole):
            return {"id": categoria, "nome": etichetta, "icona": icona_categoria}
    return None

def mail_segnala():
    email = testo_campo(carica("sito.json", {}).get("email", "info@esempio.it"), 254)
    return email if re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}", email) else ""

def contenuti(slug):
    if not slug_sicuro(slug): raise ValueError("Slug comune non valido")
    voci = []; base = os.path.join(BASE, "contenuti", slug)
    for cartella, tipo_def in (("avvisi", "ordinanze"), ("eventi", "eventi")):
        p = os.path.join(base, cartella)
        for nome in (sorted(os.listdir(p)) if os.path.isdir(p) else []):
            if nome.endswith(".json"):
                with open(os.path.join(p, nome), encoding="utf-8") as f: a = json.load(f)
                if "Esempio" in a.get("titolo", "") or "esempio" in a.get("fonte", "").lower():
                    continue
                a.setdefault("tipo", tipo_def); a.setdefault("riassunto", ""); a.setdefault("fonte", ""); a.setdefault("url", "#")
                a.setdefault("trovata", a.get("data") or str(dt.date.today())); a["stato"] = "ok"; voci.append(a)
    return voci

def raccogli_istituzionali(f):
    """Legge avvisi ed eventi esposti sul portale ufficiale del Comune."""
    base = f["url"].rstrip("/")
    pagine = {"avvisi": [], "eventi": []}
    try:
        root = scarica(base)
        p = Link(); p.feed(root)
        for testo, href in p.out:
            u = urllib.parse.urljoin(base + "/", href)
            if urllib.parse.urlparse(u).netloc != urllib.parse.urlparse(base).netloc: continue
            parsed = urllib.parse.urlparse(u); path_query = (parsed.path + "?" + parsed.query).lower()
            if any(k in path_query for k in ("/avvisi", "/notizie", "/ordinanze", "type=3")):
                pagine["avvisi"].append(u)
            if any(k in parsed.path.lower() for k in ("/eventi", "/events", "/manifestazioni")):
                pagine["eventi"].append(u)
    except Exception:
        # Alcuni enti chiudono la home ai crawler ma autorizzano le pagine pubbliche
        # di avvisi ed eventi: si tentano gli endpoint standard solo se robots.txt li consente.
        pass
    # Portali comunali con modello Designers Italia / Municipium.
    path = urllib.parse.urlparse(base).path.rstrip("/")
    prefisso = path if path.endswith("/it") else ""
    origine = urllib.parse.urlparse(base)
    root = f"{origine.scheme}://{origine.netloc}"
    if path in ("", "/it") or path.endswith("/it"):
        pagine["avvisi"].append(root + prefisso + "/news?type=3")
        pagine["eventi"].append(root + prefisso + "/events")
    if not pagine["avvisi"]: pagine["avvisi"].extend((root + prefisso + "/news?type=3", root + "/novita/avvisi/", root + "/avvisi/", root + "/Notizie"))
    if not pagine["eventi"]: pagine["eventi"].extend((root + prefisso + "/events", root + "/vivere-il-comune/eventi/", root + "/eventi/", root + "/Eventi"))
    results = []; viste = set(); raccolti = {"avvisi": 0, "eventi": 0}
    for categoria, urls in pagine.items():
        for pagina_url in dict.fromkeys(urls):
            if raccolti[categoria] >= 4: break
            try:
                pagina = scarica(pagina_url)
            except Exception:
                continue
            links = Link(); links.feed(pagina)
            possibili = []
            for titolo, href in links.out:
                u = url_http_sicuro(urllib.parse.urljoin(pagina_url, href).split("#", 1)[0])
                titolo = testo_campo(titolo, MAX_SEARCH_TITLE)
                if not u or not titolo: continue
                path_articolo = urllib.parse.urlparse(u).path.lower().rstrip("/")
                if (u in viste or u == pagina_url or len(titolo) < 14 or len(titolo) > 220
                    or u.startswith(("mailto:", "tel:")) or not path_articolo): continue
                # Solo pagine di dettaglio, escludendo voci di menu e archivi.
                if not any(k in path_articolo for k in ("/news/", "/notizia/", "/notizie/", "/novita/", "/avviso/", "/eventi/", "/events/", "dettaglionews")): continue
                if categoria == "eventi" and not any(k in path_articolo for k in ("/eventi/", "/events/")): continue
                if any(k in path_articolo for k in ("/news?", "/news/archivio", "/eventi/archivio")): continue
                possibili.append((titolo, u))
            for titolo, u in possibili[:4]:
                if raccolti[categoria] >= 4: break
                metadati = metadati_articolo(u)
                # Il titolo dell'articolo viene dal suo og:title, poi dal title HTML.
                titolo = metadati["titolo"]
                if not titolo: continue
                viste.add(u)
                data = metadati["data_evento"] if categoria == "eventi" else metadati["data"]
                if categoria == "eventi":
                    if not data: continue
                    tipo = "eventi"
                else:
                    if data and data < str(dt.date.today() - dt.timedelta(days=60)): continue
                    tipo = indovina_tipo(titolo)
                results.append({"titolo": titolo, "url": u, "fonte": f["nome"], "trovata": data or str(dt.date.today()),
                                "data": data, "stato": "ok", "tipo": tipo, "riassunto": ""})
                raccolti[categoria] += 1
    return results

def raccogli_comune(c):
    if not isinstance(c, dict) or not slug_sicuro(c.get("slug")):
        raise ValueError("Configurazione comune non valida")
    nuove = 0
    nome = f"bozze/{c['slug']}.json"; bozze = carica(nome, []); indicizza = {b["url"]: b for b in bozze}
    noti = set(indicizza)
    news = carica(f"news/{c['slug']}.json", []); notinews = {x["url"] for x in news}
    for f in c.get("fonti", []):
        try:
            if f.get("tipo") == "istituzionale":
                for voce in raccogli_istituzionali(f):
                    if voce["url"] in indicizza:
                        indicizza[voce["url"]].update(voce)
                    else:
                        bozze.append(voce); indicizza[voce["url"]] = voce; noti.add(voce["url"]); nuove += 1
                continue
            if f.get("tipo") == "news":
                if f.get("feed"): elementi = leggi_feed(scarica(f["feed"]))
                else:
                    p = Link(); p.feed(scarica(f["url"])); elementi = [(t, urllib.parse.urljoin(f["url"], h), "") for t, h in p.out]
                limite = str(dt.date.today() - dt.timedelta(days=f.get("giorni", 60))); n = 0
                for t, u, d in elementi:
                    u = url_http_sicuro(u)
                    if not u: continue
                    u = u.split("#", 1)[0]; m = re.search(r"/(\d{5,7})/", u)
                    if not (re.search(f.get("contiene", ""), u) and u not in notinews and (not f.get("id_min") or (m and int(m.group(1)) >= f["id_min"]))): continue
                    meta = metadati_articolo(u)
                    t = testo_campo(meta["titolo"], MAX_SEARCH_TITLE)
                    d = data_iso_sicura(d) or data_iso_sicura(meta["data"])
                    if not t or len(t) <= 25 or not corrisponde(t, f.get("parole"), f.get("parole_tutte")): continue
                    if d and d < limite: continue
                    news.append({"titolo": t, "url": u, "fonte": testo_campo(f.get("nome"), 120), "trovata": str(dt.date.today()), "data": d}); notinews.add(u); n += 1
                print(c["nome"], f["nome"], ":", n, "titoli nuovi", flush=True); continue
            if f.get("tipo") == "telegram":
                voci = [(t.split("\n")[0][:140], t, u, d) for t, u, d in leggi_telegram(scarica(f["url"]))]
            elif f.get("feed"):
                voci = [(t, t, u, d) for t, u, d in leggi_feed(scarica(f["feed"]))]
            else:
                p = Link(); p.feed(scarica(f["url"]))
                voci = [(t, t, urllib.parse.urljoin(f["url"], h), "") for t, h in p.out if len(t) > 25 and f.get("contiene", "") in h]
        except Exception as e:
            print("ERRORE", c["slug"], f.get("url", f.get("feed", "")), e, flush=True); continue
        for titolo, testo, u, d in voci:
            titolo = testo_campo(titolo, MAX_SEARCH_TITLE)
            testo = testo_campo(testo, MAX_SEARCH_TEXT)
            u = url_http_sicuro(u)
            d = data_iso_sicura(d)
            if not titolo or not u: continue
            if u and u not in noti and corrisponde(testo, f.get("parole")):
                voce = {"titolo": titolo, "url": u, "fonte": testo_campo(f.get("nome"), 120), "trovata": d or str(dt.date.today()),
                        "stato": "da_rivedere", "tipo": indovina_tipo(testo), "data": "", "riassunto": ""}
                bozze.append(voce); indicizza[u] = voce
                noti.add(u); nuove += 1
    for x in [x for x in news if not x.get("data")][:15]:
        x["data"] = metadati_articolo(x.get("url"))["data"]
    lim = str(dt.date.today() - dt.timedelta(days=60)); news = [x for x in news if not x.get("data") or x["data"] >= lim]
    salva(nome, bozze); salva(f"news/{c['slug']}.json", news[-60:])
    return nuove

def raccogli():
    comuni = carica("comuni.json", {"comuni": []})["comuni"]
    valida_comuni(comuni)
    # Concurrent per commune so all local editions finish in a practical time.
    with ThreadPoolExecutor(max_workers=12) as pool:
        nuove = sum(pool.map(raccogli_comune, comuni))
    print(nuove, "nuove bozze")
    if nuove: gotify(f"{nuove} nuove bozze da rivedere")

def data_articolo(url):
    return metadati_articolo(url).get("data", "")

def ripara_metadati_esistenti():
    """Recupera solo le date mancanti nei contenuti approvati, rispettando robots.txt."""
    records = []
    news_dir = os.path.join(BASE, "news")
    for filename in sorted(os.listdir(news_dir)):
        if not filename.endswith(".json"): continue
        path = os.path.join(news_dir, filename); rows = carica(os.path.relpath(path, BASE), [])
        if isinstance(rows, list): records.append((path, rows, "news"))
    drafts_dir = os.path.join(BASE, "bozze")
    for filename in sorted(os.listdir(drafts_dir)):
        if not filename.endswith(".json"): continue
        path = os.path.join(drafts_dir, filename); rows = carica(os.path.relpath(path, BASE), [])
        if isinstance(rows, list): records.append((path, rows, "notice"))
    urls = set()
    for _, rows, source_type in records:
        for row in rows:
            if source_type == "notice" and row.get("stato") != "ok": continue
            if data_iso_sicura(row.get("data")): continue
            url = url_http_sicuro(row.get("url"))
            if url: urls.add(url.split("#", 1)[0])
    print(f"Metadati da verificare: {len(urls)} pagine originali", flush=True)
    def load(url): return url, metadati_articolo(url)
    with ThreadPoolExecutor(max_workers=8) as pool:
        metadata = dict(pool.map(load, sorted(urls)))
    aggiornati = date = 0
    for path, rows, source_type in records:
        changed = False
        for row in rows:
            if source_type == "notice" and row.get("stato") != "ok": continue
            if data_iso_sicura(row.get("data")): continue
            url = url_http_sicuro(row.get("url"))
            if not url: continue
            meta = metadata.get(url.split("#", 1)[0], {})
            data = meta.get("data_evento") if row.get("tipo") == "eventi" else meta.get("data")
            data = data_iso_sicura(data)
            if data: row["data"] = data; date += 1; changed = True
        if changed:
            with open(path, "w", encoding="utf-8") as f: json.dump(rows, f, ensure_ascii=False, indent=2)
            aggiornati += 1
    fallite = sum(not (v.get("data") or v.get("data_evento")) for v in metadata.values())
    print(f"Pagine consultate: {len(urls)}; file aggiornati: {aggiornati}; date recuperate: {date}; pagine senza data attendibile: {fallite}", flush=True)

def notizia(n, luogo=""):
    d = data_iso_sicura(n.get("data")); mese = MESI[int(d[5:7]) - 1] if d else ""
    blocco_data = f'<div class="data"><b>{d[8:10]}</b><span>{mese}<br>{d[:4]}</span></div>' if d else ""
    pub = f'<span>Pubblicato il {d[8:10]} {mese} {d[:4]}</span>' if d else ""
    titolo = esc(testo_campo(n.get("titolo"), MAX_SEARCH_TITLE))
    fonte = esc(testo_campo(n.get("fonte"), 120))
    href = url_http_sicuro(n.get("url"))
    titolo_html = f'<a href="{esc(href)}" target="_blank" rel="noopener noreferrer">{titolo}</a>' if href else titolo
    categoria = classifica_categoria_news(n.get("titolo", ""))
    icona_categoria = (f'<span class="news-category-icon news-category-{categoria["id"]}" role="img" '
        f'aria-label="Categoria: {esc(categoria["nome"])}" title="{esc(categoria["nome"])}">{esc(categoria["icona"])}</span>') if categoria else ""
    markers = f'<div class="news-markers">{icona_categoria}{blocco_data}</div>' if icona_categoria or blocco_data else ""
    return (f'<li class="avviso news">{markers}<div class="news-body"><h3>{titolo_html}</h3>'
            f'<div class="meta"><span class="news-source">{fonte}</span>{pub}</div></div></li>')

def elenco_news(nw):
    return '<ul class="elenco">' + "".join(notizia(n) for n in nw) + "</ul>" if nw else "<p>Nessuna notizia al momento.</p>"

def pagina_gruppo(pre, home, nav, titolo, corpo, script=""):
    return pagina(pre, home, titolo, "", nav, corpo + script)

def dati_gruppo(cfg):
    with open(os.path.join(BASE, "dati/gruppo/categorie.json"), encoding="utf-8") as f:
        categorie = json.load(f)
    with open(os.path.join(BASE, "dati/gruppo/esempi.json"), encoding="utf-8") as f:
        esempi = json.load(f)
    comuni = [{"istat_code": c["istat_code"], "name": c["nome"], "slug": c["slug"]}
              for c in cfg if c.get("istat_code") and c.get("territorial_status") == "active"]
    return {"schema_version": "1.0.0", "is_demo": True,
            "notice": "Dati dimostrativi inventati: il feed non contiene segnalazioni reali.",
            "categories": categorie, "municipalities": comuni,
            "reports": esempi}

def news_breve(nw):
    return f'<h2>Dalle testate locali</h2>{elenco_news(nw[:5])}<p><a href="news.html">Tutte le news</a></p>' if nw else ""

def illustrazione_comune(c):
    """Paesaggio astratto riutilizzabile: colori e profilo derivano dai dati del comune."""
    palettes = [("#d8edf2", "#79b9ba", "#23615e", "#f4d49b"),
                ("#dce8f5", "#97b4d1", "#385c78", "#f1c878"),
                ("#e7e4d7", "#b3bd91", "#526b4a", "#e3b56b"),
                ("#d9e8e4", "#90b5a3", "#346c5c", "#f3d49e")]
    code = re.sub(r"\D", "", str(c.get("istat_code", "")))
    seed = sum((i + 1) * int(ch) for i, ch in enumerate(code or c.get("slug", "varesotto")))
    sky, hill, village, sun = palettes[seed % len(palettes)]
    buildings = []
    x = 145
    for i in range(8):
        height = 40 + ((seed >> (i % 5)) + i * 13) % 58
        width = 52 + (i % 3) * 9
        roof = f"M{x-5} {205-height} L{x+width/2} {188-height} L{x+width+5} {205-height} Z"
        buildings.append(f'<path d="M{x} 205v-{height}h{width}v{height}Z" fill="{village}"/><path d="{roof}" fill="{village}"/><path d="M{x+13} {205-height+18}h9v14h-9zm22 0h9v14h-9z" fill="#fff" opacity=".78"/>')
        x += width + 14
    place = esc(testo_campo(c.get("nome"), 120))
    return (f'<figure class="paesaggio-comune" aria-label="Illustrazione originale del paesaggio del Varesotto per {place}">'
        f'<svg viewBox="0 0 1200 260" role="img" aria-hidden="true" preserveAspectRatio="xMidYMid slice">'
        f'<rect width="1200" height="260" fill="{sky}"/><circle cx="950" cy="66" r="34" fill="{sun}" opacity=".9"/>'
        f'<path d="M0 160 Q150 92 300 145 T600 128 T900 142 T1200 112 V260 H0Z" fill="{hill}" opacity=".9"/>'
        f'<path d="M0 194 Q200 153 420 189 T830 171 T1200 185 V260 H0Z" fill="#73a9a1" opacity=".76"/>'
        f'<path d="M0 218 Q170 190 340 215 T690 204 T1000 218 T1200 202 V260 H0Z" fill="#c8e2dc" opacity=".86"/>'
        f'<g>{"".join(buildings)}</g><path d="M0 235 Q200 220 400 239 T800 231 T1200 238" fill="none" stroke="#fff" stroke-width="4" opacity=".8"/>'
        f'</svg><figcaption>{place} · paesaggio del Varesotto</figcaption></figure>')

def pagina(pre, home, titolo, luogo, nav, corpo, profilo=""):
    n = "".join(f'<a href="{h}"{CUR if a else ""}>{t}</a>' for h, t, a in nav)
    lg = f'<span class="luogo">– {esc(luogo)}</span>' if luogo else ""
    mobile_active = "ricerca" if titolo == "Ricerca" else ("segnalazioni" if "GRUPPO" in titolo or "segnalazione" in titolo.lower() else ("comuni" if luogo or titolo in ("Comuni", "InCittà – notizie e servizi locali") else ""))
    def mobile_link(key, href, label, icon):
        current = ' aria-current="page"' if key == mobile_active else ""
        return f'<a href="{pre}{href}"{current} aria-label="{label}"><span aria-hidden="true">{icon}</span><small>{label}</small></a>'
    mobile_nav = '<nav class="mobile-nav" aria-label="Navigazione rapida">' + mobile_link("comuni", "comuni.html", "Comuni", "⌂") + mobile_link("ricerca", "ricerca.html", "Ricerca", "⌕") + mobile_link("segnalazioni", "gruppo.html", "Segnalazioni", "＋") + "</nav>"
    return f'''<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(titolo)} | InCittà</title><link rel="icon" href="{pre}logo.svg" type="image/svg+xml"><link rel="stylesheet" href="{pre}style.css"></head><body><a class="salta" href="#contenuto">Vai al contenuto</a>
<header class="testata"><div class="barra"><a class="marchio" href="{home}"><img src="{pre}logo.svg" alt="">InCittà{lg}</a><nav aria-label="Principale">{n}</nav></div></header>
<main id="contenuto">{profilo}{corpo}</main>
<footer class="piede"><div><p>InCittà è un servizio informativo indipendente e non è una testata giornalistica registrata. Rimandiamo sempre alla fonte originale.</p><p><a href="{pre}privacy.html">Privacy</a> &nbsp; <a href="{pre}cookie.html">Cookie</a> &nbsp; <a href="{pre}credits.html">Crediti immagini</a> &nbsp; <a href="mailto:{esc(mail_segnala())}">Segnala una correzione</a></p></div></footer>{mobile_nav}</body></html>'''

def scheda(a):
    fonte = testo_campo(a.get("fonte"), 120)
    stamp = data_iso_sicura(a.get("data"))
    if stamp:
        y, m, g = stamp.split("-"); data_html = f'<div class="data"><b>{g}</b><span>{MESI[int(m)-1]}</span></div>'
    else: data_html = ""
    tipo = testo_campo(a.get("tipo"), 80) or "avviso"
    tipo_css = re.sub(r"[^a-z0-9_-]+", "-", tipo.lower())[:48] or "avviso"
    tipo_label = esc(testo_campo(TIPI.get(tipo, tipo or "Avviso"), 80))
    titolo = esc(testo_campo(a.get("titolo"), MAX_SEARCH_TITLE))
    riassunto = esc(testo_campo(a.get("riassunto"), MAX_SEARCH_TEXT))
    href = url_http_sicuro(a.get("url"))
    link = f'<a href="{esc(href)}" rel="noopener noreferrer">Apri l’originale</a>' if href else ""
    return (f'<li class="avviso {esc(tipo_css)}">{data_html}<div>'
            f'<h3>{titolo}</h3><p>{riassunto}</p><div class="meta"><span class="tipo">{tipo_label}</span>'
            f'<span>Fonte: {esc(fonte)}</span>{link}</div></div></li>')

def elenco(voci):
    return '<ul class="elenco">' + "".join(scheda(a) for a in voci) + "</ul>" if voci else "<p>Nessun avviso al momento.</p>"

def link_portale_comune(c, argomento):
    u = url_http_sicuro(c.get("sito"))
    return (f'<p class="fonte">Per l’elenco completo, <a href="{esc(u)}" target="_blank" rel="noopener noreferrer">consulta {argomento} sul sito ufficiale del Comune</a>.</p>'
            if u else "")

def rifiuti_link(c):
    u = url_http_sicuro(c.get("rifiuti_url"))
    if not u: return ""
    cerca = u.startswith("https://www.google.com/search?")
    label = "Cerca il servizio rifiuti" if cerca else "Calendario rifiuti"
    fonte = "Ricerca limitata alle pagine istituzionali del Comune." if cerca else "Si apre il calendario ufficiale sul sito del gestore."
    return (f'<section class="rifiuti"><h2>Raccolta rifiuti</h2><p><a class="bottone" href="{esc(u)}" target="_blank" rel="noopener noreferrer">{label}</a></p>'
            f'<p class="fonte">{fonte}</p></section>')

def pagina_rifiuti(pre, home, luogo, nav, url, profilo=""):
    url = url_http_sicuro(url)
    if not url:
        return pagina(pre, home, "Raccolta rifiuti", luogo, nav,
                      f'<h1>Raccolta rifiuti</h1><p class="sottotitolo">Calendario e informazioni del servizio ufficiale per {esc(testo_campo(luogo, 120))}.</p><p>Collegamento al servizio non disponibile.</p>', profilo)
    cerca = url.startswith("https://www.google.com/search?")
    label = "Cerca le informazioni ufficiali" if cerca else "Apri calendario e servizio rifiuti"
    fonte = "La ricerca mostra i risultati del sito istituzionale del Comune." if cerca else "Il collegamento apre il sito del Comune o del gestore del servizio."
    corpo = (f'<h1>Raccolta rifiuti</h1><p class="sottotitolo">Calendario e informazioni del servizio ufficiale per {esc(luogo)}.</p>'
             f'<section class="rifiuti"><h2>Calendario ufficiale</h2><p><a class="bottone" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{label}</a></p>'
             f'<p class="fonte">{fonte}</p></section>')
    return pagina(pre, home, "Raccolta rifiuti", luogo, nav, corpo, profilo)

def aggiungi(slug, url, titolo, tipo="", fonte="Facebook del Comune"):
    if not slug_sicuro(slug): raise ValueError("Slug comune non valido")
    cfg = carica("comuni.json", {"comuni": []}).get("comuni", [])
    valida_comuni(cfg)
    if slug not in {c["slug"] for c in cfg}: raise ValueError("Comune non presente in comuni.json")
    url = url_http_sicuro(url)
    titolo = testo_campo(titolo, MAX_SEARCH_TITLE)
    if not url or not titolo: raise ValueError("Titolo o URL non valido")
    tipo = testo_campo(tipo, 80)
    fonte = testo_campo(fonte, 120)
    nome = f"bozze/{slug}.json"; b = carica(nome, [])
    b.append({"titolo": titolo, "url": url, "fonte": fonte, "trovata": str(dt.date.today()),
              "stato": "da_rivedere", "tipo": tipo or indovina_tipo(titolo), "data": "", "riassunto": ""})
    salva(nome, b); print("Aggiunta bozza:", titolo)

def pagine_legali(out):
    s = carica("sito.json", {}); tit = esc(s.get("titolare", "[Nome e cognome del titolare]")); em = esc(s.get("email", "[email]"))
    host = esc(s.get("hosting", "[fornitore di hosting o CDN]")); gg = esc(str(s.get("giorni_log", 30))); oggi = dt.date.today().strftime("%d/%m/%Y")
    priv = (f'<div class="legale"><h1>Privacy</h1><p>Ultimo aggiornamento: {oggi}.</p>'
            f'<h2>Titolare del trattamento</h2><p>{tit}, contatto: <a href="mailto:{em}">{em}</a>.</p>'
            f'<h2>Quali dati tratta il sito</h2><p>Il sito è di sola lettura: non ha registrazione, commenti né moduli. Quando lo visiti, il server ({host}) registra dati tecnici di connessione (indirizzo IP, data e ora, pagina richiesta, browser) per garantire sicurezza e funzionamento. Questi registri sono conservati per {gg} giorni. Base giuridica: legittimo interesse alla sicurezza del servizio.</p>'
            '<h2>Servizi di terzi</h2><p>Le pagine non caricano script, font o immagini da altri siti e non usano strumenti di statistica o pubblicità. I dati meteo sono scaricati dal nostro sistema da Open-Meteo.com quando il sito viene aggiornato: i dati dei visitatori non sono trasmessi a Open-Meteo. I link verso altri siti (Comune, gestore dei rifiuti, Telegram, Facebook) portano a servizi esterni con le loro informative.</p>'
            f'<h2>Contenuti pubblicati</h2><p>Pubblichiamo brevi riassunti di avvisi diffusi da enti pubblici e associazioni, con il link alla fonte. Se un contenuto riguarda te e vuoi chiederne la correzione o la rimozione, scrivi a <a href="mailto:{em}">{em}</a>.</p>'
            f'<h2>I tuoi diritti</h2><p>Puoi chiedere accesso, rettifica, cancellazione, limitazione e opposizione (artt. 15-22 del GDPR) scrivendo a <a href="mailto:{em}">{em}</a>. Puoi anche presentare reclamo al Garante per la protezione dei dati personali (garanteprivacy.it).</p></div>')
    cook = (f'<div class="legale"><h1>Cookie</h1><p>Ultimo aggiornamento: {oggi}.</p>'
            '<p>Questo sito non usa cookie di profilazione, di statistica né pubblicitari, quindi non mostra il banner di consenso.</p>'
            '<p>Eventuali cookie tecnici impostati dal servizio che ospita o protegge il sito (ad esempio contro i bot) servono solo al funzionamento e non richiedono consenso.</p>'
            '<p>Se in futuro verranno aggiunti statistiche o pubblicità, questa pagina sarà aggiornata e ti chiederemo il consenso prima di attivarli.</p></div>')
    for nome, tit_, corpo in (("privacy.html", "Privacy", priv), ("cookie.html", "Cookie", cook)):
        scrivi_file(os.path.join(out, nome), pagina("", "index.html", tit_, "", [("comuni.html", "Comuni", False), ("ricerca.html", "Ricerca", False), ("gruppo.html", "Segnalazioni", False)], corpo))
    crediti = carica("credits.json", [])
    righe = []
    for item in crediti:
        nome_file = esc(testo_campo(item.get("file"), 200)); autore = esc(testo_campo(item.get("autore"), 120))
        fonte_img = esc(testo_campo(item.get("fonte"), 80)); licenza = esc(testo_campo(item.get("licenza"), 120))
        data_acq = esc(testo_campo(item.get("acquisita_il"), 20)); url = url_http_sicuro(item.get("url"))
        collegamento = f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{fonte_img}</a>' if url else fonte_img
        righe.append(f'<li class="credito-immagine"><strong>{nome_file}</strong><span>{autore} · {collegamento} · {licenza} · acquisita il {data_acq}</span></li>')
    corpo_crediti = '<h1>Crediti immagini</h1><p class="sottotitolo">Origine e licenza delle immagini fotografiche usate localmente nel sito.</p>' + ('<ul class="crediti-immagini">' + ''.join(righe) + '</ul>' if righe else '<p>Nessuna fotografia esterna attualmente utilizzata.</p>')
    scrivi_file(os.path.join(out, "credits.html"), pagina("", "index.html", "Crediti immagini", "", [("comuni.html", "Comuni", False), ("ricerca.html", "Ricerca", False), ("gruppo.html", "Segnalazioni", False)], corpo_crediti))

SVG = {'avvisi': '<svg viewBox="0 0 48 48" width="40" height="40" aria-hidden="true"><path d="M24 6 44 40H4z" fill="#FFC62B" stroke="#1A1A1A" stroke-width="3" stroke-linejoin="round"/><path d="M24 18v12M24 34v2" stroke="#1A1A1A" stroke-width="3.5" stroke-linecap="round"/></svg>', 'eventi': '<svg viewBox="0 0 48 48" width="40" height="40" aria-hidden="true"><rect x="6" y="10" width="36" height="32" rx="4" fill="#1F8A5B"/><rect x="6" y="10" width="36" height="9" rx="4" fill="#176B47"/><path d="M14 6v8M34 6v8" stroke="#fff" stroke-width="3" stroke-linecap="round"/><rect x="13" y="25" width="6" height="6" fill="#fff"/><rect x="21" y="25" width="6" height="6" fill="#fff"/><rect x="29" y="25" width="6" height="6" fill="#fff"/></svg>', 'rifiuti': '<svg viewBox="0 0 48 48" width="40" height="40" aria-hidden="true"><path d="M12 14h24l-2 28H14z" fill="#6B7280"/><path d="M9 14h30" stroke="#6B7280" stroke-width="4" stroke-linecap="round"/><path d="M19 8h10v6H19z" fill="#6B7280"/><path d="M20 22v14M28 22v14" stroke="#fff" stroke-width="3" stroke-linecap="round"/></svg>', 'news': '<svg viewBox="0 0 48 48" width="40" height="40" aria-hidden="true"><rect x="8" y="8" width="32" height="32" rx="3" fill="#0E4FA3"/><path d="M14 16h20M14 22h20M14 28h12" stroke="#fff" stroke-width="3" stroke-linecap="round"/></svg>'}

def cartello(r):
    c, dm = r["c"], r["dm"]
    m = ""
    ult = f'<p class="ultima">{esc(r["news"][0]["titolo"])}</p>' if r["news"] else ""
    if dm:
        a = dm["current"]
        m = f'<div class="mini">{icona(a["weather_code"], a["is_day"], 36)}<span><b>{round(a["temperature_2m"])}°</b> {DESC_METEO[tipo_meteo(a["weather_code"])]}</span></div>'
        ult = f'<p class="ultima">{esc(r["news"][0]["titolo"])}</p>' if r["news"] else ""
    freccia = '<svg viewBox="0 0 24 24" width="30" height="30" aria-hidden="true"><path d="M4 12h14M12 5l7 7-7 7" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    return (f'<a class="cartello" href="{c["slug"]}/index.html"><div><div class="riga"><span class="nome">{esc(c["nome"])}</span>{freccia}</div>{m}'
            f'<p class="conta">{r["avvisi"]} avvisi, {r["eventi"]} eventi, {len(r["news"])} notizie</p>{ult}</div></a>')

def home(riepilogo):
    visti, tutte = set(), []
    for d_, nome, n in sorted([(n.get("data") or n["trovata"], r["c"]["nome"], n) for r in riepilogo for n in r["news"]], key=lambda x: x[0], reverse=True):
        if n["url"] not in visti: visti.add(n["url"]); tutte.append((nome, n))
    ultime = ('<section class="home-ultime"><div class="home-sezione-riga"><div><span class="soprattitolo">DAL TERRITORIO</span><h2>Le ultime notizie</h2></div><a href="ricerca.html">Vai alla ricerca <span aria-hidden="true">→</span></a></div><ul class="elenco">' + "".join(notizia(n, nome) for nome, n in tutte[:4]) + "</ul></section>") if tutte else ""
    scelti = [r for r in riepilogo if r["avvisi"] or r["eventi"] or r["news"]][:3]
    focus = "".join(f'<a class="home-comune" href="{r["c"]["slug"]}/index.html"><span>{esc(r["c"]["nome"])}</span><small>{r["avvisi"]} avvisi · {r["eventi"]} eventi · {len(r["news"])} notizie</small><b aria-hidden="true">→</b></a>' for r in scelti)
    options = "".join(f'<option value="{esc(r["c"]["slug"])}">{esc(r["c"]["nome"])}</option>' for r in riepilogo)
    return (f'<section class="home-hero" aria-labelledby="home-title"><img class="home-hero-image" src="assets/lago-maggiore-hero.webp" alt="Veduta aerea di un borgo affacciato sul Lago Maggiore" width="1920" height="1100" fetchpriority="high" decoding="async"><div class="home-hero-overlay"></div>'
            '<div class="home-hero-testo"><span class="soprattitolo">INFORMAZIONI LOCALI, IN UN SOLO POSTO</span><h1 id="home-title">Il Varesotto,<br><em>vicino a te.</em></h1><p>Avvisi, appuntamenti, notizie e servizi dei comuni del territorio.</p>'
            '<form class="home-search" action="ricerca.html" method="get"><label class="sr-only" for="home-q">Cosa cerchi?</label><input id="home-q" name="q" type="search" placeholder="Cerca una notizia, un avviso…"><label class="sr-only" for="home-comune">Scegli un comune</label><select id="home-comune" name="comune"><option value="">Tutti i comuni</option>' + options + '</select><button type="submit" aria-label="Cerca">Cerca <span aria-hidden="true">→</span></button></form>'
            '<div class="home-azioni"><a class="home-cta" href="comuni.html">Esplora i Comuni <span aria-hidden="true">→</span></a><a class="home-link" href="gruppo.html">Vai a Segnalazioni</a></div></div><span class="home-photo-credit">Lago Maggiore · <a href="https://unsplash.com/photos/an-aerial-view-of-a-small-island-in-the-middle-of-a-lake-R3_Swv5YkSI" target="_blank" rel="noopener noreferrer">Foto: Robin Ulrich / Unsplash</a></span></section>'
            f'<section class="home-focus"><div class="home-sezione-riga"><div><span class="soprattitolo">VICINO A TE</span><h2>In evidenza</h2></div><a href="comuni.html">Tutti i comuni <span aria-hidden="true">→</span></a></div><div class="home-comuni-focus">{focus}</div></section>{ultime}'
            '<section class="home-chiusura"><p>Informazioni chiare, fonti sempre consultabili.</p><a href="comuni.html">Esplora i comuni <span aria-hidden="true">→</span></a></section>')

def genera(out_dir=None, dati_meteo_fn=None):
    cfg = carica("comuni.json", {"comuni": []})["comuni"]
    valida_comuni(cfg)
    out = os.path.abspath(out_dir or os.path.join(BASE, "sito")); os.makedirs(out, exist_ok=True)
    weather_loader = dati_meteo_fn or dati_meteo
    meteo_config = [c for c in cfg if c.get("fonti") or c["slug"] in ("lonate-ceppino", "tradate")]
    with ThreadPoolExecutor(max_workers=8) as pool:
        meteo_by_slug = dict(zip((c["slug"] for c in meteo_config), pool.map(weather_loader, meteo_config)))
    for f in ("style.css", "logo.svg", "_headers", "gruppo.js"): shutil.copy(os.path.join(BASE, f), out)
    os.makedirs(os.path.join(out, "assets"), exist_ok=True)
    shutil.copy(os.path.join(BASE, "assets", "lago-maggiore-hero.webp"), os.path.join(out, "assets", "lago-maggiore-hero.webp"))
    oggi = str(dt.date.today()); riepilogo = []
    for c in cfg:
        d = os.path.join(out, c["slug"]); os.makedirs(d, exist_ok=True)
        ok = [a for a in carica(f"bozze/{c['slug']}.json", []) if a.get("stato") == "ok" and "Esempio" not in a.get("titolo", "")] + contenuti(c["slug"])
        official = [a for a in ok if a.get("fonte", "").startswith("Comune di ")]
        if official:
            ok = [a for a in ok if a not in official]
            for tipo_official in ("eventi", "ordinanze", "viabilita", "lavori", "bandi"):
                sezione = [a for a in official if a.get("tipo") == tipo_official]
                ok.extend(sorted(sezione, key=lambda a: a.get("data") or a.get("trovata", ""), reverse=True)[:8])
        ok.sort(key=lambda a: a.get("data") or a["trovata"], reverse=True)
        avvisi = [a for a in ok if a["tipo"] != "eventi"]
        eventi = sorted([a for a in ok if a["tipo"] == "eventi" and data_iso_sicura(a.get("data")) and a["data"] >= oggi], key=lambda a: a["data"])
        dm = meteo_by_slug.get(c["slug"])
        nw = sorted(carica(f"news/{c['slug']}.json", []), key=lambda n: n.get("data") or n["trovata"], reverse=True)
        profilo = illustrazione_comune(c)
        voci = [("index.html", "Oggi"), ("meteo.html", "Meteo"), ("avvisi.html", "Avvisi"), ("eventi.html", "Eventi"), ("news.html", "Notizie"), ("rifiuti.html", "Rifiuti"), ("../gruppo.html", "Segnalazioni")]
        def nav(cur): return [(h, t, h == cur) for h, t in voci]
        def scrivi(nome, titolo, corpo):
            scrivi_file(os.path.join(d, nome), pagina("../", "../index.html", titolo, c["nome"], nav(nome), corpo, profilo))
        mt = f'<section class="meteo"><h2>Meteo</h2>{riquadro_meteo(dm)}</section>' if dm else ""
        scrivi("index.html", "Oggi", f'<h1>Oggi a {esc(c["nome"])}</h1><p class="sottotitolo">Meteo, avvisi e calendario rifiuti, con la fonte sempre indicata.</p>{mt}{rifiuti_link(c)}<h2>Ultimi avvisi</h2>{elenco(avvisi[:5])}{news_breve(nw)}')
        scrivi("meteo.html", "Meteo", pagina_meteo(c, dm))
        scrivi("news.html", "Ultima ora", f'<h1>Ultima ora</h1><p class="sottotitolo">Titoli dalle testate locali: apri l’articolo originale con un tocco.</p>{elenco_news(nw)}')
        scrivi_file(os.path.join(d, "rifiuti.html"), pagina_rifiuti("../", "../index.html", c["nome"], nav("rifiuti.html"), c.get("rifiuti_url"), profilo))
        scrivi("avvisi.html", "Avvisi", f'<h1>Avvisi</h1><p class="sottotitolo">Ordinanze, lavori e bandi pubblicati dal Comune.</p>{elenco(avvisi)}{link_portale_comune(c,"avvisi e comunicazioni") }')
        scrivi("eventi.html", "Eventi", f'<h1>Eventi</h1><p class="sottotitolo">Cosa succede in paese nelle prossime settimane.</p>{elenco(eventi)}{link_portale_comune(c,"eventi e appuntamenti") }')
        riepilogo.append({"c": c, "dm": dm, "avvisi": len(avvisi), "eventi": len(eventi), "news": nw})
    corpo_comuni = ('<h1>Comuni della provincia di Varese</h1><p class="sottotitolo">Seleziona un comune per consultare avvisi, eventi, meteo, notizie locali e raccolta rifiuti.</p>'
        '<div class="ricerca-comuni"><label for="filtro-comuni">Filtra i comuni</label><input id="filtro-comuni" type="search" placeholder="Scrivi il nome del comune" autocomplete="off"><button id="azzera-filtro" class="azzera-filtro" type="button" aria-label="Mostra tutti i comuni">Mostra tutti</button><span id="conteggio-comuni" class="conteggio-comuni" aria-live="polite"></span></div>'
        '<div class="cartelli" id="elenco-comuni">' + "".join(cartello(r) for r in riepilogo) + '</div><p id="nessun-comune" class="nota" hidden>Nessun comune trovato. Controlla il nome e riprova.</p><script src="comuni.js"></script>')
    nav_comuni = [("comuni.html", "Comuni", True), ("ricerca.html", "Ricerca", False), ("gruppo.html", "Segnalazioni", False)]
    scrivi_file(os.path.join(out, "comuni.html"), pagina("", "index.html", "Comuni", "", nav_comuni, corpo_comuni))
    scrivi_file(os.path.join(out, "comuni.js"), """(()=>{const input=document.getElementById('filtro-comuni'),reset=document.getElementById('azzera-filtro'),cards=[...document.querySelectorAll('#elenco-comuni .cartello')],count=document.getElementById('conteggio-comuni'),empty=document.getElementById('nessun-comune');const norm=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLocaleLowerCase('it').trim();function filter(){const q=norm(input.value);let n=0;for(const card of cards){const show=norm(card.querySelector('.nome').textContent).includes(q);card.hidden=!show;if(show)n++}count.textContent=q?`${n} comuni trovati`:`${n} comuni`;empty.hidden=n!==0}input.addEventListener('input',filter);reset.addEventListener('click',()=>{input.value='';filter();input.focus()});filter()})();""")
    nav_ricerca = [("comuni.html", "Comuni", False), ("ricerca.html", "Ricerca", True), ("gruppo.html", "Segnalazioni", False)]
    scrivi_file(os.path.join(out, "ricerca.html"), pagina("", "index.html", "Ricerca", "", nav_ricerca, '<h1>Ricerca nel Varesotto</h1><p class="sottotitolo">Cerca avvisi, eventi e notizie per parola e comune.</p><form class="ricerca-generale" id="form-ricerca"><label for="q">Cosa stai cercando?</label><input id="q" type="search" placeholder="Es. incidente, ambulanza, TARI"><label for="comune">Comune</label><select id="comune"><option value="">Tutti i comuni</option>' + "".join(f'<option value="{c["slug"]}">{esc(c["nome"])}</option>' for c in cfg) + '</select><button class="home-cta" type="submit">Cerca <span aria-hidden="true">→</span></button></form><p id="esito-ricerca" class="fonte" aria-live="polite">Scrivi una parola o scegli un comune per iniziare.</p><div id="risultati-ricerca" class="elenco"></div><script src="ricerca.js"></script>'))
    scrivi_file(os.path.join(out, "ricerca.js"), RICERCA_JS)
    gruppo = dati_gruppo(cfg)
    scrivi_file(os.path.join(out, "gruppo-data.json"), json.dumps(gruppo, ensure_ascii=False))
    nav_gruppo = [("comuni.html", "Comuni", False), ("ricerca.html", "Ricerca", False), ("gruppo.html", "Segnalazioni", True)]
    avviso_demo = '<aside class="gruppo-demo" role="note"><strong>Anteprima dimostrativa</strong><span>Le segnalazioni mostrate sono esempi inventati. Il feed civico sarà attivato con account, backend e moderazione.</span></aside>'
    corpo_gruppo = ('<section class="gruppo-hero"><span class="gruppo-kicker">LA BACHECA DEL TERRITORIO</span><h1>Segnalazioni utili, vicino a te.</h1><p class="sottotitolo">La bacheca civica dei comuni del Varesotto. Ogni contributo sarà verificato prima di diventare pubblico.</p><a class="home-cta" href="gruppo-invia.html">Prepara una segnalazione <span aria-hidden="true">→</span></a></section>'
        + avviso_demo
        + '<section class="gruppo-controlli" aria-label="Filtri del feed"><label for="gruppo-comune">Comune<select id="gruppo-comune"><option value="">Tutti i comuni</option></select></label><label for="gruppo-categoria">Categoria<select id="gruppo-categoria"><option value="">Tutte le categorie</option></select></label><label for="gruppo-ordine">Ordine<select id="gruppo-ordine"><option value="newest">Più recenti</option><option value="oldest">Meno recenti</option></select></label></section>'
        + '<p id="gruppo-esito" class="fonte" aria-live="polite">Caricamento delle segnalazioni di esempio…</p><div id="gruppo-feed" class="gruppo-feed"></div><p id="gruppo-vuoto" class="nota" hidden>Nessuna segnalazione corrisponde ai filtri selezionati.</p>')
    scrivi_file(os.path.join(out, "gruppo.html"), pagina_gruppo("", "index.html", nav_gruppo, "Segnalazioni · Bacheca civica", corpo_gruppo, '<script src="gruppo.js" defer></script>'))
    corpo_dettaglio = '<a class="gruppo-torna" href="gruppo.html">← Torna alla bacheca</a><div id="gruppo-dettaglio"><p class="fonte" aria-live="polite">Caricamento segnalazione…</p></div><aside class="gruppo-avvertenza"><strong>Informazione importante</strong><p>Questa bacheca non sostituisce i servizi di emergenza o i canali ufficiali del Comune.</p></aside>'
    scrivi_file(os.path.join(out, "gruppo-dettaglio.html"), pagina_gruppo("", "index.html", nav_gruppo, "Dettaglio segnalazione · Segnalazioni", corpo_dettaglio, '<script src="gruppo.js" defer></script>'))
    corpo_invia = ('<a class="gruppo-torna" href="gruppo.html">← Torna alla bacheca</a><h1>Prepara una segnalazione</h1><p class="sottotitolo">Descrivi un fatto in modo chiaro e rispettoso. La posizione e le immagini sono facoltative.</p>'
        '<aside class="gruppo-demo"><strong>Invio non ancora attivo</strong><span>Puoi controllare i campi del modulo, ma non puoi inviare o salvare la segnalazione. L’invio sarà attivato con account e backend.</span></aside>'
        '<form id="gruppo-form" class="gruppo-form" novalidate><label for="segnalazione-titolo">Titolo <span>(8–100 caratteri)</span><input id="segnalazione-titolo" name="title" required minlength="8" maxlength="100" autocomplete="off"></label>'
        '<label for="segnalazione-descrizione">Descrizione <span>(20–2000 caratteri)</span><textarea id="segnalazione-descrizione" name="description" required minlength="20" maxlength="2000" rows="6"></textarea></label>'
        '<label for="segnalazione-comune">Comune<select id="segnalazione-comune" name="municipality_istat_code" required><option value="">Seleziona il comune</option></select></label>'
        '<label for="segnalazione-categoria">Categoria<select id="segnalazione-categoria" name="category_id" required><option value="">Seleziona la categoria</option></select></label>'
        '<fieldset><legend>Posizione facoltativa</legend><p class="fonte">Inserisci entrambe le coordinate decimali, se le conosci.</p><div class="gruppo-coordinate"><label for="segnalazione-lat">Latitudine<input id="segnalazione-lat" name="latitude" type="number" min="-90" max="90" step="any" inputmode="decimal"></label><label for="segnalazione-lon">Longitudine<input id="segnalazione-lon" name="longitude" type="number" min="-180" max="180" step="any" inputmode="decimal"></label></div></fieldset>'
        '<label for="segnalazione-immagini">Immagini facoltative <span>(fino a 3 file, JPEG/PNG/WebP, massimo 5 MB ciascuno)</span><input id="segnalazione-immagini" name="images" type="file" accept="image/jpeg,image/png,image/webp" multiple></label><p id="gruppo-file-esito" class="fonte" aria-live="polite">Le immagini non vengono caricate o conservate in questa anteprima.</p>'
        '<p class="gruppo-consenso">Non inserire nomi, recapiti, targhe o altri dati personali. Non impostare stati o decisioni: la revisione spetta a moderatori autorizzati. La segnalazione sarà pubblicata solo dopo la verifica.</p>'
        '<button class="home-cta" type="submit">Controlla i campi</button><p id="gruppo-form-esito" class="gruppo-form-esito" role="status" aria-live="polite"></p></form>')
    scrivi_file(os.path.join(out, "gruppo-invia.html"), pagina_gruppo("", "index.html", nav_gruppo, "Invia segnalazione · Segnalazioni", corpo_invia, '<script src="gruppo.js" defer></script>'))
    indice=[]
    for r in riepilogo:
        c=r["c"]
        for folder, typ in (("avvisi", "Avviso"), ("eventi", "Evento")):
            for a in [x for x in ([x for x in carica(f"bozze/{c['slug']}.json", []) if x.get("stato")=="ok"]+contenuti(c["slug"])) if (x.get("tipo")=="eventi") == (folder=="eventi")]:
                voce = voce_ricerca(c.get("nome"), c.get("slug"), typ, a.get("titolo"), a.get("riassunto"), a.get("url"))
                if voce: indice.append(voce)
        for n in r["news"]:
            voce = voce_ricerca(c.get("nome"), c.get("slug"), n.get("fonte", "Notizia"), n.get("titolo"), "", n.get("url"))
            if voce: indice.append(voce)
    scrivi_file(os.path.join(out,"ricerca.json"),json.dumps(indice,ensure_ascii=False))
    for c in cfg:
        d=os.path.join(out,c["slug"]);os.makedirs(d,exist_ok=True)
        nav_comune=[("index.html","Oggi",False),("meteo.html","Meteo",False),("avvisi.html","Avvisi",False),("eventi.html","Eventi",False),("news.html","Notizie",False),("rifiuti.html","Rifiuti",False)]
        if not os.path.exists(os.path.join(d,"index.html")):
            scrivi_file(os.path.join(d,"index.html"),pagina("../","../index.html","Oggi",c["nome"],nav_comune,f'<h1>Oggi a {esc(c["nome"])}</h1><p class="sottotitolo">Avvisi, eventi e informazioni utili del comune.</p>{rifiuti_link(c)}<h2>Avvisi</h2><p>Al momento non ci sono avvisi pubblicati.</p><h2>Eventi</h2><p>Al momento non ci sono eventi pubblicati.</p>'))
        if not os.path.exists(os.path.join(d,"meteo.html")):
            scrivi_file(os.path.join(d,"meteo.html"),pagina("../","../index.html","Meteo",c["nome"],nav_comune,"<h1>Meteo</h1><p>Previsioni non disponibili.</p>"))
        if not os.path.exists(os.path.join(d,"avvisi.html")):
            scrivi_file(os.path.join(d,"avvisi.html"),pagina("../","../index.html","Avvisi",c["nome"],nav_comune,"<h1>Avvisi</h1><p>Al momento non ci sono avvisi pubblicati.</p>"))
        if not os.path.exists(os.path.join(d,"eventi.html")):
            scrivi_file(os.path.join(d,"eventi.html"),pagina("../","../index.html","Eventi",c["nome"],nav_comune,"<h1>Eventi</h1><p>Al momento non ci sono eventi pubblicati.</p>"))
        if not os.path.exists(os.path.join(d,"news.html")):
            scrivi_file(os.path.join(d,"news.html"),pagina("../","../index.html","Notizie",c["nome"],nav_comune,"<h1>Notizie locali</h1><p>Nessuna notizia al momento.</p>"))
        if not os.path.exists(os.path.join(d,"rifiuti.html")):
            scrivi_file(os.path.join(d,"rifiuti.html"),pagina_rifiuti("../","../index.html",c["nome"],nav_comune,c["rifiuti_url"]))
    scrivi_file(os.path.join(out, "index.html"), pagina("", "index.html", "InCittà – notizie e servizi locali", "", [("comuni.html", "Comuni", False), ("ricerca.html", "Ricerca", False), ("gruppo.html", "Segnalazioni", False)], home(riepilogo)))
    pagine_legali(out)
    print("Sito generato in", out)

if __name__ == "__main__":
    az = sys.argv[1] if len(sys.argv) > 1 else ""
    {"scopri": lambda: scopri(*sys.argv[2:]), "raccogli": raccogli, "ripara": ripara_metadati_esistenti, "genera": genera, "aggiungi": lambda: aggiungi(*sys.argv[2:])}.get(az, lambda: print(__doc__))()

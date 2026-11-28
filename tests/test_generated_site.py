import html.parser
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlsplit

import incitta


class LocalReferences(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ("href", "src", "action"):
            if attrs.get(key):
                self.references.append(attrs[key])


class GeneratedSiteTests(unittest.TestCase):
    def test_full_static_output_has_all_municipalities_and_valid_local_links(self):
        config = incitta.carica("comuni.json", {"comuni": []})["comuni"]
        with tempfile.TemporaryDirectory(prefix="incitta-static-check-") as tmp:
            incitta.genera(out_dir=tmp, dati_meteo_fn=lambda _comune: None)
            out = Path(tmp)
            for route in ("index.html", "comuni.html", "ricerca.html", "gruppo.html", "credits.html", "privacy.html", "cookie.html", "gruppo-invia.html", "gruppo-dettaglio.html"):
                self.assertTrue((out / route).is_file(), route)
            for comune in config:
                for route in ("index.html", "avvisi.html", "eventi.html", "news.html", "meteo.html", "rifiuti.html"):
                    self.assertTrue((out / comune["slug"] / route).is_file(), f"{comune['slug']}/{route}")
            pages = list(out.rglob("*.html"))
            self.assertGreaterEqual(len(pages), 6 * len(config))
            broken = []
            for page in pages:
                parser = LocalReferences()
                parser.feed(page.read_text(encoding="utf-8"))
                for ref in parser.references:
                    parsed = urlsplit(ref)
                    if parsed.scheme or parsed.netloc or not parsed.path:
                        continue
                    dest = (page.parent / parsed.path).resolve()
                    if not dest.exists():
                        broken.append(f"{page.relative_to(out)} -> {ref}")
            self.assertEqual(broken, [])
            home = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn('fetchpriority="high"', home)
            self.assertIn('assets/lago-maggiore-hero.webp', home)
            self.assertTrue((out / "assets/lago-maggiore-hero.webp").is_file())


if __name__ == "__main__":
    unittest.main()

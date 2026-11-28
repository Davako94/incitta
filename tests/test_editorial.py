import unittest

import incitta


class EditorialMetadataTests(unittest.TestCase):
    def test_article_uses_og_title_and_published_time(self):
        page = '''<html><head>
        <meta name="description" content="This is a summary, not the title">
        <meta property="og:title" content="Titolo vero della notizia">
        <meta property="article:published_time" content="2026-11-26T10:30:00+01:00">
        <meta property="article:modified_time" content="2026-11-28T10:30:00+01:00">
        <title>Fallback browser title</title></head><body><p>Introductory summary</p></body></html>'''
        result = incitta.estrai_metadati_articolo(page)
        self.assertEqual(result["titolo"], "Titolo vero della notizia")
        self.assertEqual(result["data"], "2026-11-26")

    def test_html_title_is_fallback_but_description_never_is(self):
        page = '<meta name="description" content="Estratto lungo"><title>Pagina locale | Sito</title>'
        result = incitta.estrai_metadati_articolo(page)
        self.assertEqual(result["titolo"], "Pagina locale | Sito")
        self.assertEqual(result["data"], "")

    def test_date_sources_and_event_date(self):
        page = '''<meta name="datePublished" content="not-a-date">
        <script type="application/ld+json">{"@type":"NewsArticle","datePublished":"2026-11-20T08:00:00Z"}</script>
        <script type="application/ld+json">{"@type":"Event","startDate":"2026-12-05T20:00:00+01:00"}</script>
        <time datetime="2026-11-21">21 novembre</time>'''
        result = incitta.estrai_metadati_articolo(page)
        self.assertEqual(result["data"], "2026-11-20")
        self.assertEqual(result["data_evento"], "2026-12-05")

    def test_untrusted_and_ambiguous_dates_are_rejected(self):
        for value in ("2026-02-31", "yesterday", "2026-11", ""):
            with self.subTest(value=value):
                self.assertEqual(incitta.normalizza_data_articolo(value), "")

    def test_news_categories_and_priority(self):
        expected = {
            "Un incidente stradale con feriti": "incidenti",
            "Nuove regole del traffico e viabilità": "strade",
            "Nuovo ambulatorio e servizi sanitari": "salute",
            "Azienda annuncia nuove assunzioni": "lavoro",
            "Studenti e scuola in festa": "scuola",
            "Il Varese vince la partita": "sport",
            "Concerto e festival in piazza": "eventi",
            "Allagamento nel parco dopo il temporale": "ambiente",
            "Carabinieri arrestano il responsabile del furto": "cronaca",
            "Il sindaco presenta i nuovi servizi comunali": "comune",
        }
        for title, category in expected.items():
            with self.subTest(title=title):
                self.assertEqual(incitta.classifica_categoria_news(title)["id"], category)
        self.assertIsNone(incitta.classifica_categoria_news("Una notizia senza argomento riconoscibile"))

    def test_unclassified_notice_is_neutral_and_news_has_no_excerpt(self):
        self.assertEqual(incitta.indovina_tipo("Aggiornamento informativo generico"), "avviso")
        rendered = incitta.notizia({
            "titolo": "Titolo sintetico", "fonte": "Testata", "url": "https://example.org/a",
            "data": "", "riassunto": "Un riassunto che non deve essere mostrato",
        })
        self.assertIn("Titolo sintetico", rendered)
        self.assertIn("Testata", rendered)
        self.assertNotIn("riassunto", rendered)
        self.assertNotIn("Pubblicato il", rendered)


if __name__ == "__main__":
    unittest.main()

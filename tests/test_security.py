import unittest
from pathlib import Path

import incitta


class OutputSafetyTests(unittest.TestCase):
    def test_only_absolute_http_urls_are_accepted(self):
        self.assertEqual(incitta.url_http_sicuro("https://example.com/a"), "https://example.com/a")
        self.assertEqual(incitta.url_http_sicuro("http://example.com/a"), "http://example.com/a")
        for value in (
            "javascript:alert(1)",
            "data:text/html,<script>alert(1)</script>",
            "file:///C:/Windows/win.ini",
            "https://user:password@example.com/",
            "https://example.com/\njavascript:alert(1)",
            "https://example.com:99999/",
            "https://example.com/" + "a" * 2050,
            "//example.com/path",
        ):
            with self.subTest(value=value[:80]):
                self.assertEqual(incitta.url_http_sicuro(value), "")
        with self.assertRaises(ValueError):
            incitta.scarica("file:///C:/Windows/win.ini")
        with self.assertRaises(ValueError):
            incitta.aggiungi("../escape", "https://example.com", "Titolo")

    def test_slug_and_date_validation(self):
        self.assertTrue(incitta.slug_sicuro("lonate-ceppino"))
        for value in ("../admin", "Città", "lonate_ceppino", "", "a" * 81):
            with self.subTest(value=value):
                self.assertFalse(incitta.slug_sicuro(value))
        self.assertEqual(incitta.data_iso_sicura("2026-11-28"), "2026-11-28")
        self.assertEqual(incitta.data_iso_sicura("2026-02-31"), "")
        self.assertEqual(incitta.data_iso_sicura("<script>"), "")

    def test_search_records_are_bounded_and_have_safe_urls(self):
        row = incitta.voce_ricerca(
            "Comune", "comune", "Notizia", "Titolo" * 100, "Testo" * 2000,
            "javascript:alert(1)",
        )
        self.assertIsNotNone(row)
        self.assertEqual(len(row["titolo"]), incitta.MAX_SEARCH_TITLE)
        self.assertEqual(len(row["testo"]), incitta.MAX_SEARCH_TEXT)
        self.assertEqual(row["url"], "")
        self.assertIsNone(incitta.voce_ricerca("Comune", "../escape", "News", "Titolo", "", "https://example.com"))

    def test_news_renderer_keeps_external_markup_as_text(self):
        payload = '<img src=x onerror="alert(1)">'
        rendered = incitta.notizia({
            "titolo": payload,
            "fonte": "Fonte",
            "url": "javascript:alert(1)",
            "data": "2026-02-31",
        })
        self.assertNotIn("<img", rendered)
        self.assertNotIn('href="javascript:', rendered)
        self.assertIn("&lt;img", rendered)
        self.assertNotIn("data non", rendered)
        self.assertNotIn("2026-02-31", rendered)

    def test_notice_renderer_escapes_type_title_and_summary(self):
        payload = '<svg onload="alert(1)">'
        rendered = incitta.scheda({
            "tipo": payload,
            "titolo": payload,
            "riassunto": '</p><script>alert(1)</script>',
            "fonte": "Comune",
            "url": "data:text/html,attack",
            "data": "<script>",
            "trovata": "2026-11-28",
        })
        self.assertNotIn("<svg", rendered)
        self.assertNotIn("<script>", rendered)
        self.assertNotIn('href="data:', rendered)
        self.assertIn("&lt;svg", rendered)
        self.assertIn("&lt;/p&gt;&lt;script&gt;", rendered)

    def test_weather_api_text_is_escaped_before_html_output(self):
        payload = "<script>alert(1)</script>"
        weather = {
            "current": {
                "time": "2026-11-28T12:00", "weather_code": 0, "is_day": 1,
                "temperature_2m": 10, "apparent_temperature": 9,
                "wind_speed_10m": 3, "relative_humidity_2m": payload,
            },
            "hourly": {
                "time": ["2026-11-28T12:00"], "weather_code": [0],
                "is_day": [1], "temperature_2m": [10],
                "precipitation_probability": [0],
            },
            "daily": {
                "time": ["2026-11-28"], "weather_code": [0],
                "temperature_2m_min": [5], "temperature_2m_max": [12],
                "precipitation_probability_max": [0],
                "sunrise": [payload], "sunset": ["18:00"],
            },
        }
        import meteo
        rendered = meteo.pagina_meteo({"nome": "Comune"}, weather)
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)

    def test_search_javascript_uses_dom_text_and_url_validation(self):
        self.assertNotIn("innerHTML", incitta.RICERCA_JS)
        self.assertIn("document.createElement", incitta.RICERCA_JS)
        self.assertIn("textContent", incitta.RICERCA_JS)
        self.assertIn("new URL(value)", incitta.RICERCA_JS)
        self.assertIn("https:", incitta.RICERCA_JS)

    def test_cloudflare_headers_are_restrictive_and_copied_to_output(self):
        root = Path(incitta.BASE)
        headers = (root / "_headers").read_text(encoding="utf-8")
        self.assertIn("Content-Security-Policy:", headers)
        self.assertIn("script-src 'self'", headers)
        self.assertIn("object-src 'none'", headers)
        self.assertIn('"_headers"', (root / "incitta.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

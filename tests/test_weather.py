import datetime as dt
import unittest

import meteo


class LocalWeatherTests(unittest.TestCase):
    def test_local_day_and_night_use_sunrise_and_sunset(self):
        data = {"daily": {"sunrise": ["2026-06-15T05:35"], "sunset": ["2026-06-15T21:15"]}}
        self.assertTrue(meteo.notte_locale(data, dt.datetime(2026, 6, 15, 4, 30)))
        self.assertFalse(meteo.notte_locale(data, dt.datetime(2026, 6, 15, 13, 0)))
        self.assertTrue(meteo.notte_locale(data, dt.datetime(2026, 6, 15, 22, 0)))

    def test_windows_timezone_fallback_observes_cet_and_cest(self):
        self.assertEqual(meteo._fuso_roma(dt.date(2026, 1, 15)).utcoffset(None), dt.timedelta(hours=1))
        self.assertEqual(meteo._fuso_roma(dt.date(2026, 7, 15)).utcoffset(None), dt.timedelta(hours=2))


if __name__ == "__main__":
    unittest.main()

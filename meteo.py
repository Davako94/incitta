"""Meteo per InCittà (dati Open-Meteo): icone SVG, riquadro e pagina di dettaglio."""
import json, html, datetime as dt, urllib.request, calendar
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
esc = html.escape
GIORNI = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]
NUVOLA = '<path d="M14 38h20a9 9 0 0 0 .8-18A12 12 0 0 0 11 24a7 7 0 0 0 3 14z" fill="#9AA7B5"/>'
SOLE = '<circle cx="24" cy="24" r="9" fill="#F5B800"/><g stroke="#F5B800" stroke-width="3" stroke-linecap="round"><path d="M24 5v5M24 38v5M5 24h5M38 24h5M11 11l3 3M34 34l3 3M37 11l-3 3M11 37l3-3"/></g>'
LUNA = '<path d="M31 7A17 17 0 1 0 41 33 14 14 0 0 1 31 7z" fill="#5B6FA8"/>'
PIOGGIA = '<g stroke="#3B82F6" stroke-width="3" stroke-linecap="round"><path d="M17 41l-2 4M25 41l-2 4M33 41l-2 4"/></g>'
NEVE = '<g fill="#7DB8F0"><circle cx="16" cy="43" r="2"/><circle cx="25" cy="43" r="2"/><circle cx="34" cy="43" r="2"/></g>'
LAMPO = '<path d="M26 33l-6 8h5l-2 6 8-9h-5z" fill="#F5B800"/>'
NEBBIA = '<g stroke="#9AA7B5" stroke-width="3" stroke-linecap="round"><path d="M10 18h28M8 26h32M12 34h24"/></g>'
DESC = {"sereno": "Sereno", "poco": "Poco nuvoloso", "coperto": "Nuvoloso", "nebbia": "Nebbia", "pioggia": "Pioggia", "neve": "Neve", "temporale": "Temporale"}

def _fuso_roma(data, ora=12):
    """Carica il fuso IANA o applica le regole CET/CEST senza dipendenze extra."""
    try:
        return ZoneInfo("Europe/Rome")
    except ZoneInfoNotFoundError:  # Windows installs often have no bundled tzdata.
        def ultima_domenica(mese):
            ultimo = calendar.monthrange(data.year, mese)[1]
            giorno = dt.date(data.year, mese, ultimo)
            return ultimo - ((giorno.weekday() + 1) % 7)
        inizio, fine = ultima_domenica(3), ultima_domenica(10)
        estiva = (data.month > 3 and data.month < 10) or (data.month == 3 and (data.day > inizio or (data.day == inizio and ora >= 2))) or (data.month == 10 and (data.day < fine or (data.day == fine and ora < 3)))
        return dt.timezone(dt.timedelta(hours=2 if estiva else 1), "CEST" if estiva else "CET")


def notte_locale(dm, adesso=None):
    """Usa alba/tramonto locale del comune, con fallback CET/CEST privo di dipendenze."""
    adesso = adesso or dt.datetime.now(dt.timezone.utc)
    zona = _fuso_roma(adesso.date(), adesso.hour)
    now = adesso.replace(tzinfo=zona) if adesso.tzinfo is None else adesso.astimezone(zona)
    daily = dm.get("daily", {})
    for key in ("sunrise", "sunset"):
        values = daily.get(key) or []
        if not values: break
    else:
        try:
            sunrise = dt.datetime.fromisoformat(str(daily["sunrise"][0]).replace("Z", "+00:00"))
            sunset = dt.datetime.fromisoformat(str(daily["sunset"][0]).replace("Z", "+00:00"))
            if sunrise.tzinfo is None: sunrise = sunrise.replace(tzinfo=_fuso_roma(sunrise.date(), sunrise.hour))
            if sunset.tzinfo is None: sunset = sunset.replace(tzinfo=_fuso_roma(sunset.date(), sunset.hour))
            sunrise, sunset = sunrise.astimezone(zona), sunset.astimezone(zona)
            if sunrise.date() == now.date() and sunset.date() == now.date():
                return not (sunrise <= now < sunset)
        except (ValueError, TypeError, IndexError):
            pass
    return now.hour < 7 or now.hour >= 20

def classe_condizione(dm):
    return tipo(int(dm.get("current", {}).get("weather_code", 3)))

def tipo(code):
    if code == 0: return "sereno"
    if code in (1, 2): return "poco"
    if code in (45, 48): return "nebbia"
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82): return "pioggia"
    if code in (71, 73, 75, 77, 85, 86): return "neve"
    if code >= 95: return "temporale"
    return "coperto"

def icona(code, giorno=1, px=48):
    t = tipo(code); astro = SOLE if giorno else LUNA
    corpo = {"sereno": astro,
             "poco": f'<g transform="translate(0 -2) scale(.62)">{astro}</g><g transform="translate(5 6) scale(.85)">{NUVOLA}</g>',
             "coperto": NUVOLA, "nebbia": NEBBIA, "pioggia": NUVOLA + PIOGGIA,
             "neve": NUVOLA + NEVE, "temporale": NUVOLA + LAMPO}[t]
    return f'<svg viewBox="0 0 48 48" width="{px}" height="{px}" role="img" aria-label="{DESC[t]}">{corpo}</svg>'

def dati_meteo(c):
    try:
        url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
               "&current=temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code,is_day"
               "&hourly=temperature_2m,weather_code,precipitation_probability,is_day"
               "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset"
               "&timezone=Europe%%2FRome&forecast_days=7" % (c["lat"], c["lon"]))
        return json.loads(urllib.request.urlopen(url, timeout=10).read())
    except Exception:
        return None

def riquadro_meteo(dm):
    a, d = dm["current"], dm["daily"]
    notte = notte_locale(dm)
    classe = f'meteo-{classe_condizione(dm)}' + (" meteo-notte" if notte else "")
    return (f'<a class="meteo-card meteo-panorama {classe}" href="meteo.html">{icona(a["weather_code"], not notte, 56)}<span><b>{round(a["temperature_2m"])}°</b> {DESC[tipo(a["weather_code"])]}<br>'
            f'<small>Oggi {round(d["temperature_2m_min"][0])}°/{round(d["temperature_2m_max"][0])}°, pioggia {d["precipitation_probability_max"][0]}%. Tocca per i dettagli.</small></span></a>')

def pagina_meteo(c, dm):
    if not dm: return f'<h1>Meteo a {esc(c["nome"])}</h1><p>Meteo non disponibile al momento. Riprova più tardi.</p>'
    a, h, d = dm["current"], dm["hourly"], dm["daily"]
    notte = notte_locale(dm)
    classe = f'meteo-{classe_condizione(dm)}' + (" meteo-notte" if notte else "")
    ora = a["time"][:13] + ":00"; i = h["time"].index(ora) if ora in h["time"] else 0
    ore = "".join(f'<li class="ora"><b>{esc(str(h["time"][k])[11:16])}</b>{icona(h["weather_code"][k], h["is_day"][k], 40)}<span>{round(h["temperature_2m"][k])}°</span><small>{round(h["precipitation_probability"][k] or 0)}%</small></li>'
                  for k in range(i, min(i + 24, len(h["time"])), 2))
    giorni = "".join(f'<li class="giorno"><b>{GIORNI[dt.date.fromisoformat(str(d["time"][k])[:10]).weekday()]} {esc(str(d["time"][k])[8:10])}</b>{icona(d["weather_code"][k], 1, 36)}<span>{round(d["temperature_2m_min"][k])}°/{round(d["temperature_2m_max"][k])}°</span><small>pioggia {round(d["precipitation_probability_max"][k] or 0)}%</small></li>'
                     for k in range(len(d["time"])))
    return (f'<h1>Meteo a {esc(c["nome"])}</h1>'
            f'<div class="attuale meteo-panorama {classe}">{icona(a["weather_code"], not notte, 80)}<div><span class="grande">{round(a["temperature_2m"])}°</span> {DESC[tipo(a["weather_code"])]}'
            f'<p>Percepita {round(a["apparent_temperature"])}°, vento {round(a["wind_speed_10m"])} km/h, umidità {esc(str(a["relative_humidity_2m"]))}%</p>'
            f'<p>Alba {esc(str(d["sunrise"][0])[11:16])}, tramonto {esc(str(d["sunset"][0])[11:16])}</p></div></div>'
            f'<h2>Prossime ore</h2><ul class="ore">{ore}</ul><h2>Prossimi giorni</h2><ul class="giorni">{giorni}</ul>'
            f'<p class="fonte">Aggiornato alle {esc(str(a["time"])[11:16])}. <a href="https://open-meteo.com/">Weather data by Open-Meteo.com</a></p>')

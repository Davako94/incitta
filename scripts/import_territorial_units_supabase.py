"""Dry-run-first importer for the checked-in ISTAT territorial registry.

Requires only the Python standard library. It never runs unless --apply is passed.
For --apply, provide SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY to this process.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "dati" / "territoriali" / "comuni-italiani.json"
COMUNI = ROOT / "comuni.json"
PAGE_SIZE = 500
CHUNK_SIZE = 200


def load_payload() -> list[dict]:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    towns = registry["territorial_units"]
    if len(towns) != 7894 or len({t["istat_code"] for t in towns}) != 7894:
        raise ValueError("Il registro deve contenere 7.894 codici ISTAT univoci")
    current = json.loads(COMUNI.read_text(encoding="utf-8"))["comuni"]
    by_code = {row["istat_code"]: row for row in current}
    if len(by_code) != 136:
        raise ValueError(f"comuni.json contiene {len(by_code)} comuni con codice ISTAT, attesi 136")
    registry_codes = {town["istat_code"] for town in towns}
    if not set(by_code).issubset(registry_codes):
        raise ValueError("Uno o più comuni attivi di comuni.json non hanno corrispondenza ISTAT nel registro nazionale")

    rows: dict[str, dict] = {}
    for town in towns:
        code = town["istat_code"]
        active = by_code.get(code)
        if active is not None and active["slug"] != town.get("slug") and town.get("slug") not in (None, active["slug"]):
            raise ValueError(f"Slug in conflitto per ISTAT {code}")
        rows[code] = {
            "istat_code": code, "unit_type": "municipality", "name": town["name"],
            "slug": active["slug"] if active else town.get("slug"),
            "parent_istat_code": town["province_code"],
            "status": "suppressed" if town.get("territorial_status") == "suppressed" else "active",
            "previous_istat_code": town.get("previous_istat_code"),
            "valid_from": town.get("valid_from"),
            "latitude": town.get("latitude") if town.get("coordinates_status") == "verified" else None,
            "longitude": town.get("longitude") if town.get("coordinates_status") == "verified" else None,
            "coordinates_source": town.get("coordinates_source"),
            "coordinates_method": town.get("coordinates_method"),
            "coordinates_status": "verified" if town.get("coordinates_status") == "verified" else "unverified",
            "coordinates_verified": town.get("coordinates_status") == "verified",
            "is_active_in_incitta": bool(active) or bool(town.get("is_active_in_incitta")),
            "source_id": town.get("source_id"),
        }

    regions: dict[str, str] = {}
    provinces: dict[str, tuple[str, str]] = {}
    for town in towns:
        regions[town["region_code"]] = town["region_name"]
        provinces[town["province_code"]] = (town["province_name"], town["region_code"])
    for code, name in regions.items():
        rows[code] = {"istat_code": code, "unit_type": "region", "name": name, "status": "active", "coordinates_status": "unverified", "coordinates_verified": False, "is_active_in_incitta": False}
    for code, (name, parent) in provinces.items():
        rows[code] = {"istat_code": code, "unit_type": "province", "name": name, "parent_istat_code": parent, "status": "active", "coordinates_status": "unverified", "coordinates_verified": False, "is_active_in_incitta": False}
    if (len(regions), len(provinces)) != (20, 110):
        raise ValueError(f"Gerarchia inattesa: {len(regions)} regioni, {len(provinces)} province/UTS")
    order = {"region": 0, "province": 1, "municipality": 2}
    return sorted(rows.values(), key=lambda row: (order[row["unit_type"]], row["istat_code"]))


class Rest:
    def __init__(self, url: str, key: str):
        self.base = url.rstrip("/") + "/rest/v1/territorial_units"
        self.key = key

    def request(self, method: str, query: str = "", body=None, prefer: str | None = None):
        url = self.base + ("?" + query if query else "")
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {"apikey": self.key, "Authorization": "Bearer " + self.key, "Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if prefer:
            headers["Prefer"] = prefer
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:1000]
            raise RuntimeError(f"Supabase HTTP {exc.code}: {detail}") from None

    def existing(self) -> dict[str, dict]:
        result = {}
        for start in range(0, 12000, PAGE_SIZE):
            query = urllib.parse.urlencode({"select": "istat_code,slug,is_active_in_incitta,latitude,longitude,coordinates_status,coordinates_verified,coordinates_source,coordinates_method", "istat_code": "not.is.null", "order": "istat_code.asc", "limit": str(PAGE_SIZE), "offset": str(start)})
            page = json.loads(self.request("GET", query))
            for row in page:
                result[row["istat_code"]] = row
            if len(page) < PAGE_SIZE:
                break
        return result

    def upsert(self, rows: list[dict]):
        query = urllib.parse.urlencode({"on_conflict": "istat_code"})
        for offset in range(0, len(rows), CHUNK_SIZE):
            self.request("POST", query, rows[offset:offset + CHUNK_SIZE], "resolution=merge-duplicates,return=minimal")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="scrive sul progetto Supabase indicato dalle variabili d'ambiente")
    args = parser.parse_args()
    try:
        rows = load_payload()
        if not args.apply:
            print(f"Dry run: {len(rows)} unità (20 regioni, 110 province/UTS, 7.894 comuni); nessuna connessione o scrittura.")
            print("136 comuni attivi e i relativi slug esistenti saranno mantenuti; coordinate non verificate resteranno tali.")
            return 0
        url = os.environ.get("SUPABASE_URL", "").strip()
        key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        if not url.startswith("https://") or not key:
            raise ValueError("Servono SUPABASE_URL HTTPS e SUPABASE_SERVICE_ROLE_KEY nel solo ambiente server")
        rest = Rest(url, key)
        existing = rest.existing()
        for row in rows:
            old = existing.get(row["istat_code"])
            if old:
                if not row.get("slug"):
                    row["slug"] = old.get("slug")
                row["is_active_in_incitta"] = bool(row.get("is_active_in_incitta") or old.get("is_active_in_incitta"))
                if old.get("coordinates_verified"):
                    for field in ("latitude", "longitude", "coordinates_status", "coordinates_verified", "coordinates_source", "coordinates_method"):
                        row[field] = old.get(field)
        rest.upsert(rows)
        print(f"Import completato: {len(rows)} unità elaborate; nessuna credenziale è stata stampata.")
        return 0
    except (OSError, KeyError, TypeError, ValueError, RuntimeError) as exc:
        print(f"Errore import: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

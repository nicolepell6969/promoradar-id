"""Scraper for LinkAja's public promo feed.

linkaja.id/promo loads its promo cards client-side from a public, unauthenticated
JSON endpoint: GET https://www.linkaja.id/promo/load_data/<offset>, one page
of results per offset, starting at 0, stopping once a page comes back empty.
"""
from __future__ import annotations

import requests

from .base import Promo, strip_html

LIST_URL = "https://www.linkaja.id/promo"
API_URL = "https://www.linkaja.id/promo/load_data/{offset}"
HEADERS = {
    "User-Agent": "promoradar-id/1.0 (+https://github.com/; aggregates public promo pages)",
}
MAX_PAGES = 50  # safety cap so a server bug can't loop forever


def parse_page(items: list[dict]) -> list[Promo]:
    promos = []
    for item in items:
        name = (item.get("promo_name") or "").strip()
        if not name:
            continue
        start = item.get("start_date", "")
        end = item.get("expire_date", "")
        period = f"{start} s/d {end}".strip(" s/d") if (start or end) else ""
        detail = strip_html(item.get("promo_terms"))
        promos.append(
            Promo(
                source="linkaja",
                merchant="LinkAja",
                title=name,
                detail=detail,
                period=period,
                url=LIST_URL,
            )
        )
    return promos


def fetch() -> list[Promo]:
    promos: list[Promo] = []
    for offset in range(MAX_PAGES):
        resp = requests.get(API_URL.format(offset=offset), headers=HEADERS, timeout=30)
        resp.raise_for_status()
        items = resp.json()
        if not items:
            break
        promos.extend(parse_page(items))
    return promos

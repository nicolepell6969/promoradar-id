"""Scraper for GoPay's public promo page (gopay.co.id/promo).

The page is a Nuxt SSR app: it embeds its full server-rendered state as a
giant JSON array in a `<script id="__NUXT_DATA__" type="application/json">`
tag. Nuxt's payload format de-duplicates values by storing them once in that
array and referencing them elsewhere by integer index, e.g. a promo object's
`"title": 464` field means "the actual title string lives at data[464]".

We don't need Nuxt's full devalue/reviver algorithm here — the specific
fields we care about (title, brand_name, dates, terms) are always simple
index references to a primitive string, one level deep, so a single-step
lookup is enough. No login, no JS execution: one plain GET request.
"""
from __future__ import annotations

import html as html_lib
import json
import re

import requests

from .base import Promo, strip_html

URL = "https://gopay.co.id/promo"
HEADERS = {
    "User-Agent": "promoradar-id/1.0 (+https://github.com/; aggregates public promo pages)",
}

_NUXT_DATA_RE = re.compile(
    r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', re.S
)


def _extract_nuxt_payload(html: str) -> list:
    match = _NUXT_DATA_RE.search(html)
    if not match:
        raise ValueError("__NUXT_DATA__ payload not found in GoPay promo page")
    return json.loads(match.group(1))


def _resolve(data: list, idx) -> object:
    """One-step index lookup into the Nuxt payload array."""
    if isinstance(idx, int) and 0 <= idx < len(data):
        return data[idx]
    return idx


def parse(html: str) -> list[Promo]:
    data = _extract_nuxt_payload(html)

    promos: list[Promo] = []
    for entry in data:
        if not isinstance(entry, dict):
            continue
        if not {"terms", "brand_name", "title"} <= entry.keys():
            continue  # not a promo-shaped object

        title = _resolve(data, entry.get("title"))
        brand = _resolve(data, entry.get("brand_name"))
        if not isinstance(title, str) or not isinstance(brand, str):
            continue
        title = html_lib.unescape(title)
        brand = html_lib.unescape(brand)

        start_date = _resolve(data, entry.get("start_date"))
        end_date = _resolve(data, entry.get("end_date"))
        period = ""
        if isinstance(start_date, str) and isinstance(end_date, str):
            period = f"{start_date} s/d {end_date}"

        terms_html = _resolve(data, entry.get("terms"))
        detail = strip_html(terms_html) if isinstance(terms_html, str) else ""

        slug = _resolve(data, entry.get("slug"))
        url = f"{URL}/{slug}" if isinstance(slug, str) else URL

        promos.append(
            Promo(
                source="gopay",
                merchant=brand,
                title=title,
                detail=detail,
                period=period,
                url=url,
            )
        )

    return promos


def fetch() -> list[Promo]:
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return parse(resp.text)

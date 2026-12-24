"""Shared types and helpers for promo sources."""
from __future__ import annotations

import hashlib
import html
import re
from dataclasses import dataclass, field


def strip_html(raw: str | None, max_len: int | None = 600) -> str:
    """Collapse an HTML fragment down to plain, whitespace-normalized text."""
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if max_len is not None and len(text) > max_len:
        text = text[: max_len - 3] + "..."
    return text


@dataclass
class Promo:
    """A single normalized promo/voucher/cashback entry."""

    source: str          # e.g. "gopay", "linkaja"
    merchant: str        # the brand the promo is for, e.g. "tiket.com"
    title: str           # short promo headline / category
    detail: str          # longer human-readable description
    period: str          # free-text validity period, as published by the source
    url: str             # link back to the source page
    id: str = field(init=False)

    def __post_init__(self) -> None:
        raw = "|".join([self.source, self.merchant, self.title, self.detail, self.period])
        self.id = f"{self.source}-{hashlib.sha1(raw.encode('utf-8')).hexdigest()[:16]}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "source": self.source,
            "merchant": self.merchant,
            "title": self.title,
            "detail": self.detail,
            "period": self.period,
            "url": self.url,
        }

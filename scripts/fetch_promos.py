#!/usr/bin/env python3
"""Pull promos from every configured source, publish a dashboard snapshot,
and notify Telegram about anything new since the last run.

Run unattended, e.g. from a scheduled GitHub Actions workflow.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sources import gopay, linkaja  # noqa: E402
from sources.base import Promo  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DOCS_DATA_PATH = ROOT / "docs" / "data" / "latest.json"
STATE_PATH = ROOT / "scripts" / "state.json"

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

SOURCES = {
    "gopay": gopay.fetch,
    "linkaja": linkaja.fetch,
}


def load_state() -> dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"known_ids": []}


def save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def send_telegram(text: str) -> None:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram belum dikonfigurasi, lewati notifikasi.", file=sys.stderr)
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(
            url,
            data={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": text,
                "parse_mode": "Markdown",
                "disable_web_page_preview": True,
            },
            timeout=15,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"Gagal mengirim notifikasi Telegram: {exc}", file=sys.stderr)


def format_alert(p: Promo) -> str:
    lines = [f"🎁 *Promo Baru — {p.merchant}*", p.title]
    if p.period:
        lines.append(f"Periode: {p.period}")
    if p.detail:
        snippet = p.detail if len(p.detail) <= 300 else p.detail[:297] + "..."
        lines.append(snippet)
    lines.append(p.url)
    return "\n".join(lines)


def main() -> int:
    DOCS_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)

    all_promos: list[Promo] = []
    errors: list[str] = []
    for name, fetch_fn in SOURCES.items():
        try:
            promos = fetch_fn()
            print(f"[{name}] {len(promos)} promo diambil")
            all_promos.extend(promos)
        except (requests.RequestException, ValueError) as exc:
            msg = f"[{name}] gagal diambil: {exc}"
            print(msg, file=sys.stderr)
            errors.append(msg)

    if not all_promos:
        print("Tidak ada promo yang berhasil diambil dari sumber manapun.", file=sys.stderr)
        return 1

    # de-dupe by id (same merchant+title+detail+period hashes identically)
    seen_ids: set[str] = set()
    unique_promos: list[Promo] = []
    for p in all_promos:
        if p.id not in seen_ids:
            seen_ids.add(p.id)
            unique_promos.append(p)

    snapshot = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "sources": list(SOURCES.keys()),
        "count": len(unique_promos),
        "errors": errors,
        "promos": [p.to_dict() for p in unique_promos],
    }
    DOCS_DATA_PATH.write_text(
        json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Menulis {len(unique_promos)} promo ke {DOCS_DATA_PATH}")

    state = load_state()
    known_ids = set(state.get("known_ids", []))
    new_promos = [p for p in unique_promos if p.id not in known_ids]

    # First run (empty state): don't blast a notification for every existing
    # promo, just baseline the state silently.
    is_first_run = not known_ids
    if not is_first_run:
        for p in new_promos:
            send_telegram(format_alert(p))

    state["known_ids"] = list(seen_ids)[:2000]
    save_state(state)

    print(f"{len(new_promos)} promo baru" + (" (baseline run, tidak dikirim)" if is_first_run else ", notifikasi terkirim."))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from sources import gopay, linkaja  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_gopay_parse_real_page():
    html = (FIXTURES / "gopay_promo.html").read_text(encoding="utf-8")
    promos = gopay.parse(html)
    assert len(promos) >= 10, "expected many promo entries from the real gopay NUXT payload"
    assert all(p.source == "gopay" for p in promos)
    assert all(p.merchant for p in promos)
    assert all(p.title for p in promos)
    # dates and terms should have been resolved into real text, not left as indices
    assert any(p.period for p in promos)
    assert any(p.detail for p in promos)
    assert all(not p.detail.startswith("<") for p in promos)  # HTML tags stripped
    tiket = next(p for p in promos if p.merchant == "Tiket")
    assert "tiket" in tiket.title.lower()
    assert tiket.url.startswith("https://gopay.co.id/promo/")


def test_gopay_missing_nuxt_payload_raises():
    import pytest

    with pytest.raises(ValueError):
        gopay.parse("<html><body>no payload here</body></html>")


def test_linkaja_parse_real_page():
    items = json.loads((FIXTURES / "linkaja_page0.json").read_text(encoding="utf-8"))
    promos = linkaja.parse_page(items)
    assert len(promos) == len(items)
    assert all(p.source == "linkaja" for p in promos)
    assert all(p.merchant == "LinkAja" for p in promos)
    assert promos[0].title == items[0]["promo_name"]
    # HTML tags must be stripped from the detail text
    assert "<p>" not in promos[0].detail
    assert "<strong>" not in promos[0].detail


def test_strip_html():
    from sources.base import strip_html

    assert strip_html("<p>Hello <strong>world</strong></p>") == "Hello world"
    assert strip_html(None) == ""
    assert strip_html("") == ""
    assert strip_html("a" * 700, max_len=10) == "aaaaaaa..."


def test_promo_to_dict_has_stable_id():
    from sources.base import Promo

    p1 = Promo(source="gopay", merchant="X", title="T", detail="D", period="P", url="u")
    p2 = Promo(source="gopay", merchant="X", title="T", detail="D", period="P", url="different-url")
    assert p1.id == p2.id  # id ignores url, only content fields
    d = p1.to_dict()
    assert set(d.keys()) == {"id", "source", "merchant", "title", "detail", "period", "url"}

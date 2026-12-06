"""lookup_places --spend billed Google outside every cap.

nyc-deals, omakase, nyc-restaurants and nyc-eats bill one Google account, and the
free allowance is per SKU per account. nyc-eats already spends its Text Search Pro
allowance to the 950 cap, so an uncounted lookup here could tip a month into a
bill. Each lookup is now counted in the shared ledger first, under the same SKU
name nyc-eats uses, and the cap refuses it without sending.
"""
import io
import json
import os
from pathlib import Path

import pytest

import scripts.lookup_places as L
from deals import google_ledger as G


def _counts():
    p = Path(os.environ["NYC_GOOGLE_LEDGER"])
    return json.loads(p.read_text(encoding="utf-8"))["months"][G.billing_month()]


def test_a_lookup_is_counted_before_it_is_sent(monkeypatch):
    seen = []

    def fake_open(req, timeout):
        seen.append(_counts()["text_search_pro"])
        return io.BytesIO(b'{"places": []}')

    monkeypatch.setattr(L.urllib.request, "urlopen", fake_open)
    assert L.search("Le Bernardin", "155 W 51st St", "k") is None
    assert seen == [1]


def test_at_the_cap_nothing_is_sent(monkeypatch):
    p = Path(os.environ["NYC_GOOGLE_LEDGER"])
    p.write_text(json.dumps({"months": {G.billing_month(): {"text_search_pro": G.CAP}}}), encoding="utf-8")
    monkeypatch.setattr(L.urllib.request, "urlopen", lambda *a, **k: pytest.fail("sent past the cap"))
    with pytest.raises(G.QuotaExhausted):
        L.search("Le Bernardin", "155 W 51st St", "k")
    assert _counts() == {"text_search_pro": G.CAP}


def test_the_sku_is_the_one_nyc_eats_counts():
    # nyc-eats' ledger.KNOWN_SKUS names it so; a different spelling would get its own cap.
    assert L.SKU == "text_search_pro" and L.SKU in G.KNOWN_SKUS

import asyncio
import json

import pytest

from chatbotbsi import aggregator, guard, reseller, tools
from chatbotbsi.relay import Relay
from chatbotbsi.bot import Conversation
from chatbotbsi.marketplace import MockMarketplace


def run(name, args, channel="shopee", buyer="buyer-1"):
    content, is_error = tools.execute(MockMarketplace(), channel, buyer, name, args)
    return json.loads(content), is_error


def test_stock_per_channel():
    assert run("check_stock", {"sku": "BSI-TB-750"})[0]["stock"] == 0
    assert run("check_stock", {"sku": "BSI-TB-750"}, channel="tiktok")[0]["stock"] == 7


def test_order_of_other_buyer_hidden():
    assert run("get_order", {"order_id": "SP-1001"})[1] is False
    assert run("get_order", {"order_id": "SP-1001"}, buyer="orang-lain")[1] is True


def test_bad_input_is_error_not_crash():
    assert run("check_stock", {})[1] is True
    assert run("tidak_ada", {})[1] is True


def test_mask_pii():
    out = guard.mask_pii("wa 0812-3456-7890, a@b.co, nik 3171234567890001, pesanan SP-1001")
    assert "3456" not in out and "a@b.co" not in out and "317123" not in out
    assert "SP-1001" in out


def chat(channel="shopee"):
    market = MockMarketplace()
    return Conversation(market, channel, "buyer-1"), market


def test_stock_and_closing():
    c, _ = chat()
    assert "Ready Kak, Tumbler BSI 500 ml Rp89.000" in c.reply("tumbler 500 ready?")
    assert "checkout" in c.reply("mau dong")
    assert "kosong" in c.reply("kalau tumbler 750?")
    assert "Sisa 3" in chat("tiktok")[0].reply("tumbler 500 ada?")


def test_complaint_creates_one_ticket():
    c, market = chat()
    assert "nomor pesanan" in c.reply("barang saya pecah")
    assert "TKT-0001" in c.reply("SP-1001")
    assert market.tickets[0]["category"] == "barang_rusak"
    assert c.reply("halo") is None


def test_escalation_and_unknown_go_to_human():
    c, market = chat()
    assert "TKT-0001" in c.reply("saya mau lapor polisi")
    assert "TKT-0001" in chat()[0].reply("bisa kirim faktur pajak?")
    assert "asisten virtual" in chat()[0].reply("ini bot ya?")


def test_reseller_filters_and_ranks():
    rows = reseller.load("data/kandidat.contoh.csv")
    ranked, rejected = reseller.rank(rows, 10)
    assert [r["produk"] for r in ranked] == ["Tumbler 500 ml", "Pouch kabel"]
    assert ranked[0]["margin"] == 79000 - 45000 - 7900
    assert rejected[0][0] == "Ransel"
    rows[0]["sumber_url"] = ""
    assert len(reseller.rank(rows, 10)[0]) == 1


def test_mcp_server_lists_tools():
    from chatbotbsi.mcp_server import server
    names = {t.name for t in asyncio.run(server.list_tools())}
    assert {"check_stock", "get_order"} <= names


def test_ranking_under_50k():
    items = aggregator.monthly_estimates(aggregator.load())
    top = aggregator.top_products(items)
    assert len(top) == 25 and all(i["harga"] < 50_000 for i in top)
    assert [i["per_bulan"] for i in top] == sorted((i["per_bulan"] for i in top), reverse=True)


def test_estimate_needs_two_snapshots():
    row = {"tanggal": "2026-12-19", "channel": "shopee", "seller": "s", "produk": "p",
           "harga": "1000", "terjual_kumulatif": "10", "rating": "4.9"}
    assert aggregator.monthly_estimates([row]) == []
    later = {**row, "tanggal": "2026-12-26", "terjual_kumulatif": "80"}
    assert aggregator.monthly_estimates([row, later])[0]["per_bulan"] == 300


def test_relay_forwards_without_buyer_data():
    relay = Relay()
    c = Conversation(MockMarketplace(), "shopee", "buyer-1", relay)
    assert "gudang" in c.reply("ransel ready? wa 081234567890")
    c.reply("ransel ada?")
    assert len(relay.requests) == 1
    assert "0812" not in relay.requests["CEK-0001"]["pesan"]
    assert "tersedia" in relay.answer("CEK-0001", True)
    with pytest.raises(ValueError):
        relay.answer("CEK-0001", False)

"""Auto-reply berbasis aturan: tanpa LLM, tanpa token berbayar."""

import json
import re

from . import guard, tools

COMPLAINT = r"\b(rusak|pecah|cacat|salah kirim|belum (sampai|datang)|refund|retur|kecewa|komplain)\b"
ORDER_ID = r"\b[A-Z]{2}-\d{3,}\b"
STOCK = r"\b(stok|ready|ada|harga|berapa|tersedia)\b"
BUY = r"\b(mau|beli|order|checkout|ambil)\b"
STOPWORDS = {"kak", "min", "stok", "ready", "ada", "harga", "berapa", "tersedia", "yang",
             "yg", "apa", "apakah", "nya", "masih", "ga", "gak", "nggak", "tidak", "ya",
             "dong", "halo", "hai", "mau", "beli", "order", "checkout", "ambil", "saya",
             "untuk", "ml", "dan", "atau", "produk", "barang", "bsi"}


def rupiah(value):
    return f"Rp{value:,}".replace(",", ".")


class Conversation:
    def __init__(self, market, channel, buyer_id, relay=None):
        self.relay = relay
        self.market, self.channel, self.buyer_id = market, channel, buyer_id
        self.handed_off = False
        self.complaint = False
        self.last_sku = None

    def _tool(self, name, args):
        content, is_error = tools.execute(
            self.market, self.channel, self.buyer_id, name, args)
        return None if is_error else json.loads(content)

    def _handoff(self, reason):
        ticket = self._tool("handoff_to_human", {"reason": reason})
        self.handed_off = True
        return ("Baik Kak, saya teruskan ke admin kami supaya ditangani langsung. "
                f"Nomor tiketnya {ticket['ticket_id']}.")

    def reply(self, text):
        """Return balasan, atau None jika percakapan sudah dipegang admin."""
        if self.handed_off:
            return None
        low = text.lower()
        reason = guard.escalation_reason(text)
        if reason:
            return self._handoff(f"{reason}: {guard.mask_pii(text)}")
        if re.search(r"\b(bot|robot|manusia)\b", low):
            return "Saya asisten virtual toko, Kak. Kalau mau dibantu admin, ketik \"admin\" ya."
        if re.search(r"\badmin\b", low):
            return self._handoff("pembeli minta admin")
        if self.complaint or re.search(COMPLAINT, low):
            return self._complaint(text)
        order = re.search(ORDER_ID, text.upper())
        if order:
            return self._order(order.group())
        found = self._find(low)
        if found:
            return self._offer(found)
        if re.search(BUY, low) and self.last_sku:
            return ("Siap Kak, silakan langsung checkout di halaman produknya ya. "
                    "Kalau ada kendala, kabari saya.")
        if re.search(r"^(halo|hai|hi|pagi|siang|sore|malam|assalamualaikum)\b", low):
            return "Halo Kak, lagi cari produk apa? Saya bantu cek stoknya."
        if re.search(STOCK, low):
            return "Boleh sebut nama produknya, Kak? Misalnya tumbler atau ransel."
        return self._handoff(f"tidak dipahami bot: {guard.mask_pii(text)}")

    def _find(self, low):
        words = [w for w in re.findall(r"[a-z0-9]+", low) if w not in STOPWORDS]
        catalog = self._tool("search_products", {"query": ""})
        scored = [(sum(w in p["name"].lower().split() for w in words), p) for p in catalog]
        best = max((s for s, _ in scored), default=0)
        return [p for s, p in scored if s == best] if best else []

    def _offer(self, found):
        items = [self._tool("check_stock", {"sku": p["sku"]}) for p in found]
        ready = [i for i in items if i["stock"] > 0]
        if not ready:
            return (f"Maaf Kak, {items[0]['name']} lagi kosong. "
                    "Mau saya teruskan ke admin atau cek produk lain?")
        if len(ready) > 1:
            names = " atau ".join(f"{i['name']} ({rupiah(i['price'])})" for i in ready)
            return f"Yang ready ada {names}, Kak. Mau yang mana?"
        item = ready[0]
        self.last_sku = item["sku"]
        supplier = self.market.products[item["sku"]].get("supplier")
        if supplier and self.relay:
            self.relay.ask(supplier, item["sku"], item["name"], self.channel)
            return (f"{item['name']} {rupiah(item['price'])}, Kak. "
                    "Saya pastikan dulu stoknya ke gudang ya.")
        low_stock = f" Sisa {item['stock']} ya." if item["stock"] <= 3 else ""
        return (f"Ready Kak, {item['name']} {rupiah(item['price'])}.{low_stock} "
                "Mau sekalian checkout?")

    def _order(self, order_id):
        o = self._tool("get_order", {"order_id": order_id})
        if o is None:
            return f"Pesanan {order_id} belum saya temukan, Kak. Boleh dicek lagi nomornya?"
        return f"Pesanan {order_id} statusnya {o['status']}, resi {o['tracking']}, Kak."

    def _complaint(self, text):
        order = re.search(ORDER_ID, text.upper())
        if not order:
            if self.complaint:
                return self._handoff(f"komplain tanpa nomor pesanan: {guard.mask_pii(text)}")
            self.complaint = True
            self._first = guard.mask_pii(text)
            return ("Mohon maaf atas pengalamannya, Kak. Boleh kirim nomor pesanannya, "
                    "dan foto kalau barangnya rusak atau salah?")
        summary = f"{getattr(self, '_first', '')} {guard.mask_pii(text)}".strip()
        low = summary.lower()
        category = ("salah_kirim" if "salah" in low else
                    "belum_sampai" if "belum" in low else
                    "refund" if "refund" in low else
                    "barang_rusak" if re.search(r"rusak|pecah|cacat", low) else "lainnya")
        ticket = self._tool("create_complaint_ticket", {
            "category": category, "summary": summary, "order_id": order.group()})
        self.handed_off = True
        return (f"Sudah saya catat dengan nomor tiket {ticket['ticket_id']}, Kak. "
                "Tim kami akan meninjau dan membalas di chat ini.")

"""Teruskan pertanyaan stok ke supplier tanpa data pribadi pembeli.

Prototipe: antrean di memori. Pengiriman ke Telegram atau kanal lain belum dibuat.
"""

import itertools


class Relay:
    def __init__(self):
        self.requests = {}
        self._seq = itertools.count(1)

    def ask(self, supplier, sku, product, channel):
        for r in self.requests.values():
            if r["status"] == "menunggu" and (r["sku"], r["channel"]) == (sku, channel):
                return r
        rid = f"CEK-{next(self._seq):04d}"
        self.requests[rid] = {
            "id": rid, "supplier": supplier, "sku": sku, "channel": channel,
            "produk": product, "status": "menunggu",
            "pesan": f"[Bringsmilesin Seller] {rid}: {product} ({sku}) masih ada? Balas ADA / HABIS."}
        return self.requests[rid]

    def answer(self, rid, available):
        """Catat jawaban supplier, return draf balasan untuk pembeli."""
        r = self.requests[rid]
        if r["status"] != "menunggu":
            raise ValueError(f"{rid} sudah dijawab")
        r["status"] = "ada" if available else "habis"
        if available:
            return f"Kak, {r['produk']} tersedia. Silakan checkout ya."
        return f"Maaf Kak, {r['produk']} lagi kosong di gudang."

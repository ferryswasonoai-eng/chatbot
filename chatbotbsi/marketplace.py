"""Lapisan marketplace. SEMUA DATA DI SINI ILUSTRASI, bukan data toko asli.

Untuk produksi, buat kelas dengan method yang sama seperti MockMarketplace
yang memanggil Shopee Open Platform / TikTok Shop Partner API.
"""

import itertools

CHANNELS = ("shopee", "tiktok")


class MockMarketplace:
    def __init__(self):
        self.products = {
            "BSI-TB-500": {"name": "Tumbler BSI 500 ml", "price": 89000,
                           "stock": {"shopee": 12, "tiktok": 3}},
            "BSI-TB-750": {"name": "Tumbler BSI 750 ml", "price": 109000,
                           "stock": {"shopee": 0, "tiktok": 7}},
            "BSI-BP-01": {"name": "Ransel Laptop BSI", "price": 249000,
                          "supplier": "Supplier A (ilustrasi)",
                          "stock": {"shopee": 5, "tiktok": 0}},
        }
        self.orders = {
            "SP-1001": {"channel": "shopee", "buyer_id": "buyer-1", "sku": "BSI-TB-500",
                        "status": "dikirim", "tracking": "ILUSTRASI-123"},
        }
        self.tickets = []
        self._seq = itertools.count(1)

    def search_products(self, channel, query):
        words = query.lower().split()
        return [
            {"sku": sku, "name": p["name"], "price": p["price"]}
            for sku, p in self.products.items()
            if all(w in p["name"].lower() for w in words)
        ]

    def check_stock(self, channel, sku):
        p = self.products.get(sku)
        if p is None:
            return None
        return {"sku": sku, "name": p["name"], "price": p["price"],
                "stock": p["stock"][channel]}

    def get_order(self, channel, buyer_id, order_id):
        o = self.orders.get(order_id)
        # Pesanan milik pembeli lain diperlakukan sama dengan tidak ada.
        if o is None or o["channel"] != channel or o["buyer_id"] != buyer_id:
            return None
        return {"order_id": order_id, "sku": o["sku"], "status": o["status"],
                "tracking": o["tracking"]}

    def create_ticket(self, channel, buyer_id, category, summary, order_id=None):
        ticket = {"ticket_id": f"TKT-{next(self._seq):04d}", "channel": channel,
                  "buyer_id": buyer_id, "category": category,
                  "summary": summary, "order_id": order_id}
        self.tickets.append(ticket)
        return ticket

"""Definisi tool dan eksekutornya.

channel dan buyer_id selalu diisi oleh server dari event marketplace,
tidak pernah dari keluaran model.
"""

import json

from .marketplace import CHANNELS

CATEGORIES = ["barang_rusak", "salah_kirim", "belum_sampai", "refund", "lainnya"]


def _schema(**props):
    return {"type": "object", "properties": props, "required": list(props),
            "additionalProperties": False}


_STR = {"type": "string"}

TOOLS = [
    {"name": "search_products",
     "description": "Cari produk di katalog toko. Hasil berisi sku, nama, dan harga rupiah.",
     "input_schema": _schema(query=_STR)},
    {"name": "check_stock",
     "description": "Cek stok dan harga terkini satu SKU di channel pembeli. "
                    "Panggil setiap kali menyebut ketersediaan atau harga.",
     "input_schema": _schema(sku=_STR)},
    {"name": "get_order",
     "description": "Lihat status dan resi pesanan milik pembeli ini.",
     "input_schema": _schema(order_id=_STR)},
    {"name": "create_complaint_ticket",
     "description": "Catat komplain untuk ditindaklanjuti tim. Tidak menjanjikan refund.",
     "input_schema": _schema(category={"type": "string", "enum": CATEGORIES},
                             summary=_STR, order_id=_STR)},
    {"name": "handoff_to_human",
     "description": "Serahkan percakapan ke admin manusia.",
     "input_schema": _schema(reason=_STR)},
]


def execute(market, channel, buyer_id, name, args):
    """Jalankan satu tool. Return (teks_json, is_error)."""
    if channel not in CHANNELS:
        raise ValueError(f"channel tidak dikenal: {channel}")
    try:
        if name == "search_products":
            result = market.search_products(channel, args["query"])
        elif name == "check_stock":
            result = market.check_stock(channel, args["sku"])
        elif name == "get_order":
            result = market.get_order(channel, buyer_id, args["order_id"])
        elif name == "create_complaint_ticket":
            if args["category"] not in CATEGORIES:
                raise ValueError("category tidak valid")
            result = market.create_ticket(channel, buyer_id, args["category"],
                                          args["summary"], args["order_id"] or None)
        elif name == "handoff_to_human":
            result = market.create_ticket(channel, buyer_id, "lainnya",
                                          f"HANDOFF: {args['reason']}")
        else:
            raise ValueError(f"tool tidak dikenal: {name}")
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        return json.dumps({"error": str(error)}), True
    if result is None:
        return json.dumps({"error": "tidak ditemukan"}), True
    return json.dumps(result, ensure_ascii=False), False

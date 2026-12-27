"""Peringkat produk dan seller dari snapshot harian. Data contoh bersifat ILUSTRASI.

Penjualan bulanan adalah ESTIMASI: selisih angka terjual antar snapshot,
diproyeksikan ke 30 hari.
"""

import csv
from datetime import date
from pathlib import Path

SNAPSHOTS = Path(__file__).resolve().parent.parent / "data" / "snapshot.contoh.csv"
MAX_PRICE = 50_000
TOP = 25
MIN_MONTHLY = 1000
MIN_RATING = 4.8


def load(path=SNAPSHOTS):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def monthly_estimates(rows):
    history = {}
    for r in rows:
        history.setdefault((r["channel"], r["seller"], r["produk"]), []).append(r)
    items = []
    for (channel, seller, product), snaps in history.items():
        snaps.sort(key=lambda r: r["tanggal"])
        first, last = snaps[0], snaps[-1]
        days = (date.fromisoformat(last["tanggal"]) - date.fromisoformat(first["tanggal"])).days
        delta = int(last["terjual_kumulatif"]) - int(first["terjual_kumulatif"])
        # Satu snapshot atau angka turun (listing direset) tidak bisa diestimasi.
        if days <= 0 or delta < 0:
            continue
        items.append({"channel": channel, "seller": seller, "produk": product,
                      "harga": int(last["harga"]), "rating": float(last["rating"]),
                      "per_bulan": round(delta * 30 / days), "hari_data": days})
    return items


def top_products(items, max_price=MAX_PRICE, top=TOP):
    cheap = [i for i in items if i["harga"] < max_price]
    return sorted(cheap, key=lambda i: (i["per_bulan"], i["rating"]), reverse=True)[:top]


def top_sellers(items):
    sellers = {}
    for i in items:
        s = sellers.setdefault((i["channel"], i["seller"]), {
            "channel": i["channel"], "seller": i["seller"],
            "per_bulan": 0, "produk": 0, "rating": []})
        s["per_bulan"] += i["per_bulan"]
        s["produk"] += 1
        s["rating"].append(i["rating"])
    for s in sellers.values():
        s["rating"] = round(sum(s["rating"]) / len(s["rating"]), 2)
        s["rekomendasi"] = s["per_bulan"] >= MIN_MONTHLY and s["rating"] >= MIN_RATING
    return sorted(sellers.values(), key=lambda s: (s["per_bulan"], s["rating"]), reverse=True)

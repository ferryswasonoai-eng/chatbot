"""Seleksi kandidat produk reseller/dropship: python -m chatbotbsi.reseller data/kandidat.csv

Peringkat hanya dari data yang Anda isi. Baris tanpa tautan sumber dan
tanggal cek tidak diperingkat.
"""

import csv
import sys

MAX_PRICE = 100_000
TOP = 20


def evaluate(row, fee_percent):
    """Return (baris_dengan_margin, None) atau (None, alasan_ditolak)."""
    try:
        cost = int(row["harga_modal"])
        price = int(row["harga_jual"])
        rating = float(row["rating"])
        sold = int(row["terjual"])
    except (KeyError, TypeError, ValueError):
        return None, "data harga/rating/terjual tidak lengkap"
    if not (row.get("sumber_url") or "").startswith("https://") or not row.get("tanggal_cek"):
        return None, "tanpa sumber atau tanggal cek"
    if (row.get("izinkan_dropship") or "").strip().lower() != "ya":
        return None, "izin dropship/reseller dari supplier belum dikonfirmasi"
    if not (0 < cost <= price < MAX_PRICE):
        return None, f"harga jual harus di bawah {MAX_PRICE} dan tidak di bawah modal"
    margin = price - cost - round(price * fee_percent / 100)
    if margin <= 0:
        return None, "margin habis setelah biaya platform"
    return {**row, "margin": margin, "rating": rating, "terjual": sold}, None


def rank(rows, fee_percent, top=TOP):
    accepted, rejected = [], []
    for row in rows:
        result, reason = evaluate(row, fee_percent)
        if result:
            accepted.append(result)
        else:
            rejected.append((row.get("produk", "?"), reason))
    accepted.sort(key=lambda r: (r["rating"], r["terjual"], r["margin"]), reverse=True)
    return accepted[:top], rejected


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    if len(sys.argv) != 3:
        sys.exit("pakai: python -m chatbotbsi.reseller <file.csv> <biaya_platform_persen>")
    ranked, rejected = rank(load(sys.argv[1]), float(sys.argv[2]))
    for i, r in enumerate(ranked, 1):
        print(f"{i:2}. {r['supplier']} | {r['produk']} | jual {r['harga_jual']} | "
              f"margin {r['margin']} | rating {r['rating']} | {r['sumber_url']}")
    for name, reason in rejected:
        print(f"ditolak: {name}: {reason}")


if __name__ == "__main__":
    main()

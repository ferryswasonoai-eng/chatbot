# ChatbotBSI

Chat toko retail untuk Shopee dan TikTok Shop, tanpa token API berbayar.

**Status: mockup.** Katalog, stok, pesanan, tiket, dan kandidat supplier adalah data ilustrasi. Belum tersambung ke marketplace.

## Dua mode

| Mode | Dipakai untuk | Biaya |
|---|---|---|
| Auto-reply berbasis aturan (`bot.py`) | Membalas pembeli: stok, closing, komplain, handoff | Tanpa LLM |
| Claude Pro lewat Claude Code (`.mcp.json`, `/draf-balasan`) | Draf balasan yang Anda tinjau sendiri, riset supplier | Kuota langganan Pro |

Langganan Pro tidak dipakai untuk auto-reply ke pembeli: [Consumer Terms](https://www.anthropic.com/legal/consumer-terms) membatasi akses otomatis tanpa API key, dan [dokumentasi Claude Code](https://code.claude.com/docs/en/legal-and-compliance) mengarahkan produk/layanan ke API key.

## Jalankan

    python3 -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    pytest -q
    python -m chatbotbsi.web                 # mockup di http://127.0.0.1:8000
    python -m chatbotbsi.cli tiktok          # versi terminal
    python -m chatbotbsi.reseller data/kandidat.contoh.csv 10   # 10 = biaya platform (%), ilustrasi

Claude Code: jalankan `claude` dari folder ini (venv aktif), login dengan akun Pro, setujui server `chatbotbsi`, lalu `/draf-balasan <chat pembeli>`. Jika `ANTHROPIC_API_KEY` terpasang di komputer, hapus dulu agar tidak tertagih sebagai API.

## Alur reseller/dropship

1. Kumpulkan kandidat ke CSV (format `data/kandidat.contoh.csv`) dengan tautan sumber dan tanggal cek.
2. Konfirmasi izin reseller/dropship dari supplier.
3. Jalankan `reseller.py`: harga jual di bawah Rp100.000, margin positif, maksimal 20 teratas (rating, terjual, margin).
4. Cek aturan sebelum listing:
   - Panduan Tokopedia melarang pola dropship tertentu ([Seller Center](https://seller-id.tokopedia.com/university/essay?knowledge_id=1597328277702417)).
   - Permendag 19/2026 dilaporkan mewajibkan NIB bagi penjual di marketplace ([Bisnis.com](https://ekonomi.bisnis.com/read/20260608/12/1979274/permendag-e-commerce-baru-terbit-ini-kewajiban-shopee-tiktok-shop-cs)).

Kandidat platform yang perlu diverifikasi (bukan peringkat): [Evermos](https://evermos.com), [DropshipAja](https://dropshipaja.com) (print-on-demand), Jakmall.

## Tahap berikutnya: API marketplace

1. Daftar di [Shopee Open Platform](https://open.shopee.com) dan [TikTok Shop Partner Center](https://partner.tiktokshop.com/docv2/page/tts-developer-guide); ajukan izin produk, order, chat.
2. Pastikan biaya dan syarat di halaman resmi tersebut.
3. Ganti `MockMarketplace` dengan adapter API resmi (method sama).
4. Terima webhook pesan: verifikasi signature, deduplikasi, simpan percakapan dan tiket di database, kirim notifikasi ke admin.
5. Atur retensi data pembeli sesuai [UU 27/2022](https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022).

## Bringsmilesin Seller

Proposal: [docs/proposal-bringsmilesin.md](docs/proposal-bringsmilesin.md). Dashboard ilustrasi: jalankan `python -m chatbotbsi.web`, buka http://127.0.0.1:8000/dashboard.

# Proposal: Bringsmilesin Seller, aggregator reseller dan dropship

Status: usulan, 27 Desember 2026. Angka pada dashboard adalah ilustrasi.

## 1. Keputusan yang diusulkan
1. Data produk diambil dari API resmi, bukan scraping. Shopee menyatakan [crawling dan scraping dilarang](https://seller.shopee.sg/edu/article/11699/crawling-scraping) (halaman edukasi penjual Singapura; syarat Indonesia perlu dikonfirmasi). Risikonya pembatasan akun.
2. "Terjual per bulan" diestimasi dari selisih snapshot harian dan selalu diberi label estimasi.
3. Mulai dengan pilot 30 hari: 1 channel, 3 supplier, 25 SKU.

## 2. Model bisnis
| Peran | Tanggung jawab |
|---|---|
| Bringsmilesin Seller (pemilik aggregator) | Seleksi produk, listing, chat, komplain, konten |
| Supplier | Stok, harga modal, packing, kirim, garansi |
| Marketplace | Transaksi, pembayaran, logistik |

Margin per item = harga jual - modal - biaya platform - kemasan - iklan - cadangan retur.
Di bawah Rp50.000 margin tipis: tetapkan margin rupiah minimum per SKU dan dorong paket bundling. Tarif biaya platform belum diverifikasi; isi dari Seller Center.

Skema: **reseller** (stok kecil sendiri) untuk SKU terlaris; **dropship** hanya pada channel yang aturannya mengizinkan. Panduan [Tokopedia Seller Center](https://seller-id.tokopedia.com/university/essay?knowledge_id=1597328277702417) melarang pola dropship tertentu. Aturan Shopee Indonesia belum terverifikasi.

## 3. Arsitektur
    API resmi -> sinkron harian -> database snapshot -> peringkat -> dashboard
    chat pembeli -> auto-reply -> relay supplier (ADA/HABIS) -> balasan pembeli
    produk terpilih -> draf konten -> persetujuan manusia -> publikasi

| Lapisan | Pilihan | Catatan |
|---|---|---|
| Toko sendiri | Shopee Open Platform, TikTok Shop Partner API | Produk, order, chat; perlu persetujuan |
| Data pasar Shopee | Shopee Affiliate Open API (`productOfferV2`) | Akses bersyarat; arti field penjualan harus diuji. Sumber yang ada [pihak ketiga](https://github.com/bcat95/shopee-aff) |
| Data pasar TikTok | Belum ditemukan API resmi untuk peringkat pasar Indonesia | Awalnya data toko sendiri dan input manual |
| Kanal supplier | Telegram bot (usulan) | WhatsApp Business Platform [berbayar per pesan](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing) |
| Jadwal harian | cron / GitHub Actions | Tanpa LLM |

## 4. Workflow harian
| Waktu (WIB) | Langkah | Jika gagal |
|---|---|---|
| 05.10 | Tarik data API, simpan snapshot | Pertahankan data kemarin, beri tanda basi |
| 05.30 | Hitung Top 25 (< Rp50.000) dan peringkat seller | Lewati SKU tanpa 2 snapshot |
| 05.45 | Tandai SKU: harga naik, rating turun, stok habis | Kirim ke admin |
| 08.00 | Admin meninjau dashboard, memilih SKU | - |

**Kriteria seller rekomendasi:** estimasi >= 1.000 item per bulan dan rating >= 4,8. Sebelum onboarding: NIB, sampel produk, izin reseller/dropship tertulis, waktu kirim.

## 5. Chat dan relay supplier
- Pembeli tanya stok produk dropship: bot menjawab sedang dicek, relay mengirim pesan ringkas ke supplier tanpa data pribadi pembeli.
- Supplier balas ADA/HABIS; bot mengirim hasilnya. Tanpa jawaban 15 menit (usulan): eskalasi ke admin.
- Balasan otomatis di dalam platform hanya setelah akses API chat disetujui.

## 6. Konten
- Konten buatan brand diberi identitas brand, bukan disamarkan sebagai testimoni pembeli.
- UGC asli: minta dari pembeli/kreator dengan izin pakai; insentif diungkapkan.
- Konten AI realistis di TikTok wajib [diberi label](https://support.tiktok.com/en/using-tiktok/creating-videos/ai-generated-content).
- Draf dibuat dengan `/konten` di Claude Code, ditinjau sebelum tayang.

## 7. Kepatuhan
- Permendag 19/2026 dilaporkan [mewajibkan NIB](https://ekonomi.bisnis.com/read/20260608/12/1979274/permendag-e-commerce-baru-terbit-ini-kewajiban-shopee-tiktok-shop-cs) bagi penjual di marketplace.
- Data pembeli: [UU 27/2022](https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022).
- Cek merek "Bringsmilesin" di PDKI sebelum dipakai publik.

## 8. Roadmap dan gerbang lanjut
| Fase | Durasi (usulan) | Lanjut jika |
|---|---|---|
| 0. Legal dan akses API | Minggu 1-4 | NIB ada, akses API diajukan |
| 1. Pilot | 30 hari | Margin positif per order, komplain < 3%, relay dijawab < 15 menit |
| 2. Otomasi penuh | Bulan 3-4 | Data API stabil |
| 3. Skala ke Top 25 dan channel kedua | Bulan 5+ | Pilot untung 2 bulan berturut |

## Yang sudah ada di repo
Mockup chat, dashboard ilustrasi, perhitungan peringkat, antrean relay. Belum ada: koneksi API, database, jadwal harian, pengiriman ke supplier.

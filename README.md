# ChatbotBSI

Agen chat toko retail untuk Shopee dan TikTok Shop: jawab natural, cek stok, arahkan closing, tangani komplain, serahkan ke admin.

**Status: prototipe.** Katalog, stok, pesanan, dan tiket adalah data ilustrasi di memori. Belum tersambung ke Shopee/TikTok.

## Alur

    pesan pembeli -> guard (eskalasi, masking PII) -> agen Claude -> tool -> marketplace -> balasan

## Jalankan

    python3 -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    pytest -q
    ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
    python -m chatbotbsi.cli shopee      # atau tiktok
    python -m chatbotbsi.mcp_server      # tool toko sebagai server MCP (stdio)

## Framework percakapan manusiawi

| Tahap | Perilaku | Di mana |
|---|---|---|
| Sapa dan pahami | Akui maksud pembeli, satu pertanyaan per balasan | `prompts/system.md` |
| Fakta | Harga/stok/pesanan hanya dari tool | `chatbotbsi/tools.py` |
| Closing | Kebutuhan, rekomendasi, keberatan, ajak checkout; tanpa urgensi palsu | `prompts/system.md` |
| Komplain | Maaf, gali, tiket, tanpa janji refund | `prompts/system.md` |
| Eskalasi | Hukum, keselamatan, penipuan, minta manusia: langsung ke admin | `chatbotbsi/guard.py` |
| Jujur | Mengaku asisten virtual jika ditanya | `prompts/system.md` |

`prompts/system.md` dan daftar tool disalin ke agen saat pertama dibuat. Setelah mengubahnya, hapus `.chatbotbsi.json` agar dibuat agen baru.

## Menuju produksi

1. Daftar aplikasi di [Shopee Open Platform](https://open.shopee.com) dan [TikTok Shop Partner Center](https://partner.tiktokshop.com); ajukan izin produk, order, dan chat/Customer Service.
2. Ganti `MockMarketplace` dengan adapter API resmi (method sama).
3. Buat penerima webhook pesan masuk: verifikasi signature, deduplikasi ID pesan, satu `Conversation` per percakapan, proses berurutan.
4. Simpan tiket, ID session, status handoff, dan daftar tool yang sudah dijalankan di database.
5. Tetapkan dasar pemrosesan, retensi, dan penghapusan data pembeli sesuai [UU 27/2022](https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022). Riwayat session tersimpan di Anthropic sampai dihapus.
6. Uji percakapan nyata (anonim) sebelum auto-reply dinyalakan penuh.

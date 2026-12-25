"""Aturan deterministik yang berjalan sebelum pesan sampai ke model."""

import re

# Kasus yang harus langsung ke manusia, tidak bergantung pada penilaian model.
ESCALATE = {
    "hukum": r"\b(somasi|pengacara|lapor polisi|ylki|bpsk|gugat)\b",
    "keselamatan": r"\b(terbakar|meledak|keracunan|terluka|luka)\b",
    "penipuan": r"\b(penipu\w*|ditipu)\b",
    "minta_manusia": r"\b(admin asli|orang asli|bicara (dengan|sama) (admin|cs|manusia))\b",
}


def escalation_reason(text):
    for reason, pattern in ESCALATE.items():
        if re.search(pattern, text, re.IGNORECASE):
            return reason
    return None


def mask_pii(text):
    """Samarkan email, NIK/kartu (13-19 digit), dan nomor HP sebelum dikirim ke model."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[email]", text)
    text = re.sub(r"\b\d(?:[ -]?\d){12,18}\b", "[nomor-sensitif]", text)
    return re.sub(r"(?<!\w)(\+62|62|0)8\d(?:[ -]?\d){7,11}\b", "[no-hp]", text)

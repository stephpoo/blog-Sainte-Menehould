#!/usr/bin/env python3
"""Télécharge et déchiffre les images WhatsApp d'un groupe directement depuis
la base SQLite locale de whatsapp-cli (~/.config/whatsapp-cli/store/messages.db),
en conservant les paramètres signés de l'URL (contourne le HTTP 403 de whatsapp download).

Usage :
    python3 scripts/download_media.py --chat "33652123892-1610137375@g.us" --out inbox/media
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import sqlite3
import urllib.error
import urllib.request
from pathlib import Path

from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

INFO_BY_TYPE = {
    "image": b"WhatsApp Image Keys",
    "video": b"WhatsApp Video Keys",
    "audio": b"WhatsApp Audio Keys",
    "document": b"WhatsApp Document Keys",
    "sticker": b"WhatsApp Image Keys",
}


def decrypt_media(enc_bytes: bytes, media_key: bytes, media_type: str = "image") -> bytes:
    if len(enc_bytes) <= 10:
        raise ValueError("Fichier chiffré trop court")
    info = INFO_BY_TYPE.get(media_type.lower(), b"WhatsApp Image Keys")
    expanded = HKDF(
        algorithm=hashes.SHA256(),
        length=112,
        salt=b"\x00" * 32,
        info=info,
    ).derive(media_key)

    iv = expanded[0:16]
    cipher_key = expanded[16:48]
    mac_key = expanded[48:80]

    file_data = enc_bytes[:-10]
    mac = enc_bytes[-10:]

    calc_mac = hmac.new(mac_key, iv + file_data, hashlib.sha256).digest()[:10]
    if not hmac.compare_digest(mac, calc_mac):
        raise ValueError("Vérification HMAC échouée")

    decryptor = Cipher(algorithms.AES(cipher_key), modes.CBC(iv)).decryptor()
    padded = decryptor.update(file_data) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    return unpadder.update(padded) + unpadder.finalize()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--chat", required=True, help="JID du groupe WhatsApp")
    parser.add_argument("--out", default="inbox/media", help="Dossier de sortie")
    parser.add_argument(
        "--db",
        default=str(Path.home() / ".config/whatsapp-cli/store/messages.db"),
        help="Chemin de messages.db",
    )
    parser.add_argument("--limit", type=int, default=60, help="Nombre max d'images")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    rows = conn.execute(
        """
        SELECT id, timestamp, media_type, url, media_key
        FROM messages
        WHERE chat_jid = ? AND media_type = 'image' AND url IS NOT NULL AND url != '' AND media_key IS NOT NULL
        ORDER BY timestamp DESC
        LIMIT ?
        """,
        (args.chat, args.limit),
    ).fetchall()

    ok = 0
    skipped = 0
    failed = 0

    for msg_id, ts, media_type, url, media_key in rows:
        safe_ts = str(ts)[:19].replace(":", "-").replace(" ", "_")
        out_path = out_dir / f"{safe_ts}_{msg_id}.jpg"
        if out_path.exists() and out_path.stat().st_size > 0:
            skipped += 1
            continue

        req = urllib.request.Request(url, headers={"User-Agent": "WhatsApp/2.23.20.0 A"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                enc_data = resp.read()
            dec_data = decrypt_media(enc_data, bytes(media_key), media_type)
            out_path.write_bytes(dec_data)
            ok += 1
            print(f"OK   {out_path.name} ({len(dec_data) // 1024} Ko)")
        except Exception as exc:
            failed += 1
            print(f"FAIL {msg_id}: {exc}")

    print(f"\nTerminé : {ok} téléchargée(s), {skipped} déjà présente(s), {failed} échec(s).")


if __name__ == "__main__":
    main()

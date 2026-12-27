#!/usr/bin/env python3
"""Scanne posts/ pour les fichiers data-whatsapp-*.json et régénère :
- posts/manifest.json
- feed.xml (flux RSS 2.0)

Usage :
    python3 scripts/update_manifest.py
    python3 scripts/update_manifest.py --site-url https://UTILISATEUR.github.io/DEPOT/
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "posts"
MANIFEST_PATH = POSTS_DIR / "manifest.json"
FEED_PATH = ROOT / "feed.xml"

BATCH_PATTERN = re.compile(r"^data-whatsapp-(\d+)\.json$")


def load_batch_files() -> list[Path]:
    """Retourne les fichiers data-whatsapp-*.json triés par numéro décroissant."""
    matches: list[tuple[int, Path]] = []
    if not POSTS_DIR.exists():
        return []
    for path in POSTS_DIR.iterdir():
        if not path.is_file():
            continue
        m = BATCH_PATTERN.match(path.name)
        if m:
            matches.append((int(m.group(1)), path))
    matches.sort(key=lambda pair: pair[0], reverse=True)
    return [path for _, path in matches]


def extract_posts(path: Path) -> list[dict]:
    """Lit un fichier JSON de lot et retourne sa liste d'articles."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return [p for p in data if isinstance(p, dict)]
    if isinstance(data, dict):
        if isinstance(data.get("posts"), list):
            return [p for p in data["posts"] if isinstance(p, dict)]
        if "title" in data:
            return [data]
    return []


def parse_date(value: str | None) -> datetime:
    if not value:
        return datetime(1970, 1, 1, tzinfo=timezone.utc)
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return datetime(1970, 1, 1, tzinfo=timezone.utc)


def generate_manifest(files: list[Path]) -> None:
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "count": len(files),
        "files": [f.name for f in files],
    }
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def generate_rss(posts: list[dict], site_url: str) -> None:
    base_url = site_url.rstrip("/") + "/"
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = "Journal des travaux — Sainte-Menehould"
    ET.SubElement(channel, "link").text = base_url
    ET.SubElement(channel, "description").text = (
        "Suivi des travaux de rénovation d'un logement à Sainte-Menehould."
    )
    ET.SubElement(channel, "language").text = "fr"
    ET.SubElement(channel, "lastBuildDate").text = format_datetime(
        datetime.now(timezone.utc)
    )

    for post in posts[:30]:
        item = ET.SubElement(channel, "item")
        post_id = post.get("id") or post.get("title") or "article"
        title = post.get("title") or "Mise à jour du chantier"
        text = post.get("text") or post.get("content") or post.get("body") or ""
        dt = parse_date(post.get("date"))

        ET.SubElement(item, "title").text = title
        ET.SubElement(item, "link").text = f"{base_url}#{post_id}"
        guid = ET.SubElement(item, "guid", {"isPermaLink": "false"})
        guid.text = str(post_id)
        ET.SubElement(item, "pubDate").text = format_datetime(dt)
        ET.SubElement(item, "description").text = text

    ET.indent(rss, space="  ")
    xml_bytes = ET.tostring(rss, encoding="utf-8", xml_declaration=True)
    FEED_PATH.write_bytes(xml_bytes + b"\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Met à jour posts/manifest.json et feed.xml"
    )
    parser.add_argument(
        "--site-url",
        default="https://stephpoo.github.io/blog-Sainte-Menehould/",
        help="URL publique du site GitHub Pages pour le flux RSS.",
    )
    args = parser.parse_args()

    files = load_batch_files()
    generate_manifest(files)

    all_posts: list[dict] = []
    for f in files:
        all_posts.extend(extract_posts(f))
    all_posts.sort(key=lambda p: parse_date(p.get("date")), reverse=True)

    generate_rss(all_posts, args.site_url)

    print(f"OK : {len(files)} fichier(s) dans posts/manifest.json")
    print(f"OK : {len(all_posts)} article(s) dans feed.xml")


if __name__ == "__main__":
    main()

"""Download OEM manuals listed in sources_manuals.yaml to data/raw/manuals/.

Each manual is saved under data/raw/manuals/<vendor>/<slug>.<ext> with a sibling
.meta.json describing source vendor, model, URL, title, and SHA-256 hash.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import sys
from pathlib import Path

from scripts.common import PoliteClient

try:
    import yaml  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - tiny optional dep at script-level
    print("Install pyyaml: uv add --group dev pyyaml", file=sys.stderr)
    raise


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "scripts" / "sources_manuals.yaml"
DEST_ROOT = ROOT / "data" / "raw" / "manuals"


def slugify(s: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "-", s).strip("-").lower()
    return s or "doc"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


async def main() -> int:
    if not SOURCES.exists():
        print(f"missing {SOURCES}", file=sys.stderr)
        return 2

    spec = yaml.safe_load(SOURCES.read_text())
    rows: list[tuple[str, dict]] = []
    for machine_kind, entries in spec.items():
        for e in entries:
            rows.append((machine_kind, e))

    print(f"Fetching {len(rows)} manuals...")
    n_ok = 0
    async with PoliteClient(min_interval_s=2.0, timeout=120.0) as client:
        for machine_kind, e in rows:
            vendor = e["vendor"]
            url = e["url"]
            title = e.get("title") or url
            kind = e.get("kind", "pdf")
            ext = ".html" if kind == "html" else ".pdf"
            dest_dir = DEST_ROOT / slugify(vendor)
            dest = dest_dir / f"{slugify(title)}{ext}"
            try:
                if kind == "html":
                    r = await client.get(url)
                    r.raise_for_status()
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(r.content)
                else:
                    await client.stream_to_file(url, dest)
                meta = {
                    "machine_kind": machine_kind,
                    "vendor": vendor,
                    "model": e.get("model"),
                    "title": title,
                    "url": url,
                    "kind": kind,
                    "sha256": sha256(dest),
                    "size_bytes": dest.stat().st_size,
                }
                dest.with_suffix(dest.suffix + ".meta.json").write_text(
                    json.dumps(meta, indent=2, default=str)
                )
                n_ok += 1
                print(f"  OK  [{machine_kind}] {vendor} -> {dest.relative_to(ROOT)} ({dest.stat().st_size:,}B)")
            except Exception as exc:  # noqa: BLE001
                print(f"  ERR [{machine_kind}] {vendor} {url}: {exc}", file=sys.stderr)

    print(f"Done. {n_ok}/{len(rows)} manuals fetched.")
    return 0 if n_ok > 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

"""Restore exact external inputs and verify the checkout's fixed source assets."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifests" / "assets.json"
BLOCK = 1024 * 1024


def check_file(path, item):
    if not path.is_file():
        raise ValueError("missing file")
    if path.stat().st_size != item["bytes"]:
        raise ValueError(f"expected {item['bytes']} bytes, got {path.stat().st_size}")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != item["sha256"]:
        raise ValueError(f"SHA-256 mismatch (received {actual})")


def download(item, path):
    """Install a verified download, keeping any existing local work intact."""
    path.parent.mkdir(parents=True, exist_ok=True)
    request = Request(item["url"], headers={"User-Agent": "Asia-One-source-build/1.0"})
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", suffix=".part",
                                delete=False) as dst:
            temp = Path(dst.name)
            with urlopen(request, timeout=120) as response:
                while data := response.read(BLOCK):
                    dst.write(data)
                    if dst.tell() > item["bytes"]:
                        raise ValueError("download larger than the pinned input")
        check_file(temp, item)
        if path.exists():
            check_file(path, item)
        else:
            temp.replace(path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("fetch", "verify"),
                        help="fetch missing upstream inputs and verify all files, or only verify")
    parser.add_argument("--bundled-only", action="store_true",
                        help="verify the files distributed with the source release")
    parser.add_argument("--first-edition", action="store_true",
                        help="only select inputs used to build and score the first edition")
    args = parser.parse_args()
    if args.command == "fetch" and args.bundled_only:
        parser.error("--bundled-only is for verify")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    files = manifest["files"]
    if args.first_edition:
        selected = set(manifest["profiles"]["first_edition"])
        files = [item for item in files if item["path"] in selected]
    checked = failed = 0
    for item in files:
        remote = item["delivery"] == "download"
        if args.bundled_only and remote:
            continue
        path = ROOT / item["path"]
        try:
            if args.command == "fetch" and remote and not path.exists():
                print(f"Fetching {item['path']}", flush=True)
                download(item, path)
            check_file(path, item)
            checked += 1
        except (OSError, ValueError, URLError) as err:
            print(f"{item['path']}: {err}", file=sys.stderr)
            if remote:
                print(f"  Official source: {manifest['sources'][item['source_id']]['source']}"
                      f"\n  Original file: {item['url']}\n  Expected SHA-256: {item['sha256']}",
                      file=sys.stderr)
            failed += 1
    print(f"Verified {checked} fixed inputs. Failures: {failed}.")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())

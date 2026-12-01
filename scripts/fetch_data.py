"""Restore the exact bundled MovieLens snapshot, with an archive checksum."""
import hashlib
import base64
import io
import json
from pathlib import Path
import urllib.request
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    with urllib.request.urlopen(manifest["source_url"], timeout=60) as response:
        payload = response.read()
    if hashlib.sha256(payload).hexdigest() != manifest["archive_sha256"]:
        raise ValueError("Upstream snapshot changed. No local data overwritten; review and update the manifest intentionally.")
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        files = {name: archive.read("ml-latest-small/" + name) for name in manifest["files"]}
    for name, data in files.items():
        if hashlib.sha256(data).hexdigest() != manifest["files"][name]:
            raise ValueError("Snapshot member checksum mismatch")
    for name, data in files.items():
        (ROOT / "data" / name).write_bytes(data)
    packed = ROOT / "data/wikidata_runtime.zlib.b64"
    if packed.exists():
        snapshot = zlib.decompress(base64.b64decode(packed.read_text()))
        runtime_manifest = json.loads((ROOT / "data/runtime_manifest.json").read_text())
        expected = runtime_manifest["files"]["wikidata_runtime.json"]
        if hashlib.sha256(snapshot).hexdigest() != expected:
            raise ValueError("Archived runtime snapshot checksum mismatch")
        (ROOT / "data/wikidata_runtime.json").write_bytes(snapshot)
    print("Restored all verified MovieLens files recorded in data/manifest.json.")


if __name__ == "__main__":
    main()

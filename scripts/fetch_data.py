"""Restore the exact bundled MovieLens snapshot, with an archive checksum."""
import hashlib
import argparse
import base64
import io
import json
from pathlib import Path
import urllib.request
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]


def restore_data(folder, archive_path=None):
    """Verify all source bytes before writing; reuse valid local files offline.

    A local original ZIP can replace the download when network access is
    unavailable. Its archive and member digests must still match the manifest.
    Validation failure leaves existing data unchanged; filesystem write errors
    are not promised to be transactional.
    """
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text())
    files = {}
    local_valid = all((folder / name).is_file()
                      and hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
                      for name, digest in manifest["files"].items())
    if not local_valid or archive_path is not None:
        if archive_path is None:
            with urllib.request.urlopen(manifest["source_url"], timeout=60) as response:
                payload = response.read()
        else:
            payload = Path(archive_path).read_bytes()
        if hashlib.sha256(payload).hexdigest() != manifest["archive_sha256"]:
            raise ValueError("Archive checksum mismatch. No local data overwritten; use the original snapshot.")
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            files = {name: archive.read("ml-latest-small/" + name) for name in manifest["files"]}
        for name, data in files.items():
            if hashlib.sha256(data).hexdigest() != manifest["files"][name]:
                raise ValueError("Snapshot member checksum mismatch")
    packed = folder / "wikidata_runtime.zlib.b64"
    if packed.exists():
        snapshot = zlib.decompress(base64.b64decode("".join(packed.read_text().split()), validate=True))
        runtime_manifest = json.loads((folder / "runtime_manifest.json").read_text())
        expected = runtime_manifest["files"]["wikidata_runtime.json"]
        if hashlib.sha256(snapshot).hexdigest() != expected:
            raise ValueError("Archived runtime snapshot checksum mismatch")
        files["wikidata_runtime.json"] = snapshot
    # No writes occur until archive, members, and duration snapshot validate.
    for name, data in files.items():
        (folder / name).write_bytes(data)
    return "Reused" if local_valid and archive_path is None else "Restored"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Original MovieLens ZIP; the same checksum checks apply")
    args = parser.parse_args()
    action = restore_data(ROOT / "data", args.archive)
    print(f"{action} verified MovieLens files and restored the archived runtime snapshot when present.")


if __name__ == "__main__":
    main()

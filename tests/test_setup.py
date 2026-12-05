"""Setup must verify all inputs before replacing any existing source file."""
import base64
import hashlib
import io
import json
import zipfile
import zlib

import pytest

from scripts.fetch_data import restore_data


def digest(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def snapshot(tmp_path):
    # Tiny source-format fixture, not claimed as real application data.
    files = {"movies.csv": b"movieId,title,genres\n1,Film,Drama\n",
             "ratings.csv": b"userId,movieId,rating,timestamp\n1,1,4,0\n"}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr("ml-latest-small/" + name, data)
    original = tmp_path / "original.zip"
    original.write_bytes(buffer.getvalue())
    manifest = {"source_url": "https://example.invalid/snapshot.zip",
                "archive_sha256": digest(buffer.getvalue()),
                "files": {name: digest(data) for name, data in files.items()}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    runtime = b'{"requested_imdb_ids": [], "batches": []}'
    (tmp_path / "wikidata_runtime.zlib.b64").write_bytes(base64.b64encode(zlib.compress(runtime)) + b"\n")
    (tmp_path / "runtime_manifest.json").write_text(json.dumps({
        "files": {"wikidata_runtime.json": digest(runtime)}}))
    return tmp_path, original, files, runtime


def test_local_archive_restores_identical_source_bytes(snapshot):
    folder, original, files, runtime = snapshot
    assert restore_data(folder, original) == "Restored"
    for name, expected in {**files, "wikidata_runtime.json": runtime}.items():
        assert (folder / name).read_bytes() == expected


def test_verified_local_data_needs_no_network(snapshot, monkeypatch):
    folder, original, _, runtime = snapshot
    restore_data(folder, original)
    (folder / "wikidata_runtime.json").unlink()

    def no_network(*args, **kwargs):
        pytest.fail("Verified local files must not trigger a network request")

    monkeypatch.setattr("scripts.fetch_data.urllib.request.urlopen", no_network)
    assert restore_data(folder) == "Reused"
    assert (folder / "wikidata_runtime.json").read_bytes() == runtime


@pytest.mark.parametrize("corruption", ["archive", "member", "runtime"])
def test_validation_failure_preserves_existing_data(snapshot, corruption):
    folder, original, files, _ = snapshot
    before = {name: b"existing local data" for name in [*files, "wikidata_runtime.json"]}
    for name, data in before.items():
        (folder / name).write_bytes(data)
    if corruption == "archive":
        original.write_bytes(b"wrong archive")
    elif corruption == "member":
        manifest = json.loads((folder / "manifest.json").read_text())
        manifest["files"]["movies.csv"] = "0" * 64
        (folder / "manifest.json").write_text(json.dumps(manifest))
    else:
        (folder / "wikidata_runtime.zlib.b64").write_bytes(base64.b64encode(zlib.compress(b"wrong snapshot")))
    with pytest.raises(ValueError, match="checksum mismatch"):
        restore_data(folder, original)
    for name, data in before.items():
        assert (folder / name).read_bytes() == data

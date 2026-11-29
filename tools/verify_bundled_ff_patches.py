#!/usr/bin/env python3
"""Verify the six shipped Free Fire VN packages and catalog."""
from pathlib import Path
import plistlib

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parents[1]
catalog = plistlib.loads((ROOT / "PatchCatalog.dat").read_bytes())
assert len(catalog) == 6, f"Expected six packages, got {len(catalog)}"
ids = set()
paths = set()
for name, data in catalog.items():
    assert (ROOT / name).read_bytes() == data, f"Catalog mismatch: {name}"
    assert data.startswith(b"3105PATCH\0"), f"Bad magic: {name}"
    envelope = plistlib.loads(data[10:])
    key = envelope["publicContentKey"]
    sealed = envelope["encryptedPayload"]
    aad = f'3105PATCH/v{envelope["schemaVersion"]}/payload/{envelope["packageID"]}'.encode()
    payload = plistlib.loads(AESGCM(key).decrypt(sealed[:12], sealed[12:], aad))
    project = payload["project"]
    assert project["id"] == envelope["packageID"], f"ID mismatch: {name}"
    assert set(project.get("bundleIdentifiers", [])) <= {"com.garena.ffvn"}, f"Wrong project app: {name}"
    assert all(d["bundleID"] == "com.garena.ffvn" for d in project.get("directories", [])), f"Wrong directory app: {name}"
    ids.add(project["id"])
    assert project["rules"], f"No file replacement: {name}"
    for rule in project["rules"]:
        assert rule["bundleID"] == "com.garena.ffvn", f"Wrong app: {name}"
        paths.add(rule["relativePath"])
assert len(ids) == 6, "Package IDs must be unique"
assert len(paths) == 1, "Switching logic assumes one shared target path"
print("PASS: six distinct, decodable Free Fire VN packages; one shared target path")

#!/usr/bin/env python3
"""Give each bundled, unprotected patch its own stable package identity."""
from pathlib import Path
import os
import plistlib
import uuid

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parents[1]
MAGIC = b"3105PATCH\0"
NAMESPACE = uuid.UUID("482eb560-a104-44d4-a4b8-d432983fc5e2")

for path in sorted(ROOT.glob("*.3105")):
    raw = path.read_bytes()
    if not raw.startswith(MAGIC):
        raise SystemExit(f"Invalid package: {path.name}")
    envelope = plistlib.loads(raw[len(MAGIC):])
    if envelope["isPasswordProtected"]:
        raise SystemExit(f"Password protected package: {path.name}")
    old_id = envelope["packageID"]
    version = envelope["schemaVersion"]
    key = envelope["publicContentKey"]
    sealed = envelope["encryptedPayload"]
    aad = f"3105PATCH/v{version}/payload/{old_id}".encode()
    payload = plistlib.loads(AESGCM(key).decrypt(sealed[:12], sealed[12:], aad))
    if payload["project"]["id"] != old_id:
        raise SystemExit(f"Project identity mismatch: {path.name}")
    new_id = str(uuid.uuid5(NAMESPACE, path.name)).upper()
    if old_id == new_id:
        print(f"{path.name}: already {new_id}")
        continue
    payload["project"]["id"] = new_id
    envelope["packageID"] = new_id
    nonce = os.urandom(12)
    new_aad = f"3105PATCH/v{version}/payload/{new_id}".encode()
    envelope["encryptedPayload"] = nonce + AESGCM(key).encrypt(
        nonce, plistlib.dumps(payload, fmt=plistlib.FMT_BINARY), new_aad
    )
    path.write_bytes(MAGIC + plistlib.dumps(envelope, fmt=plistlib.FMT_BINARY))
    print(f"{path.name}: {new_id}")

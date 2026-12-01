"""Passphrase encryption for everything published on the public `data` branch.
Envelope: JSON {v, kdf, iter, salt, iv, ct} (base64). AES-256-GCM, key = PBKDF2-HMAC-SHA256(passphrase, salt, iter).
The web app decrypts the same envelope with WebCrypto; the passphrase never leaves the browser."""
from __future__ import annotations

import base64
import json
import os
import sys

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITER = 310_000
b64 = lambda b: base64.b64encode(b).decode()  # noqa: E731


def _key(passphrase: str, salt: bytes, it: int = ITER) -> bytes:
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=it).derive(passphrase.encode())


def encrypt(data: bytes, passphrase: str) -> bytes:
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(_key(passphrase, salt)).encrypt(iv, data, None)
    return json.dumps({"v": 1, "kdf": "PBKDF2-SHA256", "iter": ITER, "salt": b64(salt), "iv": b64(iv), "ct": b64(ct)}).encode()


def decrypt(envelope: bytes, passphrase: str) -> bytes:
    e = json.loads(envelope)
    d = base64.b64decode
    return AESGCM(_key(passphrase, d(e["salt"]), e["iter"])).decrypt(d(e["iv"]), d(e["ct"]), None)


if __name__ == "__main__":   # python -m atlas.crypto enc|dec IN OUT   (passphrase from ATLAS_DATA_KEY)
    mode, src, dst = sys.argv[1:4]
    key = os.environ["ATLAS_DATA_KEY"]
    raw = open(src, "rb").read()
    open(dst, "wb").write(encrypt(raw, key) if mode == "enc" else decrypt(raw, key))

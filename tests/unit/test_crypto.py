import json

import pytest
from cryptography.exceptions import InvalidTag

from atlas.crypto import decrypt, encrypt


def test_roundtrip_and_wrong_key():
    env = encrypt(b"secret jobs", "pass phrase")
    assert b"secret" not in env and decrypt(env, "pass phrase") == b"secret jobs"
    with pytest.raises(InvalidTag):
        decrypt(env, "wrong")

def test_export_encrypts_everything(tmp_path, monkeypatch):
    from atlas.db.store import Store
    from atlas.pipeline.export import export
    monkeypatch.setenv("ATLAS_DATA_KEY", "k")
    export(Store(tmp_path / "t.db"), str(tmp_path / "o"))
    names = sorted(p.name for p in (tmp_path / "o").iterdir())
    assert "jobs.json" not in names and "jobs.json.enc" in names
    assert json.loads((tmp_path / "o" / "meta.json").read_text()) == {"encrypted": True, "format": 1}

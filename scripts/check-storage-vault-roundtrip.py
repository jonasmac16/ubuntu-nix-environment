"""Actual ansible-vault CLI roundtrip using only ephemeral synthetic data."""

import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from vault_enroll import Vault

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    password = root / 'password'
    password.write_text('synthetic-ci-password-not-production\n')
    password.chmod(0o600)
    vault = Vault(password)
    data = {'storage_identities': {'drive-fixture': 'ABCD-1234'}, 'unrelated': 'preserve'}
    ciphertext = vault.encrypt(data)
    path = root / 'fixture.vault'
    path.write_bytes(ciphertext)
    path.chmod(0o600)
    assert vault.read(path) == data
print('Synthetic encrypted Vault CLI roundtrip passed')

"""Encrypted-only enrollment transaction; plaintext exists in process memory.

Use the existing ansible-vault CLI and password workflow. Never write
decrypted YAML to disk, print it, or pass it as a command argument.
"""

import copy
import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from manifest import require, validate
from transaction import snapshot, sync_directory, trusted_directory


def yaml_load(data):
    import yaml
    class UniqueLoader(yaml.SafeLoader):
        pass
    def mapping(loader, node):
        result = {}
        for key, value in node.value:
            k = loader.construct_object(key)
            require(isinstance(k, str) and k not in result, 'unsupported or duplicate Vault YAML key')
            result[k] = loader.construct_object(value, deep=True)
        return result
    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    try:
        value = yaml.load(data, Loader=UniqueLoader)
        require(isinstance(value, dict), 'Vault must contain a YAML mapping')
        return value
    except Exception:
        raise ValueError('Vault YAML cannot be safely parsed') from None


def yaml_dump(data):
    import yaml
    try:
        return yaml.safe_dump(data, sort_keys=False, allow_unicode=True).encode()
    except Exception:
        raise ValueError('Vault YAML cannot be safely serialized') from None


class Vault:
    def __init__(self, password_file=None):
        self.command = shutil.which('ansible-vault')
        require(self.command is not None, 'run enrollment inside the pinned development shell')
        default = Path.home() / '.ansible/vault_pass'
        configured = password_file or os.environ.get('ANSIBLE_VAULT_PASSWORD_FILE')
        self.options = ['--vault-password-file', str(configured or default)] if configured or default.is_file() else ['--ask-vault-pass']

    def run(self, operation, args, data=None):
        result = subprocess.run([self.command, operation, *self.options, *args],
                                input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=180)
        require(result.returncode == 0, 'Ansible Vault operation failed; check local password and configuration')
        return result.stdout

    def read(self, path):
        return yaml_load(self.run('view', [str(path)]))

    def encrypt(self, data):
        result = self.run('encrypt', ['--output', '-'], yaml_dump(data))
        require(result.startswith(b'$ANSIBLE_VAULT;'), 'Vault did not return encrypted ciphertext')
        return result


def update_identity(manifest, updated, data, name, uuid, remove=False):
    """Preserve unrelated values; refuse replacement or reference reuse."""
    result = copy.deepcopy(data)
    identities = result.setdefault('storage_identities', {})
    require(isinstance(identities, dict), 'invalid Vault storage identities mapping')
    ref = 'drive-' + name
    if remove:
        require(ref in identities, 'missing enrolled Vault identity')
        # Do not delete a reference used by any remaining backend.
        require(not any(b.get('identityRef') == ref or b.get('sourceRef') == ref
                        for loc in updated['locations'].values() for b in loc['backends']),
                'Vault identity is still referenced')
        del identities[ref]
    else:
        old = identities.get(ref)
        require(old is None or isinstance(old, str) and old.lower() == uuid.lower(),
                'existing Vault identity differs; explicit replacement required')
        identities[ref] = old if old is not None else uuid
    validate(updated, identities)
    return result


def publish_pair(path, expected, vault, data, publish_manifest, recheck, manifest_unchanged):
    path = Path(path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        return _publish_pair(path, expected, vault, data, publish_manifest, recheck, manifest_unchanged)
    finally:
        os.close(fd)


def _publish_pair(path, expected, vault, data, publish_manifest, recheck, manifest_unchanged):
    """Publish ciphertext first, then manifest; rollback on ordinary failure.

    A process/power interruption between renames may leave an unused Vault
    reference, never an enabled registration with a missing new identity.
    Removal retains the old identity in the Vault until manifest publication
    is complete (caller handles removal separately).
    """
    path = Path(path)
    owner = os.getuid()
    trusted_directory(path.parent, owner)
    require(snapshot(path, owner) == expected, 'Vault changed since review')
    require(expected.content.startswith(b'$ANSIBLE_VAULT;'), 'expected encrypted Vault file')
    ciphertext = vault.encrypt(data)
    staged = None
    published = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.storage-vault-', delete=False) as stream:
            staged = Path(stream.name)
            stream.write(ciphertext)
            stream.flush()
            os.fchmod(stream.fileno(), expected.mode)
            os.fsync(stream.fileno())
        require(vault.read(staged) == data, 'encrypted Vault roundtrip validation failed')
        recheck()
        require(snapshot(path, owner) == expected, 'Vault changed during review')
        os.replace(staged, path)
        sync_directory(path.parent)
        published = snapshot(path, owner)
        try:
            return publish_manifest()
        except BaseException:
            # A manifest rename may have succeeded before a later fsync
            # error. Never remove the identity if manifest state is uncertain.
            require(manifest_unchanged(), 'manifest publication uncertain; retain encrypted identity and review')
            # Restore only if the exact published ciphertext remains.
            require(snapshot(path, owner) == published, 'Vault changed; manual recovery required')
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.storage-vault-restore-', delete=False) as stream:
                restore = Path(stream.name)
                try:
                    stream.write(expected.content)
                    stream.flush()
                    os.fchmod(stream.fileno(), expected.mode)
                    os.fsync(stream.fileno())
                    require(snapshot(path, owner) == published, 'Vault changed; manual recovery required')
                    os.replace(restore, path)
                    sync_directory(path.parent)
                finally:
                    restore.unlink(missing_ok=True)
            raise
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)

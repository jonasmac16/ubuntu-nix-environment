"""Minimal local identity projection, separate from Vault and credentials.

The public manifest digest binds the projection to the configuration and
host. The root-owned runtime file may expose endpoint names and UUIDs
locally, just as fstab and mountinfo do. Never include passwords or keys.
"""

import copy
import hashlib
import json
import os
from pathlib import Path
import stat

from manifest import NETWORK, BLOCK, fields, network_source, require, uuid_value, validate

PATH = Path('/etc/unified-storage/identities.json')


def digest(manifest):
    return hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode()).hexdigest()


def references(effective):
    return {name: b for name, b in effective.items() if b and
            (b['kind'] in NETWORK or (b['kind'] in BLOCK and 'identityRef' in b))}


def project(manifest, host, identities):
    effective = validate(manifest, identities)[host]
    return {'version': 1, 'host': host, 'manifestSha256': digest(manifest),
            'sources': {name: b['source'] for name, b in references(effective).items()}}


def merge(manifest, host, metadata):
    effective = copy.deepcopy(validate(manifest)[host])
    fields(metadata, {'version', 'host', 'manifestSha256', 'sources'}, set(), 'runtime identity')
    require(type(metadata['version']) is int and metadata['version'] == 1
            and metadata['host'] == host and metadata['manifestSha256'] == digest(manifest),
            'runtime identity does not match current host and manifest; reapply reviewed configuration')
    refs = references(effective)
    sources = metadata['sources']
    require(isinstance(sources, dict) and sources.keys() == refs.keys(),
            'runtime identity names do not match manifest')
    for name, backend in refs.items():
        kind = backend['kind']
        backend['source'] = (network_source(kind, sources[name], name) if kind in NETWORK
                             else uuid_value(sources[name], backend['filesystem'], name))
    # Reconstruct the selected host's reference mapping and validate
    # collisions with public UUIDs without requiring other hosts' secrets.
    seen = set()
    for name, backend in effective.items():
        if backend is None or 'source' not in backend:
            continue
        kind = backend['kind']
        source = backend['source']
        key = (kind if kind in NETWORK else 'uuid', source.casefold() if kind == 'smb' or kind in BLOCK else source)
        require(key not in seen, 'duplicate runtime storage source')
        seen.add(key)
    return effective


def read(manifest, host, path=PATH, owner=0):
    effective = validate(manifest)[host]
    if not references(effective):
        return effective
    path = Path(path)
    try:
        parent = path.parent.lstat()
    except FileNotFoundError:
        return effective
    require(stat.S_ISDIR(parent.st_mode) and parent.st_uid == owner
            and not parent.st_mode & 0o022, 'untrusted runtime identity directory')
    parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(parent_fd)
        require(info.st_uid == owner and not info.st_mode & 0o022, 'untrusted runtime identity directory')
        try:
            fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                         dir_fd=parent_fd)
        except FileNotFoundError:
            return effective
        with os.fdopen(fd, 'r', encoding='utf-8') as stream:
            info = os.fstat(stream.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_uid == owner
                    and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o644,
                    'untrusted runtime identity file')
            from manifest import unique_object
            metadata = json.load(stream, object_pairs_hook=unique_object)
    finally:
        os.close(parent_fd)
    return merge(manifest, host, metadata)

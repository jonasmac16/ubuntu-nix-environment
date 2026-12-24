"""Read-only runtime validation of storage identity and credential inputs."""

import argparse
import json
import os
from pathlib import Path
import pwd
import socket
import subprocess
import sys

from credential_store import verify_ssh_bytes
from fstab import render
from manifest import HOSTS, ManifestError, fields, load, require, unique_object, validate
from network import credential_files
from runtime_identity import project


def prepare(manifest, host, home, uid, gid, identities, credentials, verify=verify_ssh_bytes):
    """Return in-memory candidate entries, credential bundles and projection.

    No secret values are emitted. No file, package or mount state is changed.
    """
    require(isinstance(identities, dict) and isinstance(credentials, dict),
            'invalid storage runtime mappings')
    effective = validate(manifest, identities)[host]
    entries, bundles = {}, {}
    for name, backend in effective.items():
        if backend is None or backend['kind'] == 'sync':
            continue
        entries[name] = render(home, name, backend, uid, gid)
        files = credential_files(name, backend, credentials)
        if files:
            bundle = {Path(path).name: data for path, data in files.items()}
            if 'identity' in bundle:
                verify(bundle['identity'], bundle['known_hosts'])
            bundles[name] = bundle
    return entries, bundles, project(manifest, host, identities)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--host', required=True, choices=HOSTS)
    args = parser.parse_args()
    try:
        require(os.geteuid() == 0 and socket.gethostname().split('.')[0] == args.host,
                'wrong local host or privilege')
        account = pwd.getpwnam('jonas')
        data = json.load(sys.stdin, object_pairs_hook=unique_object)
        fields(data, {'identities', 'credentials'}, set(), 'runtime storage input')
        manifest = load(args.manifest)
        prepare(manifest, args.host, account.pw_dir, account.pw_uid, account.pw_gid,
                data['identities'], data['credentials'])
        from provision import packages
        print(json.dumps({'packages': packages(validate(manifest, data['identities'])[args.host])}))
        return 0
    except (ManifestError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        # No exception details: even a parser or subprocess error could
        # contain private identity or credential values.
        print('storage runtime validation failed; review local manifest and encrypted Vault', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

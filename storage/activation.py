"""Systemd activation orchestration for reviewed network fstab entries.

No persistent unit files are created. Callers must hold the provisioning
lock, publish a verified candidate, provision credentials, and verify
mount identity/ancestry before invoking this helper. Never invoke it
against real mounts without separate deployment authorization.
"""

from dataclasses import dataclass
from pathlib import Path
import subprocess

from fstab import source_key, unit_name
from manifest import require
from status import classify, read_mounts, read_devices
from manifest import BLOCK, NETWORK


class ActivationError(RuntimeError):
    pass


@dataclass(frozen=True)
class Action:
    name: str
    entry: object
    backend: dict
    mount: str
    automount: str | None


def actions(home, desired, effective, escape=unit_name):
    """Select only network units; on-demand never starts the mount unit."""
    result = []
    for name, entry in desired.items():
        backend = effective[name]
        require(backend["kind"] in NETWORK | BLOCK and backend.get("filesystem") != "btrfs",
                "unsupported activation backend")
        require(entry.target == home + '/Storage/' + name, 'unexpected activation target')
        mount = escape(entry.target, 'mount')
        auto = escape(entry.target, 'automount') if backend['mountPolicy'] == 'on-demand' else None
        require(('x-systemd.automount' in entry.options.split(',')) == (auto is not None),
                'mount policy does not match candidate')
        result.append(Action(name, entry, backend, mount, auto))
    return result


class Systemd:
    """Narrow distro systemctl adapter. Never emit command output or sources."""

    def call(self, *args):
        try:
            result = subprocess.run(['/usr/bin/systemctl', *args], check=True,
                                    capture_output=True, text=True, timeout=60)
            return result.stdout
        except (OSError, subprocess.SubprocessError):
            raise ActivationError('systemd storage operation failed; inspect local unit state') from None

    def show(self, unit):
        try:
            result = subprocess.run(['/usr/bin/systemctl', 'show', '--no-pager',
                                     '--property=LoadState,ActiveState,FragmentPath,SourcePath,DropInPaths,Where,What,Type,Options', unit],
                                    capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            raise ActivationError('systemd unit inspection failed') from None
        info = dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)
        require(result.returncode == 0 or info.get('LoadState') == 'not-found',
                'systemd unit inspection failed')
        # Active mount properties may describe kernel-normalized options.
        # Read the exact generated configuration for the ownership check.
        fragment = info.get('FragmentPath', '')
        if unit.endswith('.mount') and info.get('SourcePath') == '/etc/fstab' and fragment in (
                str(Path('/run/systemd') / d / unit) for d in ('generator', 'generator.early', 'generator.late')):
            section = None
            values = {}
            for line in Path(fragment).read_text().splitlines():
                if line.startswith('[') and line.endswith(']'):
                    section = line
                elif section == '[Mount]' and '=' in line:
                    key, value = line.split('=', 1)
                    if key in ('What', 'Where', 'Type', 'Options'):
                        require(key not in values, 'ambiguous generated mount configuration')
                        values[key] = value.replace('%%', '%')
            info.update(values)
        return info

    def reload(self):
        self.call('daemon-reload')

    def start(self, unit):
        self.call('start', unit)

    def stop(self, unit):
        self.call('stop', unit)


def generated(info, unit, entry, automount=False):
    """Refuse native, transient, overridden or unexpected generated units."""
    fragment = info.get('FragmentPath', '')
    require(info.get('LoadState') == 'loaded' and info.get('SourcePath') == '/etc/fstab'
            and fragment in tuple(str(Path('/run/systemd') / d / unit)
                                  for d in ('generator', 'generator.early', 'generator.late'))
            and not info.get('DropInPaths') and info.get('Where') == entry.target,
            'unexpected systemd unit ownership or target')
    if automount:
        return
    require(info.get('Type') == entry.filesystem, 'unexpected generated filesystem type')
    from fstab import Entry
    observed = Entry(info.get('What', ''), entry.target, entry.filesystem, '')
    def alias(source):
        prefix = '/dev/disk/by-uuid/'
        return source[len(prefix):] if source.startswith(prefix) else None
    require(source_key(observed, alias) == source_key(entry, alias),
            'unexpected generated mount source')
    # Generator may strip its own x-systemd options and fstab-only flags.
    # All actual mount options must remain, including security controls.
    expected = {o for o in entry.options.split(',') if not o.startswith('x-systemd.')
                and o not in ('defaults', 'nofail', '_netdev')}
    observed = {o for o in info.get('Options', '').split(',') if o and not o.startswith('x-systemd.')
                and o not in ('defaults', 'nofail', '_netdev')}
    require(expected == observed, 'generated mount options differ from reviewed candidate')


def activate(home, plan, systemd, mounts=read_mounts, changed=False, devices=read_devices):
    """Arm/start only reviewed units, returning units started by this call.

    A failure raises ActivationError with a list of attempted units for
    the caller's rollback. It does not silently restore fstab or stop
    pre-existing mounts. A newly armed automount may be triggered by
    another consumer, so rollback must recheck actual mount state.
    """
    attempted = []
    try:
        if changed:
            systemd.reload()
        for action in plan:
            generated(systemd.show(action.mount), action.mount, action.entry)
            if action.automount:
                generated(systemd.show(action.automount), action.automount, action.entry, automount=True)
            state, _ = classify(home + '/Storage', action.name, action.backend, mounts(), devices() if action.backend['kind'] in BLOCK else [])
            unit = action.automount or action.mount
            active = systemd.show(unit).get('ActiveState')
            if active == 'active':
                require(state in (('automount armed', 'mounted expected source') if action.automount
                                  else ('mounted expected source',)), 'active unit has wrong mount identity')
                continue
            require(active in ('inactive', 'failed') and state == 'absent',
                    'unexpected active mount or unit state; review manually')
            if action.backend['kind'] in BLOCK and not action.automount:
                matches = [d for d in devices() if isinstance(d.get('uuid'), str)
                           and d['uuid'].lower() == action.backend['source'].lower()]
                require(len(matches) <= 1, 'duplicate filesystem UUID')
                if not matches:
                    continue  # absent optional always drive; explicit start after reconnect
            attempted.append(action)
            systemd.start(unit)
            state, _ = classify(home + '/Storage', action.name, action.backend, mounts(), devices() if action.backend['kind'] in BLOCK else [])
            require(systemd.show(unit).get('ActiveState') == 'active'
                    and state in (('automount armed', 'mounted expected source') if action.automount
                                  else ('mounted expected source',)),
                    'storage activation identity verification failed')
        return attempted
    except (ValueError, ActivationError, OSError) as error:
        failure = ActivationError('storage activation failed; reviewed rollback required')
        failure.attempted = tuple(attempted)
        raise failure from None


def stop_attempted(home, attempted, systemd, mounts=read_mounts, devices=read_devices):
    """Stop only units this transaction attempted to start, never force.

    If a newly armed automount has been accessed, stop its trigger first,
    then refuse automatic rollback while a real filesystem is mounted.
    An operator must review consumers and safely unmount before restoring
    fstab. Any unexpected mount identity also requires manual recovery.
    """
    for action in reversed(attempted):
        state, _ = classify(home + '/Storage', action.name, action.backend, mounts(), devices() if action.backend['kind'] in BLOCK else [])
        require(state in ('absent', 'automount armed', 'mounted expected source'),
                'unexpected mount during rollback; manual recovery required')
        if action.automount:
            generated(systemd.show(action.automount), action.automount, action.entry, automount=True)
            if systemd.show(action.automount).get('ActiveState') != 'inactive':
                systemd.stop(action.automount)
            require(systemd.show(action.automount).get('ActiveState') == 'inactive',
                    'automount rollback incomplete')
            state, _ = classify(home + '/Storage', action.name, action.backend, mounts(), devices() if action.backend['kind'] in BLOCK else [])
            require(state == 'absent', 'automount was accessed; safe unmount and manual recovery required')
        else:
            generated(systemd.show(action.mount), action.mount, action.entry)
            if systemd.show(action.mount).get('ActiveState') != 'inactive':
                systemd.stop(action.mount)
            state, _ = classify(home + '/Storage', action.name, action.backend, mounts(), devices() if action.backend['kind'] in BLOCK else [])
            require(systemd.show(action.mount).get('ActiveState') == 'inactive' and state == 'absent',
                    'mount rollback incomplete; manual recovery required')

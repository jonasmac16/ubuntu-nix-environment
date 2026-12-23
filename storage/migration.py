"""Explicit fstab adoption/migration preview, not a privileged executor.

A reviewed candidate is bound to the exact original fstab and observed
mount state. Callers must separately verify live identity, unit ownership,
consumer shutdown, target anchors, distro validation and recovery before
publication. No command here mounts, unmounts or writes any file.
"""

from dataclasses import dataclass
import hashlib
import json
import posixpath

from fstab import MARKER, candidate, parse, source_key, target_for
from manifest import require


@dataclass(frozen=True)
class Preview:
    operation: str
    name: str
    old_target: str
    new_target: str
    policy_differs: bool
    active: bool
    approval: str
    text: str


def below(path, root):
    return path == root or path.startswith(root + '/')


def overlap(a, b):
    return below(a, b) or below(b, a)


def safe_old_target(target, home):
    # Only explicit data mount paths are accepted. No system mount or
    # ambiguous ancestry; other paths require manual administrator review.
    return (isinstance(target, str) and target.startswith('/')
            and posixpath.normpath(target) == target
            and not target.startswith('//')
            and any(target.startswith(p + '/') for p in ('/mnt', '/media', home + '/Storage')))


def preview(text, home, name, desired, active_targets, resolve_alias):
    """Return a candidate for one unambiguous existing unmanaged entry.

    Adoption preserves the exact original line, including options and
    comments, and requires its effective configuration to equal the
    desired entry. Policy differences must be reviewed separately.
    Migration replaces only the selected line and requires the old and
    new paths to be inactive. Active migration is never attempted here.
    """
    target = target_for(home, name)
    require(desired.target == target, 'unexpected desired target')
    lines, records = parse(text)
    key = source_key(desired, resolve_alias)
    require(key[0] in ('uuid', 'nfs', 'smb', 'sshfs'), 'unsupported migration source')
    matches = []
    for record in records:
        entry = record.entry
        alias = entry.source.startswith(('UUID=', 'LABEL=', 'PARTUUID=', 'PARTLABEL=', '/dev/'))
        network_types = {'nfs': ('nfs', 'nfs4'), 'smb': ('cifs', 'smb3'),
                         'sshfs': ('fuse.sshfs', 'sshfs')}
        if (key[0] == 'uuid' and alias) or entry.filesystem in network_types.get(key[0], ()):
            if source_key(entry, resolve_alias) == key:
                matches.append(record)
    require(len(matches) == 1, 'expected one unambiguous existing fstab source')
    record = matches[0]
    old = record.entry
    require(record.owner is None, 'source already managed; use reviewed cleanup/convergence')
    require(safe_old_target(old.target, home), 'system or unsupported old mount target')
    require(old.filesystem == desired.filesystem, 'filesystem type differs; review manually')
    require(not {'bind', 'rbind', 'loop'}.intersection(old.options.split(',')),
            'bind or loop migration requires manual review')
    require(old.filesystem != 'btrfs', 'Btrfs migration requires topology/subvolume verification')
    for other in records:
        if other == record or other.entry.target == '/':
            continue
        # A separately mounted home is a normal ancestor of Storage, not
        # an overlapping data mount. Never exempt a Storage-root mount.
        if other.entry.target in ('/home', home) and below(target, other.entry.target):
            continue
        require(not overlap(other.entry.target, old.target)
                and not overlap(other.entry.target, target),
                'overlapping persistent mount; review manually')
    active_targets = tuple(sorted(active_targets))
    # Ancestor mounts such as /home are normal. Descendants or a Storage
    # root mount are not safe to move/adopt through.
    require(not any(t == home + '/Storage' or
                    (t != old.target and below(t, old.target)) or
                    (t != target and below(t, target)) for t in active_targets),
            'overlapping active mount; review manually')
    active = old.target in active_targets
    same_policy = (old.options == desired.options and old.dump == desired.dump
                   and old.pass_no == desired.pass_no)
    operation = 'adopt' if old.target == target else 'migrate'
    if operation == 'adopt':
        require(same_policy, 'existing mount policy differs; reconcile explicitly before adoption')
        # Preserve byte-for-byte old line, including aliases and comments.
        replacement = MARKER + name + '\n' + lines[record.line]
    else:
        require(not active and target not in active_targets,
                'old or new mount is active; stop consumers and unmount safely before migration')
        replacement = MARKER + name + '\n' + desired.line()
    result = ''.join(replacement if i == record.line else line for i, line in enumerate(lines))
    _, final = parse(result)
    owned = [r for r in final if r.owner == name]
    require(len(owned) == 1 and owned[0].entry.target == target,
            'candidate ownership verification failed')
    # A matching alias in an adopted entry is retained, not normalized.
    # The normal convergence planner must not be allowed to silently
    # rewrite it while active; compare against the adopted effective entry.
    desired_owned = {r.owner: r.entry for r in final if r.owner is not None}
    require(candidate(result, home, desired_owned, active_targets, resolve_alias) == result,
            'candidate would alter unrelated managed entries')
    digest = hashlib.sha256(json.dumps(
        [text, result, list(active_targets), name, operation],
        ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    return Preview(operation, name, old.target, target, not same_policy, active, digest, result)


def approved(text, home, name, desired, active_targets, resolve_alias, approval):
    """Recompute and reject stale approvals; still no privileged writes."""
    result = preview(text, home, name, desired, active_targets, resolve_alias)
    require(isinstance(approval, str) and approval == result.approval,
            'migration preview changed; obtain a new explicit approval')
    return result.text

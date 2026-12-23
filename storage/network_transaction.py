"""Compose reviewed network fstab publication and activation.

The caller owns root-only credential/runtime metadata publication, the
provisioning lock, safe anchors, distro package installation and complete
preflight. This transaction only changes fstab and the reviewed generated
units. It must not be called against a live host without authorization.
"""

from pathlib import Path

from activation import ActivationError, activate, stop_attempted
from transaction import publish, snapshot


class ApplyError(RuntimeError):
    """Redacted recovery state; no fstab contents or credential values."""

    def __init__(self, message, recovery_required):
        super().__init__(message)
        self.recovery_required = recovery_required


def converge(home, plan, fstab_path, expected, candidate, backup_dir,
             verify, revalidate, systemd, mounts, check=False, owner=0):
    """Publish reviewed bytes and activate only selected network units.

    verify is the distro candidate validator; revalidate must check the
    mount/anchor/credential/unit state immediately before mutation.
    A check-mode call only revalidates and reports whether a change would
    be needed; it never writes or starts units. The caller must validate
    the candidate separately in read-only check mode where feasible.
    """
    fstab_path = Path(fstab_path)
    if snapshot(fstab_path, owner) != expected:
        raise ApplyError('fstab changed since review; repeat preflight', False)
    revalidate()
    if check:
        return candidate != expected.content
    published = None
    attempted = ()
    try:
        def verify_and_revalidate(staged):
            verify(staged)
            revalidate()
        published, _ = publish(fstab_path, expected, candidate, backup_dir,
                               verify_and_revalidate, owner=owner)
        # If state changed after publication, restore only when the
        # reviewed prior state can be recovered safely.
        revalidate()
        attempted = activate(home, plan, systemd, mounts,
                             changed=published.content != expected.content)
        return published.content != expected.content or bool(attempted)
    except Exception as error:
        if isinstance(error, ActivationError):
            attempted = getattr(error, 'attempted', ())
        try:
            if published is None:
                # Publication may have failed after rename. Do not guess
                # whether it is safe to remove any credentials or entries.
                if snapshot(fstab_path, owner) != expected:
                    raise ApplyError('fstab publication state uncertain; manual recovery required', True)
                raise ApplyError('storage transaction refused before publication', False)
            if attempted:
                stop_attempted(home, attempted, systemd, mounts)
            if published.content != expected.content:
                # If mount/anchor state is no longer safe, preserve the
                # candidate and report manual recovery rather than guessing.
                revalidate()
                # Revalidate against the post-publication snapshot; never
                # clobber unrelated administrator edits during recovery.
                restored, _ = publish(fstab_path, published, expected.content,
                                      backup_dir, verify, owner=owner)
                systemd.reload()
                if restored.content != expected.content:
                    raise ApplyError('fstab rollback could not be verified', True)
        except ApplyError:
            raise
        except Exception:
            raise ApplyError('storage rollback incomplete; preserve credentials and review local state', True) from None
        raise ApplyError('storage activation failed; reviewed fstab state restored', False) from None

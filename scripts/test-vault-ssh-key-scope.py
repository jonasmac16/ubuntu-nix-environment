"""Regression tests for the legacy shared SSH key allowlist.

The encrypted Vault may contain a legacy shared key for the two original
machines. A newly added host must receive only its own host-specific key.
"""

from pathlib import Path

import yaml
from jinja2 import Environment, StrictUndefined

repo = Path(__file__).resolve().parent.parent
play = yaml.safe_load((repo / "ansible/tasks/vault-ssh.yml").read_text())
expression = play[2]["ansible.builtin.set_fact"]["host_ssh_private_key"]
template = Environment(undefined=StrictUndefined).from_string(expression)

legacy = {"vault_ssh_private_key": "legacy-shared-key",
          "vault_host_ssh_private_keys": {}}

# The compatibility key remains available to the two original machines.
for host in ("workstation-orcrb", "laptop-xps"):
    actual = template.render(inventory_hostname=host, **legacy)
    assert actual == "legacy-shared-key", (host, actual)

# The newer machine must not inherit another host's private identity.
actual = template.render(inventory_hostname="laptop-xps-2in1", **legacy)
assert actual == "", actual

# An explicit host-specific key takes precedence over the legacy fallback.
specific = {
    "vault_ssh_private_key": "legacy-shared-key",
    "vault_host_ssh_private_keys": {"laptop-xps-2in1": "2in1-private-key"},
}
actual = template.render(inventory_hostname="laptop-xps-2in1", **specific)
assert actual == "2in1-private-key", actual

# Missing legacy and host-specific values remain an empty/no-op key.
actual = template.render(inventory_hostname="laptop-xps-2in1",
                         vault_host_ssh_private_keys={})
assert actual == "", actual

print("Legacy SSH key fallback is restricted to the two original hosts.")

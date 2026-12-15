"""Conservative minimum: unpacked substitutes plus 512 MiB reserve."""
import math
import re
import sys

text = sys.stdin.read()
total = 512 * 1024**2
for line in text.splitlines():
    if "will be fetched" not in line:
        continue
    match = re.search(r", ([0-9.]+) (B|KiB|MiB|GiB|TiB) unpacked\)", line)
    if not match:
        raise ValueError("Unrecognized download size")
    total += math.ceil(float(match[1]) * 1024**["B", "KiB", "MiB", "GiB", "TiB"].index(match[2]))
print(total)

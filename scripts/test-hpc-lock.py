"""Exercise contention, release and exit propagation without Nix."""
import pathlib
import subprocess
import sys
import tempfile

helper = pathlib.Path(__file__).with_name("hpc-lock.py")
with tempfile.TemporaryDirectory() as tmp:
    lock = str(pathlib.Path(tmp) / "lock")
    prefix = [sys.executable, str(helper), lock]
    holder = subprocess.Popen(
        prefix + [sys.executable, "-u", "-c", "import time; print('held'); time.sleep(60)"],
        stdout=subprocess.PIPE, text=True,
    )
    try:
        assert holder.stdout.readline().strip() == "held"
        assert subprocess.run(prefix + ["true"]).returncode == 75
    finally:
        holder.terminate()
        holder.wait(timeout=10)
    assert subprocess.run(prefix + ["true"]).returncode == 0
    assert subprocess.run(prefix + ["sh", "-c", "exit 17"]).returncode == 17

    shared = [sys.executable, str(helper), "--shared", lock]
    reader = subprocess.Popen(
        shared + [sys.executable, "-u", "-c", "import time; print('held'); time.sleep(60)"],
        stdout=subprocess.PIPE, text=True,
    )
    try:
        assert reader.stdout.readline().strip() == "held"
        assert subprocess.run(shared + ["true"]).returncode == 0
        assert subprocess.run(prefix + ["true"]).returncode == 75
    finally:
        reader.terminate()
        reader.wait(timeout=10)
    assert subprocess.run(prefix + ["true"]).returncode == 0
    writer = subprocess.Popen(
        prefix + [sys.executable, "-u", "-c", "import time; print('held'); time.sleep(60)"],
        stdout=subprocess.PIPE, text=True,
    )
    try:
        assert writer.stdout.readline().strip() == "held"
        assert subprocess.run(shared + ["true"]).returncode == 75
    finally:
        writer.terminate()
        writer.wait(timeout=10)
    assert subprocess.run(shared + ["true"]).returncode == 0

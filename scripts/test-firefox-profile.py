"""Exercise Cascade profile discovery and non-destructive linking."""
import importlib.util
from pathlib import Path
import tempfile

repo = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "cascade_install", repo / "home/applications/firefox/cascade/install.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "firefox"
    root.mkdir()
    source = Path(tmp) / "css"
    source.mkdir()
    for name in module.NAMES:
        (source / name).write_text("/* managed */")
    assert not module.apply(root, source)
    a = root / "a.default"
    b = root / "b.default"
    a.mkdir()
    b.mkdir()
    ini = root / "profiles.ini"
    first = "[Profile0]\nPath=a.default\nIsRelative=1\nDefault=1\n"
    second = "[Profile1]\nPath=b.default\nIsRelative=1\n"
    ini.write_text(first + second)
    assert module.discover(root) == a
    assert module.discover(root, "b.default") == b
    assert module.discover(root, "../outside") is None
    ini.write_text(first + second + "[InstallABC]\nDefault=b.default\n")
    assert module.discover(root) == b
    ini.write_text(first + second + "[InstallABC]\nDefault=b.default\n[InstallDEF]\nDefault=a.default\n")
    assert module.discover(root) is None
    ini.write_text(first + second)
    chrome = a / "chrome"
    chrome.mkdir()
    custom = chrome / "userChrome.css"
    custom.write_text("/* personal */")
    assert not module.apply(root, source)
    assert custom.read_text() == "/* personal */"
    assert not (chrome / "userContent.css").exists()
    custom.unlink()
    assert module.apply(root, source)
    assert module.apply(root, source)
    assert custom.readlink() == source / "userChrome.css"
    assert module.apply(root, source, remove=True)
    assert not custom.is_symlink()
    assert ini.read_text() == first + second

print("Firefox profile discovery and CSS ownership checks passed.")

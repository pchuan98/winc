"""Build and launch Winc with workspace-local data on Windows."""
import os
import subprocess
import sys
from workspace import patched_source, root, target_dir

source = patched_source()
data = root / ".winc-conf"
bin_dir = target_dir / "debug"

subprocess.run(
    ["cargo", "build", "--locked", "-p", "winc", "-p", "winc-pty"],
    cwd=source, check=True,
)

# A blank config prevents Winc from importing the installed editor's session.
data.mkdir(exist_ok=True)
config = data / "config.json"
if not config.exists():
    with config.open("x", encoding="utf-8") as stream:
        stream.write("{}\n")

# Winc discovers portable data beside its executable.
link = bin_dir / "data"
if not os.path.lexists(link):
    import _winapi
    _winapi.CreateJunction(str(data), str(link))
if not link.is_dir() or not link.samefile(data):
    raise SystemExit(f"Unexpected Winc data directory: {link}")

subprocess.run([bin_dir / "winc.exe"], cwd=root, stdout=sys.stdout, stderr=sys.stderr, check=True)

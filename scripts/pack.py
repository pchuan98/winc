"""Build one Windows x64 Siph package from the current source."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile
from pack_plugins import package_plugins
from workspace import patched_source, root, target_dir

output = root / "dist/windows/winc.siph"
target = "windows-x86_64"


def copy_conpty(stage):
    # Match the Microsoft package pinned in release/windows/conpty.ps1.
    version = "1.25.260930003"
    expected = "02b07b349af66d801159bdf9e440d4a1ce78bb951f37fc8609731665afdae7ee"
    cache = root / ".build" / f"conpty-{version}.nupkg"
    if not cache.is_file() or hashlib.sha256(cache.read_bytes()).hexdigest() != expected:
        package = "microsoft.windows.console.conpty"
        url = f"https://api.nuget.org/v3-flatcontainer/{package}/{version}/{package}.{version}.nupkg"
        with urlopen(url, timeout=60) as response:
            content = response.read()
        if hashlib.sha256(content).hexdigest() != expected:
            raise SystemExit("ConPTY package checksum mismatch")
        cache.parent.mkdir(exist_ok=True)
        cache.write_bytes(content)
    with ZipFile(cache) as archive:
        for entry in ("runtimes/win-x64/native/conpty.dll", "build/native/runtimes/x64/OpenConsole.exe"):
            (stage / Path(entry).name).write_bytes(archive.read(entry))


def manifest_hashes(folder):
    return {p.parent.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.glob("*/plugin.json"))}


def pack(stage, source, version, manifests):
    release = target_dir / "release"
    for name in ("winc.exe", "winc-pty.exe"):
        shutil.copyfile(release / name, stage / name)
    # Siph hard-links native entries into its bin directory. Use the upstream
    # launcher so the detached window finds the PTY and plugins beside winc.exe.
    (stage / "bin").mkdir()
    shutil.copyfile(source / "release/windows/winc.cmd", stage / "bin/winc.cmd")
    for plugin_id, archive in package_plugins(release / "winc.exe", stage / "archives"):
        with ZipFile(archive) as plugin:
            plugin.extractall(stage / "bundled-plugins" / plugin_id)
    if manifest_hashes(stage / "bundled-plugins") != manifests:
        raise SystemExit("Bundled manifests changed during the build. Run just pack again.")
    copy_conpty(stage)
    for name in ("LICENSE", "NOTICE", "crates/winc-app/assets/winc.ico"):
        shutil.copy(source / name, stage)
    (stage / "siph.toml").write_text(f"""[package]
name = "winc"
version = {json.dumps(version)}

[build]
include = ["bin/winc.cmd", "winc.exe", "winc-pty.exe", "conpty.dll", "OpenConsole.exe",
           "winc.ico", "LICENSE", "NOTICE", "bundled-plugins"]

[commands.winc]
entry = "bin/winc.cmd"
runtime = "cmd"
""", encoding="utf-8")
    subprocess.run(["siph", "pack", "--target", target, output.name], cwd=stage, check=True)

    # Siph requires a new directory. Keep the previous build until packing succeeds.
    old = stage / "previous"
    if output.exists():
        if output.is_symlink() or output.is_junction() or json.loads((output / "manifest.json").read_bytes())["name"] != "winc":
            raise SystemExit(f"Unexpected package directory: {output}")
        output.rename(old)
    try:
        (stage / output.name).rename(output)
    except OSError:
        if old.exists():
            old.rename(output)
        raise
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", nargs="?", help="Siph package version (defaults to winc/VERSION)")
    args = parser.parse_args()
    if args.version and not re.fullmatch(
        r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"
        r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
        r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?",
        args.version,
    ):
        parser.error("Expected a package version such as 0.3.1031 or 0.3.1031-rc.1")
    with patched_source() as source:
        version = args.version or (source / "VERSION").read_text(encoding="utf-8").strip()
        if "host: x86_64-pc-windows-" not in subprocess.check_output(["rustc", "-vV"], cwd=source, text=True):
            raise SystemExit("Expected a Windows x64 Rust toolchain")
        manifests = manifest_hashes(root / "plugins")
        env = dict(os.environ, WINC_BUNDLED_MANIFESTS=",".join(manifests.values()))
        subprocess.run(["cargo", "build", "--release", "--locked", "-p", "winc", "-p", "winc-pty"],
                       cwd=source, env=env, check=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as tmp:
            pack(Path(tmp), source, version, manifests)

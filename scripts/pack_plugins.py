"""Package each local plugin as a separate installable ZIP."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from workspace import patched_source, root, target_dir


def package_plugins(cli, destination):
    """Use the same CLI validation and file selection for both package formats."""
    # An incompatible CLI can silently omit code plugin entry points from a ZIP.
    # A Siph version override only changes the package label.
    version = (root / "winc/VERSION").read_text(encoding="utf-8").strip()
    actual = subprocess.check_output([cli, "--version"], cwd=root, text=True).strip()
    if actual != f"winc {version}":
        raise SystemExit(
            f"{cli} reports {actual!r}, expected winc {version}. "
            "Rebuild the winc-version crate before packaging plugins."
        )
    manifests = sorted((root / "plugins").glob("*/plugin.json"))
    if not manifests:
        raise SystemExit("No plugins found in plugins/")

    for manifest in manifests:
        plugin = manifest.parent
        info = json.loads(manifest.read_bytes())
        version = info["version"]
        if info["id"] != plugin.name or not version or any(c in version for c in "/\\:"):
            raise SystemExit(f"Invalid plugin ID or version in {manifest}")
        dest = destination / plugin.name
        dest.mkdir(parents=True, exist_ok=True)
        archive = dest / f"{plugin.name}-{version}.zip"
        with TemporaryDirectory(dir=dest) as tmp:
            output = Path(tmp) / archive.name
            subprocess.run([cli, "plugin", "pack", plugin, "-o", output],
                           cwd=root, check=True)
            output.replace(archive)
        yield plugin.name, archive


def main():
    with patched_source() as source:
        subprocess.run(["cargo", "build", "--locked", "-p", "winc"], cwd=source, check=True)
    cli = target_dir / "debug" / "winc.exe"
    for _, archive in package_plugins(cli, root / "dist"):
        print(archive)


if __name__ == "__main__":
    main()

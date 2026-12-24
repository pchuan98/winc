"""Prepare a patched build tree without changing the upstream checkout."""
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
target_dir = root / "winc/target"  # Shared Cargo cache configured in .cargo/config.toml.


def patched_source():
    upstream = root / "winc"
    if not (upstream / ".git").exists():
        subprocess.run(["git", "submodule", "update", "--init", "--", "winc"], cwd=root, check=True)
    base = subprocess.check_output(["git", "rev-parse", ":winc"], cwd=root).decode().strip()
    patches = [(p.name, p.read_bytes()) for p in sorted((root / "patches").glob("*.patch"))]
    if not patches:
        raise SystemExit("No patches found in patches/")
    digest = sha256(base.encode())
    for name, content in patches:
        digest.update(name.encode() + b"\0" + sha256(content).digest())
    key = digest.hexdigest()[:16]
    source = root / ".build" / f"winc-{key}"
    if source.is_dir():
        return source

    source.parent.mkdir(exist_ok=True)
    # Only expose a complete checkout after the entire series applies.
    with TemporaryDirectory(dir=source.parent) as tmp:
        tree = Path(tmp) / "source"
        subprocess.run(["git", "clone", "--quiet", "--local", "--no-checkout",
                        "--config", "core.autocrlf=false", str(upstream), str(tree)], check=True)
        subprocess.run(["git", "checkout", "--quiet", "--detach", base], cwd=tree, check=True)
        for name, content in patches:
            result = subprocess.run(["git", "apply", "--index", "--whitespace=error", "-"],
                                    input=content, cwd=tree)
            if result.returncode:
                raise SystemExit(f"Failed to apply patches/{name} on {base}")
        tree.rename(source)
    return source

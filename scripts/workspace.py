"""Apply host patches in place. Use a temporary Git index for verification."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
source = root / "winc"
target_dir = source / "target"
cache = root / ".build" / "patched-times.json"


def git(*args, data=None, index=None):
    env = dict(os.environ, GIT_INDEX_FILE=str(index)) if index else None
    return subprocess.check_output(["git", *args], cwd=source, env=env, input=data)


def series():
    if not (source / ".git").exists():
        subprocess.run(["git", "submodule", "update", "--init", "--", "winc"], cwd=root, check=True)
    base = subprocess.check_output(["git", "rev-parse", ":winc"], cwd=root).strip()
    if git("rev-parse", "HEAD").strip() != base:
        raise SystemExit("winc/ HEAD differs from the parent index (:winc).")
    patches = {p: p.read_bytes() for p in sorted((root / "patches").glob("*.patch"))}
    if not patches:
        raise SystemExit("No patches found in patches/")
    return patches


def diff(*trees):
    return git("diff", "--binary", "--full-index", "--no-renames", "--no-ext-diff",
               "--src-prefix=a/", "--dst-prefix=b/", *trees, "--")


def replay(patches, base="HEAD"):
    with TemporaryDirectory() as tmp:
        index = Path(tmp) / "index"
        git("read-tree", base, index=index)
        for path, content in patches.items():
            try:
                git("apply", "--cached", "--whitespace=error", "-", index=index, data=content)
            except subprocess.CalledProcessError:
                raise SystemExit(f"Cannot apply {path.name}. Source left intact.") from None
        return git("write-tree", index=index).decode().strip()


def staged():
    return git("write-tree").decode().strip()


def patched_files(tree):
    names = git("diff", "--no-renames", "--name-only", "--diff-filter=AM", "-z", "HEAD", tree)
    for name in names.decode().split("\0"):
        path = source / name
        if name and path.is_file() and not path.is_symlink():
            yield name, path


def prepare():
    tree = replay(series())
    if staged() == tree:
        return tree, False  # Explicit edit session owns the checkout.
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise SystemExit("Unexpected changes in winc/. Resolve them before applying patches.")
    git("apply", "--index", "-", data=diff("HEAD", tree))
    # Reapplying identical blobs should not invalidate Cargo freshness checks.
    try:
        saved = json.loads(cache.read_bytes())
    except (OSError, ValueError):
        saved = {}
    if saved.get("tree") == tree:
        for name, path in patched_files(tree):
            if name in saved["times"]:
                os.utime(path, ns=(path.stat().st_atime_ns, saved["times"][name]))
        git("update-index", "--refresh")
    return tree, True


def clean(tree):
    if staged() != tree or diff():
        raise SystemExit("Unsynced edits in winc/. Keeping the working tree.")
    times = {name: path.stat().st_mtime_ns for name, path in patched_files(tree)}
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps(dict(tree=tree, times=times)), encoding="utf8")
    git("apply", "--index", "--reverse", "-", data=diff("HEAD", tree))


@contextmanager
def patched_source():
    tree, owned = prepare()
    try:
        yield source
    finally:
        if owned:
            clean(tree)


def sync(number):
    patches = series()
    original = patches.copy()
    paths = list(patches)
    matches = [p for p in paths if p.name.startswith(number + "-")]
    if len(matches) == 1:
        path = matches[0]
    elif re.fullmatch(r"[0-9]{2}-[a-z0-9-]+\.patch", number) and number[:2] > paths[-1].name[:2]:
        path = paths[-1].with_name(number)
    else:
        raise SystemExit("Specify an existing patch number or a new NN-description.patch.")
    tree = replay(patches)
    if staged() != tree:
        raise SystemExit("Expected the original staged series. Leave edits unstaged.")
    if git("ls-files", "--others", "--exclude-standard"):
        raise SystemExit("Register new source files with git -C winc add -N before syncing.")
    edits = diff()
    if edits:
        expected = replay({path: edits}, tree)
        if path in patches:
            before = replay({p: patches[p] for p in paths[:paths.index(path)]})
            step = replay({path: patches[path]}, before)
            updated = replay({path: edits}, step)
            patches[path] = diff(before, updated)
        else:
            patches[path] = edits
        if replay(patches) != expected:
            raise SystemExit("Patch replay differs from the edits. Nothing was replaced.")
        if diff() != edits or series() != original:
            raise SystemExit("Changes during export. Keeping the working tree.")
        temp = path.with_suffix(".patch.tmp")
        with temp.open("xb") as stream:
            stream.write(patches[path])
        temp.replace(path)
        git("add", "-u")
        tree = expected
    clean(tree)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("edit")
    commands.add_parser("clean")
    commands.add_parser("sync").add_argument("number")
    args = parser.parse_args()
    if args.command == "edit":
        prepare()
    elif args.command == "sync":
        sync(args.number)
    else:
        clean(replay(series()))

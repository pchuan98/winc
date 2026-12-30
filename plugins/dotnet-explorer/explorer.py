"""Solution model and Winc native page protocol."""
import json
from itertools import count
import fnmatch
import os
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

PROJECTS = {".csproj", ".fsproj", ".vbproj"}
SOLUTIONS = {".slnx", ".sln"}
SKIP = {".git", ".vs", ".idea", ".svn", "bin", "obj", "node_modules", "testresults"}
ITEMS = {"Compile", "Content", "None", "EmbeddedResource", "Page", "Resource", "AdditionalFiles"}


TREE_LIMIT = 10_000
ORDER = ("solution", "deps", "folder", "project", "reference", "file", "package", "error")


class Node:
    keys = count()

    def __init__(self, title, kind, path=None):
        self.title, self.kind, self.path = title, kind, path
        self.children = {}
        self.key = str(next(self.keys))
        self.pending = kind == "project"

    def add(self, title, kind, path=None):
        key = (kind, title.casefold(), path)
        if key not in self.children:
            self.children[key] = Node(title, kind, path)
        return self.children[key]

    def folder(self, parts):
        current = self
        for part in parts:
            if part and part != ".":
                current = current.add(part, "folder")
        return current

    def ensure_loaded(self):
        if self.pending:
            self.pending = False
            try:
                index_project(self)
            except (OSError, ValueError, ET.ParseError) as exc:
                self.add(str(exc), "error")

    def search(self, query, matches):
        self.ensure_loaded()
        found = query in self.title.casefold()
        for child in self.children.values():
            child.search(query, matches)
            found |= child in matches
        if found:
            matches.add(self)


def xml(path):
    root = ET.parse(path).getroot()
    for element in root.iter():
        element.tag = element.tag.rsplit("}", 1)[-1]
    return root


def solution_entries(path):
    """Yield (logical folder, physical path or None, display name)."""
    if path.suffix.lower() == ".slnx":
        root = xml(path)
        if root.tag != "Solution":
            raise ValueError("文件缺少 Solution 根节点")
        for element in root:
            if element.tag == "Folder":
                parts = element.get("Name", "").strip("/").split("/")
                yield parts, None, None
                entries = element
            else:
                parts, entries = [], [element]
            for entry in entries:
                if entry.tag in ("Project", "File") and entry.get("Path"):
                    yield parts, path.parent / entry.get("Path"), entry.get("DisplayName")
        return

    # Classic solutions associate GUIDs with their parents in NestedProjects.
    names, entries, parents = {}, [], {}
    current = None
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        match = re.match(r'Project\("([^"]+)"\)\s*=\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)"', line)
        if match:
            kind, title, relative, guid = match.groups()
            current = guid.lower()
            if kind.upper().startswith(("{2150E333-", "{66A26720-")):
                names[current] = title
                entries.append((current, None, None))
            elif Path(relative).suffix.lower() in PROJECTS:
                entries.append((current, path.parent / relative, title))
        elif line.strip() == "EndProject":
            current = None
        elif current in names and " = " in line and not line.lstrip().startswith("ProjectSection"):
            entries.append((current, path.parent / line.split(" = ", 1)[1].strip(), None))
        elif match := re.match(r"\s*(\{[\w-]+\})\s*=\s*(\{[\w-]+\})", line):
            parents[match[1].lower()] = match[2].lower()
    for guid, file, title in entries:
        parts, seen = [], set()
        while guid and guid not in seen:
            seen.add(guid)
            if guid in names:
                parts.insert(0, names[guid])
            guid = parents.get(guid)
        yield parts, file, title


def index_project(node):
    path = node.path
    base = path.parent
    root = xml(path)
    refs = Node("依赖项", "deps")
    rules, explicit = [], []
    for item in root.iter():
        value = item.get("Include", "")
        if item.tag == "ProjectReference" and value:
            ref = (base / value).resolve()
            refs.add("项目引用", "folder").add(ref.stem, "reference", ref)
        elif item.tag == "PackageReference" and value:
            version = item.get("Version") or item.findtext("Version") or ""
            refs.add("NuGet", "folder").add((value + "  " + version).strip(), "package")
        elif item.tag == "Folder" and value:
            node.folder(Path(value).parts)
        elif item.tag in ITEMS:
            if item.get("Remove"):
                rules.extend(item.get("Remove").replace("\\", "/").lower().split(";"))
            if value:
                link = item.get("Link") or item.findtext("Link")
                for spec in value.split(";"):
                    if not spec or "$(" in spec:
                        continue
                    target = Path(spec)
                    if target.is_absolute() and "*" in spec:
                        continue
                    paths = base.glob(spec) if "*" in spec or "?" in spec else [base / target]
                    for file in paths:
                        if file.is_dir():
                            continue
                        if link:
                            logical = Path(link.replace("%(Filename)", file.stem)
                                           .replace("%(Extension)", file.suffix))
                        else:
                            logical = Path(file.name) if ".." in target.parts or target.is_absolute() else file.relative_to(base)
                        explicit.append((logical, file.resolve()))
    if refs.children:
        node.children["deps"] = refs
    source_ext = {".csproj": ".cs", ".fsproj": ".fs", ".vbproj": ".vb"}[path.suffix.lower()]
    default_compile = (root.findtext(".//EnableDefaultCompileItems") or "true").strip().lower() != "false"
    if (root.findtext(".//EnableDefaultItems") or "true").strip().lower() != "false":
        for folder, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d.lower() not in SKIP and not (Path(folder) / d).is_junction()]
            for name in files:
                file = Path(folder) / name
                if file.suffix.lower() in PROJECTS | SOLUTIONS or name.endswith(".user"):
                    continue
                if not default_compile and file.suffix.lower() == source_ext:
                    continue
                relative = file.relative_to(base)
                key = relative.as_posix().lower()
                if any(fnmatch.fnmatchcase(key, rule) for rule in rules):
                    continue
                node.folder(relative.parts[:-1]).add(name, "file", file)
    for logical, file in explicit:
        node.folder(logical.parts[:-1]).add(logical.name, "file", file)


def load(path):
    path = path.resolve()
    solution = Node(path.stem, "solution", path)
    entries = solution_entries(path) if path.suffix.lower() in SOLUTIONS else [([], path, None)]
    for parts, file, title in entries:
        parent = solution.folder(parts)
        if file is None:
            continue
        file = file.resolve()
        if file.suffix.lower() not in PROJECTS:
            parent.add(title or file.name, "file", file)
            continue
        parent.add(title or file.stem, "project", file)
    return solution



def send(method, **params):
    body = json.dumps(dict(jsonrpc="2.0", method="winc/" + method, params=params), ensure_ascii=False, separators=(",", ":")).encode()
    sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
    sys.stdout.buffer.flush()


def receive():
    size = None
    for line in iter(sys.stdin.buffer.readline, b""):
        if not line.strip():
            return json.loads(sys.stdin.buffer.read(size)) if size else None
        key, _, value = line.partition(b":")
        if key.lower() == b"content-length":
            size = int(value)
    return None


def discover(folder):
    queue = [folder]
    projects = []
    for directory in queue:
        try:
            files = sorted(directory.iterdir(), key=lambda f: f.name.casefold())
        except OSError:
            continue
        solutions = [f for f in files if f.suffix.lower() in SOLUTIONS and f.is_file()]
        if solutions:
            return sorted(solutions, key=lambda f: f.suffix.lower() != ".slnx")
        for f in files:
            if f.suffix.lower() in PROJECTS and f.is_file():
                projects.append(f)
            elif len(queue) < 256 and f.name.lower() not in SKIP | {"target", ".winc-conf"} and f.is_dir() and not f.is_symlink() and not f.is_junction():
                queue.append(f)
    return projects


class Explorer:
    def __init__(self, page, place):
        self.page = page
        self.workspace(place)

    def workspace(self, place):
        self.root = Path(place["path"]) if place and place.get("path") else None
        self.query = ""
        self.expanded = set()
        self.items = {}
        self.index = 0
        self.reload()

    def reload(self):
        self.items.clear()
        self.expanded.clear()
        self.roots = []
        try:
            self.files = discover(self.root) if self.root else []
            if not self.files:
                return self.show([{"type":"text","text":"No .NET project in this workspace."}])
            self.index %= len(self.files)
            if self.page == "explorer":
                for path in self.files:
                    if path.suffix.lower() in PROJECTS:
                        self.roots.append(Node(path.stem, "project", path))
                    else:
                        try:
                            self.roots.append(load(path))
                        except (OSError, ET.ParseError, ValueError) as exc:
                            self.roots.append(Node(f"{path.name}: {exc}", "error"))
            else:
                self.roots.append(load(self.files[self.index]))
            first = self.roots[0]
            if first.kind == "solution":
                self.expanded.add(first)
                self.expanded.update(n for n in first.children.values() if n.kind == "folder")
            self.draw()
        except (OSError, ET.ParseError, ValueError) as exc:
            self.show([{"type":"text","text":str(exc)}])

    def show(self, nodes):
        send("render", page=self.page, nodes=nodes)

    def draw(self):
        nodes = []
        if self.page == "solution":
            nodes.append({"type":"input","id":"search","placeholder":"Search solution…","value":self.query})
            if len(self.files) > 1:
                nodes.append({"type":"button","id":"next","text":f"Next solution or project  {self.index+1}/{len(self.files)}"})
        self.items.clear()
        query = self.query.casefold().strip()
        matches = set()
        if query:
            # Search includes projects that have never been opened.
            for root in self.roots:
                root.search(query, matches)
        self.tree_id = "matches" if query else "solution-tree"
        self.deferred = set()
        truncated = False

        def visit(node, depth=0):
            nonlocal truncated
            self.items[node.key] = node
            row = {"id": node.key, "text": node.title}
            if node.kind in ("folder", "deps"):
                row["icon"] = "winc:folder"
            elif node.path:
                row["file"] = node.path.name
            if node.kind == "project":
                row["expandOnArrowOnly"] = True
            if node.pending or node.children:
                row["expandable"] = True
                row["expanded"] = bool(query) or node in self.expanded
                if node.kind == "project" and not row["expanded"]:
                    self.deferred.add(node)
                    return row
                children = []
                for child in sorted(node.children.values(),
                                    key=lambda n: (ORDER.index(n.kind), n.title.casefold())):
                    if query and child not in matches:
                        continue
                    if len(self.items) >= TREE_LIMIT or depth >= 31:
                        truncated = True
                        break
                    children.append(visit(child, depth + 1))
                if children:
                    row["items"] = children
            return row

        if query and not matches:
            nodes.append({"type": "text", "text": "No matches"})
        else:
            items = []
            for root in self.roots:
                if len(self.items) >= TREE_LIMIT:
                    truncated = True
                    break
                if not query or root in matches:
                    items.append(visit(root))
            nodes.append({"type": "tree", "id": self.tree_id, "scrollX": True,
                          "doubleClick": True, "items": items})
        if truncated:
            nodes.append({"type": "text", "text": "Tree limit reached. Refine your search."})
        self.show(nodes)

    def event(self, method, params):
        if not self.roots:
            return
        elif method == "winc/input" and params.get("id") == "search":
            self.query = params.get("value", "")
            self.draw()
        elif method == "winc/click" and params.get("id") == "next":
            self.index += 1
            self.reload()
        elif params.get("id") == self.tree_id:
            node = self.items.get(params.get("item"))
            if not node:
                return
            if method == "winc/change" and params.get("property") == "expanded":
                if not self.query.strip():
                    if params.get("value"):
                        self.expanded.add(node)
                    else:
                        self.expanded.discard(node)
                if params.get("value") and node in self.deferred:
                    node.ensure_loaded()
                    self.draw()
            elif method == "winc/click" and node.kind in ("file", "reference", "project"):
                if node.path.is_file():
                    send("openFile", path=str(node.path))
                else:
                    send("notify", message="File not found. Reloading the solution.")
                    self.reload()


if __name__ == "__main__":
    workspace = None
    views = {}
    while message := receive():
        method = message.get("method")
        params = message.get("params") or {}
        page = params.get("page")
        if method == "winc/exit":
            break
        if method == "winc/initialize":
            workspace = params.get("workspace")
        elif method == "winc/workspaceChanged":
            workspace = params
            for view in views.values():
                view.workspace(workspace)
        elif method == "winc/pageOpened" and page in ("explorer", "solution"):
            views[page] = Explorer(page, workspace)
        elif method == "winc/pageClosed":
            views.pop(page, None)
        elif page in views:
            views[page].event(method, params)

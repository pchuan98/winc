"""Exercise the native tree protocol in an isolated Python process."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "plugins/dotnet-explorer/explorer.py"


def frame(method, **params):
    raw = json.dumps(dict(jsonrpc="2.0", method="winc/" + method, params=params)).encode()
    return b"Content-Length: %d\r\n\r\n" % len(raw) + raw


def rows(items):
    for item in items:
        yield item
        yield from rows(item.get("items", []))


class ProtocolTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.project = self.root / "backend/src"
        self.project.mkdir(parents=True)
        (self.root / "backend/Test.slnx").write_text(
            '<Solution><Folder Name="/app/core/"><Project Path="src/Test.csproj"/></Folder></Solution>')
        (self.project / "Test.csproj").write_text(
            '<Project><ItemGroup><Compile Include="../Shared.cs" Link="Common/Alias.cs"/></ItemGroup></Project>')
        self.shared = self.root / "backend/Shared.cs"
        self.shared.write_text("class Shared {}")
        (self.project / "obj").mkdir()
        (self.project / "obj/Generated.cs").touch()
        self.proc = self.enterContext(subprocess.Popen(
            [sys.executable, "-I", SCRIPT], stdin=subprocess.PIPE, stdout=subprocess.PIPE))
        self.addCleanup(self.proc.kill)
        self.send("initialize", workspace={"path": str(self.root)})
        self.send("pageOpened")

    def send(self, method, page="solution", **params):
        self.proc.stdin.write(frame(method, page=page, **params))
        self.proc.stdin.flush()

    def receive(self, method):
        stream = self.proc.stdout
        size = int(stream.readline().split()[1])
        self.assertEqual(stream.readline(), b"\r\n")
        message = json.loads(stream.read(size))
        self.assertEqual(message["method"], "winc/" + method)
        return message["params"]

    def tree(self):
        nodes = self.receive("render")["nodes"]
        self.assertEqual([n["type"] for n in nodes], ["input", "tree"])
        tree = nodes[1]
        self.assertTrue(tree["scrollX"] and tree["doubleClick"])
        self.tree_id = tree["id"]
        return list(rows(tree["items"]))

    def test_lazy_project_and_link(self):
        initial = self.tree()
        self.assertEqual([n["text"] for n in initial], ["Test", "app", "core", "Test"])
        project = initial[-1]
        self.assertEqual(project["file"], "Test.csproj")
        self.assertTrue(project["expandable"])
        self.assertNotIn("items", project)
        # This file only exists after page open.
        (self.project / "New.cs").touch()
        self.send("change", id=self.tree_id, property="expanded", item=project["id"], value=True)
        tree = self.tree()
        self.assertEqual([n["text"] for n in tree[4:]], ["Common", "Alias.cs", "New.cs"])
        self.assertEqual(tree[3]["id"], project["id"])
        self.assertTrue(tree[3]["expanded"])
        self.send("change", id=self.tree_id, property="selected", value=tree[5]["id"])
        self.send("click", id=self.tree_id, item=tree[5]["id"])
        self.assertEqual(Path(self.receive("openFile")["path"]), self.shared)

    def test_project_activation_opens_project_in_both_views(self):
        for page in ("solution", "explorer"):
            if page == "solution":
                project = self.tree()[-1]
            else:
                self.send("pageOpened", page=page)
                project = self.sidebar()[-1]
            self.assertTrue(project["expandOnArrowOnly"])
            for expanded in (False, True):
                if expanded:
                    self.send("change", page=page, id="solution-tree", property="expanded",
                              item=project["id"], value=True)
                    self.receive("render")
                self.send("click", page=page, id="solution-tree", item=project["id"])
                self.assertEqual(Path(self.receive("openFile")["path"]), self.project / "Test.csproj")

    def test_search_unopened_project_and_restore_folds(self):
        initial = self.tree()
        normal = self.tree_id
        self.send("input", id="search", value="ALIAS")
        found = self.tree()
        self.assertNotEqual(self.tree_id, normal)
        self.assertEqual([n["text"] for n in found], ["Test", "app", "core", "Test", "Common", "Alias.cs"])
        self.assertTrue(all(n["expanded"] for n in found[:-1]))
        self.send("input", id="search", value="")
        self.assertEqual(initial, self.tree())
        self.send("change", id=normal, property="expanded", item=initial[-1]["id"], value=True)
        self.assertEqual(self.tree()[-1]["text"], "Alias.cs")

    def sidebar(self):
        render = self.receive("render")
        self.assertEqual(render["page"], "explorer")
        tree, = render["nodes"]
        self.assertEqual(tree["type"], "tree")
        return list(rows(tree["items"]))

    def test_sidebar_and_floating_are_independent(self):
        self.tree()
        self.send("input", id="search", value="alias")
        self.tree()
        self.send("pageOpened", page="explorer")
        project = self.sidebar()[-1]
        self.assertFalse(project["expanded"])
        self.send("change", page="explorer", id="solution-tree", property="expanded",
                  item=project["id"], value=True)
        linked = self.sidebar()[-1]
        self.assertEqual(linked["text"], "Alias.cs")
        self.send("pageClosed")
        self.send("click", page="explorer", id="solution-tree", item=linked["id"])
        self.assertEqual(Path(self.receive("openFile")["path"]), self.shared)

    def test_sidebar_lists_multiple_projects_without_extra_controls(self):
        self.tree()
        (self.root / "backend/Test.slnx").unlink()
        (self.project / "Tools.fsproj").write_text("<Project/>")
        self.send("pageOpened", page="explorer")
        self.assertEqual([item["file"] for item in self.sidebar()], ["Test.csproj", "Tools.fsproj"])


if __name__ == "__main__":
    unittest.main()

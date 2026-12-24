"""Exercise the native page wire protocol without launching an editor."""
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


def receive(stream):
    size = int(stream.readline().split()[1])
    assert stream.readline() == b"\r\n"
    return json.loads(stream.read(size))


class ProtocolTest(unittest.TestCase):
    def test_solution_hierarchy_and_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            project = root / "backend" / "src"
            project.mkdir(parents=True)
            (root / "backend/Test.slnx").write_text(
                '<Solution><Folder Name="/app/core/"><Project Path="src/Test.csproj"/></Folder></Solution>')
            (project / "Test.csproj").write_text(
                '<Project><ItemGroup><Compile Include="../Shared.cs" Link="Common/Alias.cs"/></ItemGroup></Project>')
            shared = root / "backend/Shared.cs"
            shared.write_text("class Shared {}")
            (project / "obj").mkdir()
            (project / "obj/Generated.cs").touch()
            with subprocess.Popen([sys.executable, "-I", SCRIPT], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE) as proc:
                try:
                    proc.stdin.write(frame("initialize", workspace={"path": str(root)}))
                    proc.stdin.write(frame("pageOpened", page="solution"))
                    proc.stdin.write(frame("input", page="solution", id="search", value=".cs"))
                    proc.stdin.flush()
                    self.assertEqual(receive(proc.stdout)["method"], "winc/render")
                    nodes = receive(proc.stdout)["params"]["nodes"]
                    self.assertFalse(any(n.get("id") == "refresh" for n in nodes))
                    links = [n for n in nodes if n["type"] == "link"]
                    labels = [n["text"] for n in links]
                    self.assertEqual([n["tree"]["depth"] for n in links], list(range(6)))
                    self.assertTrue(links[1]["tree"]["folder"])
                    self.assertTrue(links[3]["tree"]["expanded"])
                    self.assertNotIn("expanded", links[-1]["tree"])
                    self.assertEqual(labels, ["Test", "app", "core", "Test", "Common", "Alias.cs"])
                    proc.stdin.write(frame("click", page="solution", id=links[3]["id"], clicks=1))
                    proc.stdin.write(frame("click", page="solution", id=links[3]["id"], clicks=2))
                    proc.stdin.write(frame("click", page="solution", id=links[3]["id"], clicks=1, disclosure=True))
                    proc.stdin.write(frame("click", page="solution", id=links[-1]["id"], clicks=1))
                    proc.stdin.write(frame("click", page="solution", id=links[-1]["id"], clicks=2))
                    proc.stdin.flush()
                    for expanded in (False, True):
                        nodes = receive(proc.stdout)["params"]["nodes"]
                        project_row = next(n for n in nodes if n.get("id") == links[3]["id"])
                        self.assertEqual(project_row["tree"]["expanded"], expanded)
                        self.assertEqual(any(n.get("text") == "Alias.cs" for n in nodes), expanded)
                    message = receive(proc.stdout)
                    self.assertEqual(message["method"], "winc/openFile")
                    self.assertEqual(Path(message["params"]["path"]), shared)
                finally:
                    proc.stdin.write(frame("exit"))
                    proc.stdin.flush()
                    proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()

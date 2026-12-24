# Developing Winc plugins in this workspace

## Choose the host first

**For the installed Windows build, start with a declarative plugin.** A plugin can run external programs and use native commands, inputs and dialogs without a persistent process. A custom interactive page or live editor integration requires a host with the code plugin protocol.

| Target | Evidence | Development choice |
| --- | --- | --- |
| Installed Windows Winc 0.3.1030 | CLI accepted the declarative example below. It rejected `new --code` and rejected `"type": "code"` during both check and pack. | Use the installed CLI for declarative plugins. |
| Release tag `v0.3.1030` at `4e1a8ee9e` | The manifest parser accepts only `declarative` as an explicit type. The contribution list excludes pages. | Inspect this tag to explain release behavior. |
| [Pinned dev source](https://github.com/DEEIX-AI/winc/tree/7f95c467e3cf118d5b6bc4c274be80fa75dd9c1a) at `7f95c467e` | [VERSION](winc/VERSION) also says 0.3.1030. The parser, CLI and runtime include code plugins. | Use a matching build for code plugin creation, validation, packaging and UI tests. |

The manifest's `winc` range alone cannot distinguish these builds. Record the tested executable and commit with each release. Do not promise code plugin support based on a version string.

## Repository layout and source binding

Keep plugin sources under `plugins/<id>/` in the parent repository. This follows Winc's repository discovery layout. Reserve [winc/](winc/) for the upstream Git submodule. The parent records a commit, so moving upstream branches do not automatically change the reference. A normal plugin ships its own files and interacts through the manifest and, where supported, the process protocol. It does not link the editor's Rust crates.

Run these from the parent root. Use the first command after a clone if the submodule is missing.

```powershell
git submodule update --init -- winc
git submodule status -- winc
git -C winc rev-parse HEAD
Get-Content .\winc\VERSION
git -C winc diff v0.3.1030 HEAD -- crates/winc-config/src/plugin/keys.rs
```

Before changing the pin, compare the old and new schema, parser, scaffold and runtime handlers. Repeat the tests below with the intended host. Keep upstream changes separate from plugin work.

## What a plugin can do

| Goal | Start with | Implementation notes |
| --- | --- | --- |
| Run a build, check, converter or other tool | `contributes.commands` | Specify a program and argument array. Gate visibility with `when`. Declare required tools and permissions separately. |
| Transform selected text or a whole document | Command `stdin` and `output` | Feed `selection` or `document`. Return text to `replaceSelection`, `replaceDocument` or `newDocument`. Keep diagnostics off stdout. |
| Expose a workflow | `buttons`, `menus`, `keybindings`, `settings`, `inputs`, `dialogs` | Bind a stable command ID. Use settings for durable preferences and inputs for each invocation. |
| Add editing and language support | `languages`, `grammarFragments`, `snippets`, `languageServers`, `formatters`, `fixers`, `debuggers` | Declare file patterns, resources and tool launch details. Check tool availability on each target OS. |
| Change appearance or translations | `themes`, `localizations` | Use `locales/*.json` and `%key%` for the plugin's own labels. Winc UI language packs use Fluent resources. |
| Build a custom tab, sidebar, panel or preview | Dev host, `main` and `contributes.pages` | Send a supported node tree. Winc owns layout, painting and event dispatch. Check the node parser before designing a custom control. |
| React to documents, offer completion or edit buffers | Dev host, `main.documents`, `main.completion` and host requests | Scope triggers by language. Check the capabilities received at initialization. |

For a new idea, identify the trigger, input, output, state lifetime, execution host and required permissions. Try a single command first if the workflow ends when a tool exits. If it needs a persistent page or document events, verify the target host before implementing the UI. A private Rust function is usable by a plugin only when a contribution or protocol handler exposes it.

## Build a declarative plugin

From the parent root, generate a starter once. Choose a new output directory. The Windows launcher can hide console output, so inspect the exit code and use the capture command below when needed.

```powershell
New-Item -ItemType Directory -Force .\plugins | Out-Null
winc plugin new guide-basic -o .\plugins\guide-basic
```

Replace the generated `plugin.json` with this example and keep the generated `icons/git-status.svg`. The toolbar button runs the local command ID `status`. Its `command` field names the actual executable. The button requires a project with a matching `.git` entry.

```json
{
  "manifestVersion": 1,
  "type": "declarative",
  "id": "guide-basic",
  "name": "Repository status",
  "version": "0.1.0",
  "winc": ">=0.3.1030",
  "permissions": [{ "kind": "process", "command": "git" }],
  "contributes": {
    "commands": [{
      "id": "status",
      "title": "Show repository status",
      "command": "git",
      "args": ["status", "--short", "--branch"],
      "in": "terminal",
      "when": { "projectFiles": [".git"] }
    }],
    "buttons": [{
      "where": "toolbar",
      "title": "Show repository status",
      "command": "status",
      "icon": "icons/git-status.svg"
    }]
  }
}
```

```powershell
winc plugin check .\plugins\guide-basic
winc plugin pack .\plugins\guide-basic -o .\guide-basic.zip
```

To capture diagnostics from this machine's Windows installation, run the executable with redirected streams and propagate the exit code.

```powershell
python -c "import os,subprocess,sys; p=subprocess.run([os.path.expandvars(r'%LOCALAPPDATA%\Programs\winc\winc.exe'),*sys.argv[1:]],capture_output=True); sys.stdout.buffer.write(p.stdout); sys.stderr.buffer.write(p.stderr); sys.exit(p.returncode)" plugin check .\plugins\guide-basic
```

In Winc, enable the Plugins module and choose **Settings → Plugins → Add Plugin → Load Development Plugin**. Select the directory containing `plugin.json`. Reload it after edits. Test in both Git and non-Git folders. Install the ZIP separately to detect missing resources. A folder or ZIP install is a copy and needs reinstalling after changes.

## Build a code plugin with the pinned source

These commands target the Rust workspace directly. They require the upstream build prerequisites and have not been run here. Use the resulting host for interactive tests too.

```powershell
cargo run --manifest-path .\winc\Cargo.toml -p winc -- plugin new guide-code --code -o .\plugins\guide-code
cargo run --manifest-path .\winc\Cargo.toml -p winc -- plugin check .\plugins\guide-code
cargo run --manifest-path .\winc\Cargo.toml -p winc -- plugin pack .\plugins\guide-code -o .\guide-code.zip
```

Start with the [complete Python starter](winc/crates/winc-app/src/app/plugins/scaffold/code.rs). It generates a manifest, translations, a Python 3 standard-library process, an overview and a changelog. Python is one implementation choice. Any executable implementing the protocol can serve as the entry point.

- The template uses `python3`. Only `python` resolved in the inspected PowerShell session. If changing it, update **both** `main.command` and the matching process permission. Verify the GUI process can find the interpreter too.
- Keep `${plugin:dir}/main.py` in the launch command. The working directory is the plugin folder. List extra modules and data files individually in `main.files`. Directories are not packed recursively. Check `main.binaries` for platform-specific executables.
- A button targeting `page:guide-code.hello` opens the declared page `hello`. A shortcut targeting `main:guide-code.wave` delivers `winc/action` with action `wave`. Update qualified references when renaming the plugin.
- Winc starts at most one process per plugin per window on demand. Keep state keyed by the page identifier received from the host. Expect restart after inactivity. The source sets a five-minute idle timeout and a two-second shutdown grace period.

### Protocol and interaction

Use JSON-RPC 2.0 over binary stdin/stdout. Each frame is ASCII `Content-Length: <N>\r\n\r\n` followed by exactly N UTF-8 **bytes** of JSON. Flush each frame. Send logs to stderr. Keep reading while requests are pending and correlate replies by ID.

| Direction | Method | Action |
| --- | --- | --- |
| Host → plugin | `winc/initialize`, `winc/settingsChanged` | Store settings. Inspect initialization capabilities, request names and limits. Refresh open pages on changes. |
| Host → plugin | `winc/pageOpened`, `winc/click`, `winc/change` | Track `params.page` and route controls by ID. |
| Plugin → host | `winc/render`, `winc/update` | Replace a page with `{page, nodes}` or patch a node. Use stable control IDs. |
| Plugin → host | `winc/getEditor`, `winc/applyEdit` | Request a snapshot, then submit its document ID and revision with non-overlapping edits. Re-read on conflict. |
| Plugin → host | `winc/run`, `winc/readFile`, `winc/writeFile` | Issue requests with IDs. Handle permission denial, timeouts, disconnection and file conflicts. |
| Host → plugin | `winc/pageClosed`, `winc/exit` | Release page state. Exit promptly on shutdown or EOF. |

For example, call the generated Python helper inside the click handler to update the originating page.

```python
send("winc/render", {
    "page": params["page"],
    "nodes": [
        {"type": "heading", "text": "Results"},
        {"type": "button", "id": "refresh", "text": "Refresh"}
    ]
})
```

The starter's `send` helper emits notifications only. Add an `id` and a response handler for requests. Editor positions use **one-based line and character column**. Test non-ASCII text and stale revisions. At this pin ordinary inbound plugin messages are capped at 1 MiB, with 4 MiB for render, update and putImage. The page tree allows 4,096 nodes and depth 8. Paginate large results.

## Permissions and failure modes

- Keep plugin IDs lowercase and path-safe. Local command and dialog IDs accept lowercase ASCII letters, digits, hyphens and underscores. Keep dots out of local IDs.
- `requires` checks program availability. `permissions` controls authorization. Prefer a named process and, when feasible, a fixed argument prefix. Pass values as separate arguments. Shell commands and changes to program lookup can require broader approval.
- On the dev host, distinguish `edit` for workspace buffer changes from `file` with scope `workspace` or `all` for host file access. A launched external program also has its own OS access. Avoid logging secrets or sending sensitive data to a terminal.
- Host requests can execute on the remote workspace machine. Do not assume a path or executable visible to a local plugin exists there. Test missing tools, denied grants and disconnected sessions.
- A valid manifest can still have ignored contributions. Review warnings, verify the entry point actually appears, and check that all relative paths work after unpacking. For a missing button inspect module state, version, platform, grants, command target and `when` in that order.

## Trace behavior back to Rust

Paths below are relative to [winc/crates/](winc/crates/). Follow a field from validation to dispatch before depending on it.

| Question | Authoritative starting points |
| --- | --- |
| Which fields exist and what is rejected? | [Schema](winc/crates/winc-config/plugin.schema.json), [accepted keys](winc/crates/winc-config/src/plugin/keys.rs), [manifest parser](winc/crates/winc-config/src/plugin.rs). The parser ignores `$schema` at runtime. |
| How are commands and arguments evaluated? | [Command parser](winc/crates/winc-config/src/plugin/command.rs), [variables](winc/crates/winc-config/src/plugin/variables.rs), [conditions](winc/crates/winc-config/src/plugin/when.rs), [permissions](winc/crates/winc-config/src/plugin/permissions.rs), [grants](winc/crates/winc-app/src/app/plugins/grants.rs) |
| What does the CLI generate and package? | [CLI parser](winc/crates/winc-app/src/cli/plugin.rs), [starter](winc/crates/winc-app/src/app/plugins/scaffold.rs), [authoring](winc/crates/winc-app/src/app/plugins/authoring.rs), [installation](winc/crates/winc-app/src/app/plugins/install.rs) |
| How are code plugins launched? | [Main declaration](winc/crates/winc-config/src/plugin/main.rs), [launch resolution](winc/crates/winc-app/src/app/plugins/code/spec.rs), [process lifecycle](winc/crates/winc-app/src/app/plugins/code.rs) |
| What messages and payloads are supported? | [Dispatch and validation](winc/crates/winc-app/src/app/plugins/code/messages.rs), [capabilities](winc/crates/winc-app/src/app/plugins/code/messages/capabilities.rs), [editor](winc/crates/winc-app/src/app/plugins/code/editor.rs), [workspace operations](winc/crates/winc-app/src/app/plugins/code/host.rs) |
| How does a page become visible? | [Node parser](winc/crates/winc-app/src/app/plugins/code/nodes.rs), [tree limits](winc/crates/winc-app/src/app/plugins/pages/tree.rs), [renderer](winc/crates/winc-app/src/plugin_page.rs), [page input](winc/crates/winc-app/src/app/plugins/page_input.rs) |

## Verification record

On 2026-12-24 the installed CLI generated the declarative starter. Both the original and the example manifest above passed check and pack with zero errors and warnings in a temporary directory. A separate Python harness sent framed initialize, page-open, click and exit messages to the pinned starter script. It preserved a Chinese greeting and rendered counts 0 and 1. This tested the script in isolation. The dev host build, interactive UI, permission prompts, remote execution and installation of the ZIP remain unverified.

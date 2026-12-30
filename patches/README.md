# Winc patch series

The parent index pins upstream at `:winc`. Builds replay the series in a
temporary Git index, apply the combined diff directly in `winc/`, and reverse
it after the build. The source stays at one path. An explicit edit session
keeps its changes across builds. Cargo artifacts remain in `winc/target/`.

| Patch | Scope |
| --- | --- |
| 01-resolved-file-tabs | Regression test for upstream focused-pane activation (d5e146e84). |
| 02-empty-pane-selection | Repair a stale selection and guard tab rendering. |
| 03-plugin-enable-confirmation | Make confirmation configurable for explicit plugin activation. |
| 04-recursive-project-matching | Match project files below the workspace root with globstar. |
| 05-native-plugin-tree | Add opt-in double-click activation and separate branch activation from disclosure. |
| 06-background-opacity | Add window and overlay opacity controls and background rendering. |
| 07-plugin-keybinding-config | Parse priority and floating bindings and user overrides. |
| 08-shortcut-priority | Route eligible shortcuts before terminal input and resolve conflicts. |
| 09-floating-pages | Manage floating page layout, input, dismissal and focus. |
| 10-floating-terminal-tabs | Provide a floating terminal without a tab bar. Alt+1 through Alt+9 start or select independent numbered sessions. |
| 11-floating-plugin-settings | Edit dimensions, limits and opacity in plugin details. |
| 12-bundled-plugins | Enable packaged built-ins by default. Prefer development checkouts, then the newest compatible version, with ties going to built-ins. |
| 14-markdown-typography | Configure native Markdown typography, page layout, headings, code, lists, tables, quotes and links. |
| 15-file-tree-modes | Place alternate tree modes in the Files toolbar and retain the chosen mode across sidebar tabs. |

Patch 13 was retired after upstream 9bc39d585 fixed Windows registry PATH termination. Existing patch numbers are stable.

Later patches can depend on earlier ones. In particular, the floating page host
uses the opacity and shortcut changes, and the terminal builds on that host.

## Markdown typography

Use Settings → Markdown for the native preview and editable Markdown view.
Existing profiles keep their defaults. The following example shows optional
overrides in the user configuration.

```json
{
  "markdown": {
    "lineHeight": 1.8,
    "fontWeight": 400,
    "letterSpacing": 0.3,
    "paragraphSpacing": 1,
    "maxWidth": 1000,
    "padding": 32,
    "heading": {
      "scales": [1.8, 1.5, 1.25, 1.1, 1, 0.9],
      "fontWeight": 600,
      "lineHeight": 1.4,
      "before": 1.5,
      "after": 1,
      "divider": true
    },
    "code": { "font": "Consolas", "size": 15, "lineHeight": 1.5, "padding": 1 },
    "inlineCode": { "scale": 0.85 },
    "list": { "indent": 2, "spacing": 0.25 },
    "table": { "scale": 0.875, "lineHeight": 1.5, "padding": 0.5 },
    "blockquote": { "barWidth": 0.25, "indent": 1 },
    "link": { "underline": true }
  }
}
```

Page padding, maximum width, letter spacing and code size use logical pixels.
Line heights and scales are multipliers. Block spacing and indents scale with
the body size. Table padding scales with the cell font and applies vertically.
Clear `maxWidth` to use the `textWidth` preset. Auto is one step below the
minimum for page padding, maximum width and code size.

## Editing the host

Run commands from the parent root. Work on one patch at a time.

```sh
python -B scripts/workspace.py edit
# Edit winc/ directly. Use git -C winc add -N for new files.
git -C winc diff --check
git -C winc diff
python -B scripts/workspace.py sync 05
git -C winc status --porcelain
```

Use the existing number for the feature. For a new patch use
`python -B scripts/workspace.py sync 16-description.patch` with the next
number and update the table above. Leave edits unstaged. Sync applies the
edits to the selected step in a temporary index and compares the full replay
with the edited tree before replacing the patch. Conflicts with later patches
require splitting the changes by step. Never reset unsaved work.

Use `python -B scripts/workspace.py clean` to end an unmodified session.
Normal builds clean up automatically before launching the GUI.

# Winc patch series

The parent repository pins upstream through the `winc` submodule. Both
`just run` and `just pack` apply the numbered patches in filename order to a
local clone under `.build/winc-<key>`. The key covers the upstream revision,
filenames and contents. A failure reports the first conflicting patch.

| Patch | Scope |
| --- | --- |
| 01-resolved-file-tabs | Bring a resolved file into the focused pane exactly once. |
| 02-empty-pane-selection | Repair a stale selection and guard tab rendering. |
| 03-plugin-enable-confirmation | Make confirmation configurable for explicit plugin activation. |
| 04-recursive-project-matching | Match project files below the workspace root with globstar. |
| 05-native-plugin-tree | Render native tree rows and deliver click count and disclosure events. |
| 06-background-opacity | Add window and overlay opacity controls and background rendering. |
| 07-plugin-keybinding-config | Parse priority and floating bindings and user overrides. |
| 08-shortcut-priority | Route eligible shortcuts before terminal input and resolve conflicts. |
| 09-floating-pages | Manage floating page layout, input, dismissal and focus. |
| 10-floating-terminal-tabs | Add isolated terminal groups, native shells and tab controls. |
| 11-floating-plugin-settings | Edit dimensions, limits and opacity in plugin details. |
| 12-bundled-plugins | Enable packaged built-ins by default. Prefer development checkouts, then the newest compatible version, with ties going to built-ins. |
| 13-windows-terminal-path | Stop at the first UTF-16 terminator when reading registry PATH values for Windows terminals. |

Later patches can depend on earlier ones. In particular, the floating page host
uses the opacity and shortcut changes, and the terminal builds on that host.

## Adding a change

Locate the current patched checkout from the repository root:

```sh
python -c "import scripts.workspace as w; print(w.patched_source())"
```

In that checkout the existing series is already staged. Edit the source, use
`git add -N path/to/new-file` for new files, then export only the unstaged
changes. Replace the example filename with the next number and a specific name.

```sh
git diff --check
git diff --binary --full-index --no-renames --src-prefix=a/ --dst-prefix=b/ --output=../../patches/14-example.patch
```

For an existing feature, edit its patch and rerun the Python command to check
the series in a new checkout. Keep the upstream submodule clean. Only the
patches are versioned, so export any edits before clearing the build cache.

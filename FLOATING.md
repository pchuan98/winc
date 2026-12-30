# Floating plugins

The host supplies layout, focus management and rendering. Only plugins create floating views. There are two content types, terminal commands and native plugin pages. The host contains no project-specific or Codex-specific behavior.

## Interaction contract

- Each window owns its instances. One business overlay is visible at a time. Switching hides the old one without a return stack.
- Use the picker surface, radius and shadow. No title bar, buttons, dragging or resizing. Nine anchors, signed offsets, percentages of the whole window and logical pixels are supported. Clamp to the window on resize.
- Toggle creates on demand, hides or restores. Hide defaults to Escape. Null disables it so the terminal receives Escape. Outside clicks dismiss and continue to the underlying control. System focus loss alone leaves the overlay open.
- Hiding restores focus and keeps the process and page state alive without painting the hidden content. A hidden process may notify but must not steal focus.
- Distinguish installed, enabled, contextually active, running and visible. Use asynchronous workspace matching. Root globs stay shallow, ** traverses below the root. Switching projects invalidates old matches. Prompt before ending running tasks. Disable/uninstall releases owned resources. Editing geometry or shortcuts must not restart a process.
- On normal process exit dismiss and recreate on demand. Preserve failure diagnostics. Restart the application with overlays hidden. Session resumption belongs to the plugin.

## Input

Modals take precedence. Explicit user priority bindings precede hide, plugin bindings, ordinary shortcuts and terminal input. An eligible plugin may explicitly override a native shortcut. Unavailable or conflicting candidates fall back to the native action. Report ties and allow users to rank targets. The default priority native action is toggleSidebar. Other terminal input remains unchanged.

## Acceptance

Terminal Float uses 70% of the window and receives Escape. Ctrl+J toggles the overlay without a tab bar. While visible, Alt+1 through Alt+9 start or select a numbered session. Each number stays fixed until that shell exits. With `nativeShell: true`, every session uses the configured interactive shell and its integration. Exiting the last session closes the overlay.

In a local .NET workspace Ctrl+Shift+B opens a native solution browser from that terminal. Choosing a file dismisses the browser, opens the file, and leaves the terminal hidden with its session intact. Ctrl+B operates the native sidebar in all workspaces. The project browser uses the existing JSON-RPC host and native page controls. No external GUI or new window is needed.

## Configuration

Declare a single modified shortcut in `contributes.keybindings`. Its `command` must reference the plugin's own terminal command or a code plugin page with `where` set to `panel`. Set `priority` to true and supply a `floating` object. See [terminal example](plugins/terminal-float/plugin.json) and [page example](plugins/dotnet-explorer/plugin.json). These manifests require the custom host even when the upstream version number matches.

The following optional overrides belong in the existing keyboard section of `.winc-conf/config.json`. Earlier targets win a tie. Putting `toggleSidebar` first keeps the native sidebar shortcut. Set a shortcut to an empty list to unbind it. An empty `projectFiles` list matches no project.

```json
{
  "keyboard": {
    "priority": ["page:dotnet-explorer.solution", "toggleSidebar"],
    "shortcuts": { "terminal-float.show": ["ctrl+j"] },
    "floating": {
      "terminal-float.show": { "width": "70%", "height": "70%", "hide": null, "opacity": 85 },
      "page:dotnet-explorer.solution": {
        "anchor": "top", "y": 54, "width": "72%", "height": "70%", "maxWidth": 760, "maxHeight": 640,
        "hide": "escape", "projectFiles": ["**/*.slnx", "**/*.sln", "**/*.csproj"]
      }
    }
  }
}
```

## Background opacity

For one plugin, open Settings → Plugins → Installed, select the plugin and open **Settings** in the right pane. Enter a width and height such as `80%` or `470px`. A bare number is a percentage. The optional maxWidth and maxHeight values are logical pixel limits applied after percentage sizing on each layout. Opacity accepts `60` or `60%`. Press Enter to apply. Clear a field to inherit the default. The host writes only user overrides under `keyboard.floating`, leaving the installed manifest intact.

In Settings → Appearance, drag the window and plugin overlay sliders. Release to save. Values are percentages from 0 to 100. Higher values hide more of the content underneath.

- `ui.windowOpacity` defaults to 100. Windows uses per-pixel alpha on the main window with custom title bars. At zero the background retains 1/255 alpha so blank areas still accept clicks. Standalone settings and native title bars stay opaque.
- `ui.floatingOpacity` defaults to 90. It controls the card fill of floating native pages and terminals. Text, icons, controls and explicit terminal cell colors keep their own alpha.
- The user's `keyboard.floating[command].opacity` takes precedence over a plugin's `floating.opacity`, then the global slider. Remove both overrides to follow the slider.
- `ui.backgroundOpacity` continues to control the wallpaper mix independently.

## Native trees

For a switchable presentation within Files, declare a page with `"where":"fileTree"`, an icon and an optional `when.projectFiles` filter. The host puts the mode switch in the project header. Clicking the active mode returns to folders. Ordinary `sidebar` pages keep their own top-level tabs. The floating browser is a separate `panel` page with independent state.

Use the upstream `tree` node with stable item IDs. Example for a lazy branch:

```json
{"type":"tree","id":"projects","doubleClick":true,"scrollX":true,
 "items":[{"id":"core","text":"Core","file":"Core.csproj","expandable":true}]}
```

With `doubleClick`, pressing selects a row. Double-clicking the label or
pressing Enter activates it. A single chevron click toggles a branch.
Omit the flag for upstream single-click behavior. Set `expandOnArrowOnly` on individual branch items to keep label activation independent of folding. For these items the chevron sends only an expansion change, while double-click and Enter send only a click. Use `winc/change` with
`property: "expanded"`, `item` and `value` for lazy loading. Handle
`winc/click` with the tree ID and item ID to open a file. The native tree
handles navigation, selection, folding, icons and horizontal scrolling.

## Local consent settings

In the user profile, `plugins.confirmEnable` set to `false` grants the declared permissions on an explicit enable action and suppresses unsolicited project enable requests. A project cannot set this preference. The default is to ask. Git uses the separate `git.trustAllRepositories` option. Both settings apply to the whole profile.

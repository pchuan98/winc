# .NET Explorer

For the local Winc 0.4.0 build with the double-click tree extension. Enable the plugin and review the Python process and workspace file permissions in Winc. Requires Python 3.12+ on PATH. The Python process only reads solution data and sends native page nodes to Winc. It creates no GUI window.

In .NET workspaces open Files and click the layers icon to the left of New File. The same area now shows the solution hierarchy. Click the highlighted layers icon in the project header to return to folders. Search and Git preserve the chosen mode when you return to Files. Multiple solutions or standalone projects appear as separate roots. Requires the local host with the `fileTree` page placement.

Ctrl+B toggles the native sidebar. Ctrl+Shift+B opens an optional floating browser with independent search and expansion state. Escape hides the floating browser. Its default size is 72% × 70%, capped at 760 × 640 logical pixels. Search also indexes unopened projects and matches file, folder, project and dependency names.

In either view click to select, click the arrow to expand or collapse a branch, and double-click a folder to toggle it. Double-click a project name to open its .csproj, .fsproj or .vbproj without changing its expansion state. Arrow keys navigate the native tree. Enter opens the selected file or project, or toggles a folder. Projects load on first expansion.

Solution folders, common project and package references, linked files and SDK project directories are supported. The reader uses static XML and does not run MSBuild. Conditional membership, imported items and generated files can differ from a build. Discovery looks in up to 256 directories. Results are limited to 10,000 tree items and 32 levels per render. Narrow the search to see more.

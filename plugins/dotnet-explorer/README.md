# .NET Explorer

For the local Winc build. Enable the plugin and review the Python process and workspace file permissions in Winc. Requires Python 3.12+ on PATH. The Python process only reads solution data and sends native page nodes to Winc. It creates no GUI window.

In local .NET workspaces press Ctrl+B to show the solution tree at the top center. Click to select, click the arrow or double-click a folder or project to expand it, and double-click a file to open it. Search matches file, folder, project and dependency names. Escape hides the page. The default size is 72% × 70%, capped at 760 × 640 logical pixels.

Solution folders, common project and package references, linked files and SDK project directories are supported. The reader uses static XML and does not run MSBuild. Conditional membership, imported items and generated files can differ from a build. Discovery looks in up to 256 directories. Results are limited to 1,500 visible rows per render. Narrow the search to see more.

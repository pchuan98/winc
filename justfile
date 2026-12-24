set windows-shell := ["cmd.exe", "/d", "/c"]

_default:
    @just --list

# Build and launch Winc with the local development profile
run:
    python scripts/run.py

# Build the Windows x64 release and create a Siph package
pack:
    python scripts/pack.py

# Package each local plugin as a versioned ZIP
pack-plugins:
    python scripts/pack_plugins.py

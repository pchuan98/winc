set windows-shell := ["cmd.exe", "/d", "/c"]

_default:
    @just --list

# Build and launch Winc with the local development profile
run:
    python scripts/run.py

# Build the Windows x64 Siph package, optionally overriding its version
pack version="":
    python scripts/pack.py "{{version}}"

# Package each local plugin as a versioned ZIP
pack-plugins:
    python scripts/pack_plugins.py

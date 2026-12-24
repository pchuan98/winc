set windows-shell := ["cmd.exe", "/d", "/c"]

run:
    python scripts/run.py

pack:
    python scripts/pack.py

pack-plugins:
    python scripts/pack_plugins.py

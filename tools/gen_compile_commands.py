#!/usr/bin/env python3
"""Generate compile_commands.json for clangd from the last ESPHome (ESP-IDF) build.

Takes the compile command ESPHome used for cc1101.cpp and reuses it for every
.cpp in components/, so clangd sees the same include paths, defines and flags.

Usage: esphome compile test.yaml && python3 tools/gen_compile_commands.py [device-name]
"""

import json
from pathlib import Path
import shlex
import sys

ROOT = Path(__file__).resolve().parent.parent
name = sys.argv[1] if len(sys.argv) > 1 else "dooya-test"
build = ROOT / ".esphome" / "build" / name
db = json.loads((build / "build" / "compile_commands.json").read_text())

template = next(e for e in db if e["file"].endswith("/components/cc1101/cc1101.cpp"))
args = shlex.split(template["command"])

clean = []
skip = False
for a in args:
    if skip:
        skip = False
        continue
    if a in ("-o", "-c"):
        skip = True
        continue
    if a.startswith("@"):  # response file: inline it
        clean += shlex.split(Path(a[1:]).read_text())
        continue
    clean.append(a)
# -include of the precompiled header: keep (it's a normal header for clangd)

out = []
for src in sorted((ROOT / "components").rglob("*.cpp")):
    out.append(
        {
            "directory": template["directory"],
            "file": str(src),
            "arguments": clean + ["-c", str(src)],
        }
    )

(ROOT / "compile_commands.json").write_text(json.dumps(out, indent=1))
print(f"wrote {len(out)} entries to compile_commands.json")

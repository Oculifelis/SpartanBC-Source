"""Builds the Spartan x Better Combat jars from the data folder. No code goes in them.

    python tools/build.py                 every target into build/libs/
    python tools/build.py --target 26.1   one target

Better Combat animates a weapon only when it finds data/<ns>/weapon_attributes/<item>.json. Every Spartan weapon
type maps to one Better Combat preset (data/presets.json). The weapons come from each port's own lists
(data/items/<port>.json, made by tools/extract_items.py), so one jar covers every port of that Minecraft version:
whichever is installed reads its files, the rest are ignored. data/targets.json says which ports go in which jar.

Each NeoForge or Fabric jar carries both META-INF/neoforge.mods.toml and fabric.mod.json, so the same file runs on
both loaders. build/expected/<target>.json lists item -> preset for the GameTests.
"""
import argparse
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PRESETS = json.loads((DATA / "presets.json").read_text())
TARGETS = json.loads((DATA / "targets.json").read_text())
VERSION = TARGETS["version"]
PAGE = "https://www.curseforge.com/minecraft/mc-mods/spartan-x-better-combat"
NAME = "Spartan x Better Combat"
DESCRIPTION = "Better Combat attack animations for Spartan Weaponry melee weapons, on every Spartan Weaponry port."


def dep(mod_id, required, version, ordering, forge):
    need = ("mandatory = true" if required else "mandatory = false") if forge else \
        ('type = "required"' if required else 'type = "optional"')
    return f'''
[[dependencies.spartan_bc]]
modId = "{mod_id}"
{need}
versionRange = "{version}"
ordering = "{ordering}"
side = "BOTH"
'''


def toml(t, ports, forge):
    loader = "[47,)" if forge else "[1,)"
    text = f'''modLoader = "lowcodefml"
loaderVersion = "{loader}"
license = "MIT"
issueTrackerURL = "{PAGE}/comments"

[[mods]]
modId = "spartan_bc"
version = "{VERSION}"
displayName = "{NAME}"
displayURL = "{PAGE}"
authors = "Oculifelis"
description = "{DESCRIPTION}"
'''
    text += dep("minecraft", True, t["minecraft"]["forge" if forge else "neoforge"], "NONE", forge)
    text += dep("bettercombat", True, "[0,)", "AFTER", forge)
    for p in ports:
        text += dep(p, False, "[0,)", "AFTER", forge)
    return text


def fabric(t, ports):
    return json.dumps({
        "schemaVersion": 1, "id": "spartan_bc", "version": VERSION, "name": NAME, "description": DESCRIPTION,
        "authors": ["Oculifelis"], "contact": {"homepage": PAGE, "issues": PAGE + "/comments"},
        "license": "MIT", "environment": "*",
        "depends": {"minecraft": t["minecraft"]["fabric"], "bettercombat": "*"},
        "suggests": {p: "*" for p in ports},
    }, indent=2)


def weapons(t):
    """item id -> preset, from every port list of the target. A clash between two lists is an error."""
    out = {}
    for name in t["items"]:
        d = json.loads((DATA / "items" / f"{name}.json").read_text())
        for kind, items in d["types"].items():
            if kind in PRESETS["skip"]:
                continue
            preset = PRESETS["melee"][kind]
            for item in items:
                key = f"{d['namespace']}:{item}"
                if out.setdefault(key, preset) != preset:
                    raise SystemExit(f"{key}: {out[key]} in one list, {preset} in {name}")
    return dict(sorted(out.items()))


def build(name):
    t = TARGETS["targets"][name]
    table = weapons(t)
    ports = [p for p in TARGETS["ports"] if any(k.startswith(p + ":") for k in table)]
    out = ROOT / "build" / "libs" / f"spartan_bc-{VERSION}{t['suffix']}.jar"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        if "forge" in t["loaders"]:
            z.writestr("META-INF/mods.toml", toml(t, ports, True))
        if "neoforge" in t["loaders"]:
            z.writestr("META-INF/neoforge.mods.toml", toml(t, ports, False))
        if "fabric" in t["loaders"]:
            z.writestr("fabric.mod.json", fabric(t, ports))
        z.writestr("LICENSE", (ROOT / "LICENSE").read_text())
        if t["pack_format"]:
            z.writestr("pack.mcmeta", json.dumps({"pack": {"description": NAME, "pack_format": t["pack_format"]}}))
        for key, preset in table.items():
            ns, path = key.split(":")
            z.writestr(f"data/{ns}/weapon_attributes/{path}.json",
                       json.dumps({"parent": f"bettercombat:{preset}"}, indent=2))
    exp = ROOT / "build" / "expected" / f"{name}.json"
    exp.parent.mkdir(parents=True, exist_ok=True)
    exp.write_text(json.dumps(table, indent=1))
    print(f"{out.name}: {len(table)} weapons, ports {', '.join(ports)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=TARGETS["targets"])
    a = ap.parse_args()
    for name in [a.target] if a.target else TARGETS["targets"]:
        build(name)


if __name__ == "__main__":
    main()

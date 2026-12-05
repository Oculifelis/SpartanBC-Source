"""Build the optional datapack for the world selector and standalone installation."""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TITLE = "One-Handed Spears and Battle Hammers"
DESCRIPTION = "Use a shield with Spartan spears and battle hammers."
PROFILE = {"spear": "one_handed_spear", "battle_hammer": "battle_hammer"}


def write_entry(archive, path, content):
    entry = zipfile.ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    archive.writestr(entry, content, compress_type=zipfile.ZIP_DEFLATED)


def pack_files():
    # Older versions read pack_format/supported_formats. New versions use min/max.
    metadata = {"description": DESCRIPTION, "pack_format": 15, "supported_formats": [15, 121],
                "min_format": [15, 0], "max_format": [121, 0]}
    files = {"pack.mcmeta": json.dumps({"pack": metadata}),
             "pack.png": (ROOT / "docs/logo/icon.png").read_bytes()}
    for preset in PROFILE.values():
        files[f"data/spartan_bc/weapon_attributes/{preset}.json"] = (
            ROOT / f"data/{preset}.json").read_text(encoding="utf-8")
    for path in sorted((ROOT / "data/items").glob("*.json")):
        port = json.loads(path.read_text())
        for kind, preset in PROFILE.items():
            for item in port["types"].get(kind, []):
                key = f"data/{port['namespace']}/weapon_attributes/{item}.json"
                content = json.dumps({"parent": f"spartan_bc:{preset}"})
                if files.setdefault(key, content) != content:
                    raise ValueError(f"Conflicting one-handed moveset for {key}")
    return files


def build_zip():
    path = ROOT / "build/datapacks/Spartan-One-Handed-1.0.0.zip"
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in pack_files().items():
            write_entry(archive, name, content)
    return path


if __name__ == "__main__":
    print(build_zip())

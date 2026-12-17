"""Validate a candidate's encoded pixels and run the desktop hatch-pet checks."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image

from layout import ATLAS, CLIPS, OUTPUT, PETS, ROOT, SLOTS, box, selected
from render import sha256


def check_pixels(atlas):
    if atlas.size != ATLAS or atlas.mode != "RGBA" or getattr(atlas, "is_animated", False):
        raise ValueError(f"Expected a static RGBA {ATLAS} atlas")
    # Check invisible RGB without treating low-opacity whiskers as empty pixels.
    blank = atlas.getchannel("A").point(lambda a: 255 if a == 0 else 0)
    if any(ch.getextrema()[1] for ch in Image.composite(
            atlas.convert("RGB"), Image.new("RGB", ATLAS), blank).split()):
        raise ValueError("Invisible RGB residue")
    bounds = {}
    for row in range(17):
        for col in range(8):
            cell = atlas.crop(box(col, row))
            if (col, row) not in SLOTS:
                if cell.getbbox():
                    raise ValueError(f"Unused slot {col},{row} is not blank")
                continue
            clip, i = SLOTS[col, row]
            rect = cell.getchannel("A").point(lambda a: 255 if a >= 16 else 0).getbbox()
            if rect is None or min(rect[:2]) == 0 or rect[2] == 192 or rect[3] == 208:
                raise ValueError(f"Empty or cropped cell {clip.name} {i}: {rect}")
            bounds.setdefault(clip.name, []).append(rect)

    jump = [b[3] for b in bounds["jumping"]]
    if min(jump[0], jump[3]) - min(jump[1:3]) < 4:
        raise ValueError(f"Jump has no visible lift: {jump}")
    for clip in CLIPS:
        unique = {atlas.crop(box(*clip.slot(i))).tobytes() for i in range(len(clip.samples))}
        if len(unique) != len(clip.samples):
            raise ValueError(f"Repeated frame in {clip.name}")
    return bounds


def desktop_scripts(directory):
    directory = directory or os.getenv("HATCH_PET_SCRIPTS")
    if directory:
        return Path(directory)
    installed = Path.home() / ".codex/skills/hatch-pet/scripts"
    if (installed / "validate_atlas.py").exists():
        return installed
    if os.name == "nt":
        apps = Path(os.environ["ProgramFiles"]) / "WindowsApps"
        matches = sorted(apps.glob("OpenAI.Codex_*/app/resources/skills/skills/.curated/hatch-pet/scripts"))
        if matches:
            return matches[-1]
    return None


def validate(pet, path, hatch=None, require_official=False):
    manifest = json.loads((ROOT / pet / "pet.json").read_text(encoding="utf-8"))
    if manifest["spriteVersionNumber"] != 3 or manifest["spritesheetPath"] != path.name:
        raise ValueError(f"Manifest mismatch for {pet}")
    if path.stat().st_size > 32 * 1024**2:
        raise ValueError("Exceeds local previewer limit")
    with Image.open(path) as atlas:
        if atlas.format != "WEBP" or b"VP8L" not in path.read_bytes()[:64]:
            raise ValueError("Expected lossless WebP")
        bounds = check_pixels(atlas)
    qa = OUTPUT / pet / ("package-qa" if path.parent == ROOT / pet else "qa")
    qa.mkdir(parents=True, exist_ok=True)
    scripts = desktop_scripts(hatch)
    if scripts:
        # The desktop continuity utility only accepts 11 rows. Rows 9–10
        # are identical in v2 and v3. Structural validation uses the full WebP.
        strip = qa / "gaze-input.png"
        with Image.open(path) as sheet:
            sheet.crop((0, 0, 1536, 11 * 208)).save(strip)
        for tool, report, source, flags in (
                ("validate_atlas", "official", path, ["--require-v3"]),
                ("measure_direction_continuity", "continuity", strip, [])):
            result = qa / f"{report}.json"
            subprocess.run([sys.executable, "-B", str(scripts / f"{tool}.py"), str(source),
                            *flags, "--json-out", str(result)], check=True,
                           stdout=subprocess.DEVNULL)
            data = json.loads(result.read_text(encoding="utf-8"))
            if not data["ok"]:
                raise ValueError(data)
            if data.get("warnings"):
                print(f"Review {result}", data["warnings"])
    elif require_official:
        raise ValueError("Set HATCH_PET_SCRIPTS or --hatch for final checks")
    else:
        print("No desktop hatch-pet found. Only local checks ran.")
    summary = dict(sha256=sha256(path), bounds=bounds, desktop_checks=bool(scripts))
    (qa / "checks.json").write_text(json.dumps(summary, indent=2))
    print(f"{pet} passed, {sum(map(len, bounds.values()))} cells, {path.stat().st_size} bytes")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pet", choices=(*PETS, "all"))
    p.add_argument("--installed", action="store_true")
    p.add_argument("--hatch")
    args = p.parse_args()
    for name in selected(args.pet):
        validate(name, (ROOT if args.installed else OUTPUT) / name / "spritesheet.webp",
                 args.hatch, require_official=True)

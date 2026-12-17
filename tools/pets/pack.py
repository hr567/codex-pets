"""Downsample only the named Blender renders and assemble a static lossless sheet."""
import argparse
import shutil

from PIL import Image

from layout import ATLAS, CELL, OUTPUT, PETS, ROOT, SLOTS, box, selected
from render import check_batch, sha256
from validate import validate


def downsample(frame):
    if frame.mode != "RGBA":
        raise ValueError("Blender must export RGBA")
    # Resample premultiplied channels, then explicitly clear RGB at zero alpha.
    tile = frame.convert("RGBa").resize(CELL, Image.Resampling.LANCZOS).convert("RGBA")
    tile.paste((0, 0, 0, 0), mask=tile.getchannel("A").point(lambda a: 255 if a == 0 else 0))
    return tile


def pack(pet):
    paths = {slot: c.filename(i) for slot, (c, i) in SLOTS.items()}
    root, size = check_batch(pet, "atlas", paths.values())
    if size[0] < CELL[0] * 4:
        raise ValueError("Production sheets require at least 4× supersampling")
    atlas = Image.new("RGBA", ATLAS)
    for slot, name in paths.items():
        with Image.open(root / name) as frame:
            if frame.size != size:
                raise ValueError(f"Unexpected dimensions for {name}")
            atlas.paste(downsample(frame), box(*slot))

    out = OUTPUT / pet / "spritesheet.webp"
    atlas.save(out, lossless=True, method=6, exact=True)
    with Image.open(out) as decoded:
        if atlas.tobytes() != decoded.convert("RGBA").tobytes():
            raise ValueError("WebP failed lossless round trip")
    print(pet, out, sha256(out))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pet", choices=(*PETS, "all"))
    p.add_argument("--hatch", help="Desktop hatch-pet scripts directory")
    p.add_argument("--install", action="store_true", help="Replace packages after review")
    args = p.parse_args()
    candidates = {}
    for pet in selected(args.pet):
        path = pack(pet)
        validate(pet, path, args.hatch, require_official=args.install)
        candidates[pet] = path
    if args.install:
        for pet, path in candidates.items():
            target = ROOT / pet / path.name
            staging = target.with_suffix(".webp.tmp")
            shutil.copyfile(path, staging)
            if sha256(staging) != sha256(path):
                raise ValueError(f"Copy failed for {pet}")
            staging.replace(target)


if __name__ == "__main__":
    main()

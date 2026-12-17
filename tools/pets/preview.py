"""Show actual packaged v3 pixels and encode the Blender motion reel."""
import argparse
import itertools
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

from layout import BY_NAME, CELL, CLIPS, OUTPUT, PETS, ROOT, box, project, selected
from render import REEL, blender, check_batch, shots

LIGHT = (235, 238, 243)
DARK = (32, 36, 45)


def matte(frame, color):
    canvas = Image.new("RGB", frame.size, color)
    canvas.paste(frame, mask=frame.getchannel("A"))
    return canvas


def contact(atlas, size, color):
    w, h = size
    caption = 20
    grid = Image.new("RGB", (8 * w, 10 * (h + caption)), color)
    draw = ImageDraw.Draw(grid)
    font = ImageFont.load_default(size=13)
    ink = DARK if color == LIGHT else LIGHT
    for n, clip in enumerate([c for c in CLIPS if c.name != "look"]):
        x = 4 * w * (n % 2)
        y = (h + caption) * (n // 2)
        draw.text((x + 6, y + 3), clip.name, fill=ink, font=font)
        for i in range(len(clip.samples)):
            tile = atlas.crop(box(*clip.slot(i))).resize(size, Image.Resampling.LANCZOS)
            grid.paste(tile, (x + w * i, y + caption), tile)
    for i in range(16):
        x, y = w * (i % 8), (h + caption) * (8 + i // 8)
        draw.text((x + 6, y + 3), f"{i*22.5:g}°", fill=ink, font=font)
        tile = atlas.crop(box(*BY_NAME["look"].slot(i))).resize(size, Image.Resampling.LANCZOS)
        grid.paste(tile, (x, y + caption), tile)
    return grid


def desktop(pet, source=None):
    root = OUTPUT / pet
    out = root / "desktop"
    out.mkdir(parents=True, exist_ok=True)
    with Image.open(source or root / "spritesheet.webp") as im:
        atlas = im.convert("RGBA")
    for label, size, color in (("atlas", CELL, LIGHT), ("dark", CELL, DARK),
                               ("mini", (112, 121), LIGHT), ("mini-dark", (112, 121), DARK)):
        contact(atlas, size, color).save(out / f"{label}.png")
    for clip in CLIPS:
        frames = [matte(atlas.crop(box(*clip.slot(i))), LIGHT) for i in range(len(clip.ms))]
        frames[0].save(out / f"{clip.name}.png", save_all=True,
                       append_images=frames[1:], loop=0, duration=list(clip.ms))
    # Lossless APNG keeps the exact desktop millisecond timings, including 175 ms.
    poses = [("neutral", 0), *(("jumping", i) for i in range(4)), ("idle", 0)]
    frames = [matte(atlas.crop(box(*BY_NAME[n].slot(i))), LIGHT) for n, i in poses]
    frames[0].save(out / "landing.png", save_all=True, append_images=frames[1:],
                   loop=0, duration=[500, *BY_NAME["jumping"].ms, 500])
    views = Image.new("RGB", (CELL[0] * 4, CELL[1] * 2), LIGHT)
    for i, clip in enumerate(sorted((c for c in CLIPS if c.heading is not None),
                                    key=lambda c: c.heading)):
        tile = atlas.crop(box(*clip.slot(0)))
        views.paste(tile, (i % 4 * CELL[0], i // 4 * CELL[1]), tile)
    views.save(out / "views.png")
    cards = "".join(f'<figure><img src="{n}.png"><figcaption>{n}</figcaption></figure>'
                    for n in [c.name for c in CLIPS] + ["landing"])
    (out / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f'<title>{pet} · v3</title><style>body{{font:16px system-ui;background:#ebeef3;'
        'color:#20242d}}main{display:flex;flex-wrap:wrap}figure{margin:12px;text-align:center}'
        f'</style><h1>{pet}</h1><main>{cards}</main>', encoding="utf-8")


def movie(pet):
    groups = {name: [s[2] for s in shots("hd", [name])] for name in REEL}
    root, size = check_batch(pet, "hd", itertools.chain(*groups.values()))
    if size != (1152, 1248):
        raise ValueError("HD previews use 6× scale")
    target = root.parent / f"{pet}.mp4"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", "1152x1248", "-r", "30", "-i", "-",
           "-vcodec", "libx264", "-crf", "15", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(target)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for name, repeat in (("waving", 2), ("running", 3), ("running-right", 5),
                                 ("jumping", 2)):
                for idx, path in enumerate(groups[name] * repeat):
                    with Image.open(root / path) as frame:
                        if frame.size != size or frame.mode != "RGBA":
                            raise ValueError(path)
                        # The extended pose of a stride can fall between the four
                        # desktop samples. Inspect the full-rate frames too.
                        if idx < len(groups[name]):
                            rect = frame.getchannel("A").point(lambda a: 255 if a >= 24 else 0).getbbox()
                            if (not rect or min(rect[:2]) == 0
                                    or rect[2] == size[0] or rect[3] == size[1]):
                                raise ValueError(f"Empty or cropped HD frame {path}: {rect}")
                        proc.stdin.write(matte(frame, LIGHT).tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise SystemExit(f"Encoding failed for {pet}")
    subprocess.run([ffmpeg, "-v", "error", "-xerror", "-i", str(target), "-f", "null", "-"],
                   check=True)
    print(target)


def model_views(names):
    """Render a separate orthographic study of the same neutral pose at six angles."""
    angles = (0, 45, 90, 180, 270, 315)
    width, height = 384, 416
    rows = []
    for pet in names:
        out = OUTPUT / pet / "studio"
        out.mkdir(parents=True, exist_ok=True)
        subprocess.run([blender(), "-b", "--factory-startup", "--disable-autoexec",
                        str(project(pet)), "-t", "16", "--python-exit-code", "1",
                        "--python", str(ROOT / "blender/common/views.py"), "--",
                        str(out), *map(str, angles)], check=True)
        row = Image.new("RGB", (width * len(angles), height), LIGHT)
        for i, angle in enumerate(angles):
            with Image.open(out / f"{angle:03}.png") as frame:
                rect = frame.getchannel("A").getbbox()
                if not rect or min(rect[:2]) == 0 or rect[2] == frame.width or rect[3] == frame.height:
                    raise ValueError(f"Check the {angle} degree studio view of {pet}")
                row.paste(matte(frame.resize((width, height), Image.Resampling.LANCZOS), LIGHT),
                          (i * width, 0))
        row.save(out / "views.png")
        rows.append(row)
    if len(rows) > 1:
        gallery = Image.new("RGB", (width * len(angles), height * len(rows)), LIGHT)
        for i, row in enumerate(rows):
            gallery.paste(row, (0, height * i))
        gallery.save(OUTPUT / "studio.png")


def lineup():
    """Show all four complete rigs together and compare the same V3 poses."""
    w, h = (384, 416)
    hero = Image.new("RGB", (w * len(PETS), h), LIGHT)
    for i, pet in enumerate(PETS):
        with Image.open(OUTPUT / pet / "atlas" / "idle-00.png") as portrait:
            hero.paste(matte(portrait.resize((w, h), Image.Resampling.LANCZOS), LIGHT),
                       (i * w, 0))
    hero.save(OUTPUT / "lineup.png")
    frames, times = [], []
    for name in ("neutral", "waving", "running", "jumping", "running-right",
                 "up-right", "down", "look", "waiting", "review", "failed"):
        clip = BY_NAME[name]
        cells = [Image.open(OUTPUT / pet / "desktop" / f"{name}.png") for pet in PETS]
        for _ in range(3 if clip.heading is not None else 1):
            for idx, duration in enumerate(clip.ms):
                frame = Image.new("RGB", (CELL[0] * len(PETS), CELL[1]), LIGHT)
                for pos, image in enumerate(cells):
                    image.seek(idx)
                    frame.paste(image, (pos * CELL[0], 0))
                frames.append(frame)
                times.append(duration)
        for image in cells:
            image.close()
    frames[0].save(OUTPUT / "desktop-motion.png", save_all=True, append_images=frames[1:],
                   loop=0, duration=times)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pet", choices=(*PETS, "all"))
    p.add_argument("--mode", choices=("desktop", "hd", "views", "all"), default="all")
    args = p.parse_args()
    if args.mode in ("all", "views"):
        model_views(selected(args.pet))
    for name in selected(args.pet):
        if args.mode in ("all", "desktop"):
            desktop(name)
        if args.mode in ("all", "hd"):
            movie(name)
    if args.pet == "all" and args.mode in ("all", "desktop"):
        lineup()

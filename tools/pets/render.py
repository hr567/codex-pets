"""Launch Blender for the desktop sheet, a turntable of runs or an HD reel."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

from layout import BY_NAME, CELL, CLIPS, OUTPUT, PETS, ROOT, project, selected

WORKER = ROOT / "blender/common/shoot.py"
# Full-rate excerpts. Looping a gait in the presentation needs only one rendered stride.
REEL = ("waving", "jumping", "running", "running-right")
LENGTHS = {"idle": 198, "waving": 21, "jumping": 25, "failed": 37, "waiting": 30,
           "running": 25, "review": 31, "look": 80, "neutral": 1}


def blender():
    path = os.getenv("BLENDER") or shutil.which("blender")
    if not path:
        path = Path(os.getenv("ProgramFiles", "C:/Program Files")) / "Blender Foundation/Blender 5.3/blender.exe"
    if not Path(path).is_file():
        raise SystemExit("Set BLENDER to the full path of Blender 5.3")
    return str(path)


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def shots(mode, actions):
    for clip in CLIPS:
        if actions and clip.name not in actions:
            continue
        if mode == "hd":
            if not actions and clip.name not in REEL:
                continue
            for idx in range(LENGTHS.get(clip.name, 16)):
                yield clip.samples[0] + idx, clip.heading, f"{clip.name}-{idx:03d}.png"
        elif mode == "audit":
            continue
        else:
            for idx, frame in enumerate(clip.samples):
                if mode == "proof" and idx and clip.name not in ("jumping", "look"):
                    continue
                if mode == "proof" and clip.name == "look" and idx % 4:
                    continue
                yield frame, clip.heading, clip.filename(idx)


def render(pet, mode, actions, scale, samples, denoise, threads, resume):
    source = project(pet)
    if not source.is_file() or source.stat().st_size < 1024:
        raise SystemExit(f"Missing {source} or unresolved Git LFS pointer")
    root = OUTPUT / pet / mode
    root.mkdir(parents=True, exist_ok=True)
    job = root / "job.json"
    config = {
        "source": sha256(source), "worker": sha256(WORKER),
        "layout": sha256(Path(__file__).with_name("layout.py")),
        "size": [x * scale for x in CELL], "samples": samples, "denoise": denoise,
    }
    # Keep a record per frame so a changed project cannot silently reuse stale shots.
    key = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
    record = root / "renders.json"
    results = json.loads(record.read_text()) if record.exists() else {}
    batch = [s for s in shots(mode, actions)
             if not (resume and results.get(s[2]) == key and (root / s[2]).is_file())]
    if not batch and mode != "audit":
        return root
    for _, _, name in batch:
        results.pop(name, None)
    record.write_text(json.dumps(results, indent=2))
    job.write_text(json.dumps(dict(config, root=str(root), shots=batch, key=key), indent=2))
    command = [blender(), "--background", "--factory-startup", "--disable-autoexec",
               str(source), "--threads", str(threads), "--python-exit-code", "1",
               "--python", str(WORKER), "--", str(job)]
    print(f"{pet} {mode}, {len(batch)} shots, {config['size']} @ {samples} samples", flush=True)
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace") as process:
        for line in process.stdout:
            print(line.rstrip(), flush=True)
            if line.startswith("shot "):
                results[line.split()[2]] = key
                record.write_text(json.dumps(results, indent=2))
        if process.wait() or any(results.get(s[2]) != key for s in batch):
            raise SystemExit(f"Render interrupted for {pet}, inspect the log then use --resume")
    return root


def check_batch(pet, mode, required):
    root = OUTPUT / pet / mode
    job = json.loads((root / "job.json").read_text())
    results = json.loads((root / "renders.json").read_text())
    if job["source"] != sha256(project(pet)) or job["worker"] != sha256(WORKER) or (
            job["layout"] != sha256(Path(__file__).with_name("layout.py"))):
        raise ValueError(f"Project or tools changed. Re-render {pet} {mode}")
    for name in required:
        if results.get(name) != job["key"] or not (root / name).is_file():
            raise ValueError(f"Missing or stale frame {name}. Re-render {pet} {mode} --resume")
    return root, tuple(job["size"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pet", choices=(*PETS, "all"))
    p.add_argument("--mode", choices=("atlas", "proof", "hd", "audit"), default="atlas")
    p.add_argument("--action", choices=BY_NAME, action="append")
    p.add_argument("--scale", type=int, help="Integer multiple of 192 × 208")
    p.add_argument("--samples", type=int)
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--no-denoise", action="store_true")
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    scale = args.scale if args.scale is not None else {"atlas": 4, "hd": 6}.get(args.mode, 1)
    if scale < 1 or (args.samples is not None and args.samples < 1) or args.threads < 0:
        p.error("Invalid scale, sample count or thread count")
    for pet in selected(args.pet):
        samples = args.samples
        if samples is None:
            # The narrow cel outlines and embroidery benefit from an extra sample.
            samples = {"atlas": 6, "hd": 4}.get(args.mode, 2)
            if pet == "renne" and args.mode in ("atlas", "hd"):
                samples += 1
        # Keep Renne's fine painted highlights and ink strokes sharp.
        denoise = pet != "renne" and not args.no_denoise
        render(pet, args.mode, args.action, scale, samples, denoise,
               args.threads, args.resume)


if __name__ == "__main__":
    main()

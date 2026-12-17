"""Offline contract checks. No Blender or Windows installation required."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import pack
import render
from layout import ATLAS, BY_NAME, CELL, CLIPS, SLOTS, box
from validate import check_pixels


class PipelineTests(unittest.TestCase):
    def test_packaged_render_settings(self):
        with patch("sys.argv", ["render.py", "all"]), patch.object(render, "render") as run:
            render.main()
        settings = {call.args[0]: call.args[3:6] for call in run.call_args_list}
        self.assertEqual(settings, {
            "renne": (4, 7, False),
            "blackmi": (4, 6, True),
            "miaomiao": (4, 6, True),
            "mango": (4, 6, True),
        })

    def test_layout(self):
        self.assertEqual(len(SLOTS), 77)
        self.assertEqual(sum(len(c.samples) for c in CLIPS), 77)
        self.assertEqual(len(set(c.name for c in CLIPS)), 17)
        self.assertEqual(BY_NAME["neutral"].slot(0), (6, 0))
        self.assertEqual(BY_NAME["look"].slot(8), (0, 10))
        self.assertEqual(BY_NAME["look"].slot(15), (7, 10))
        self.assertEqual(BY_NAME["down-left"].slot(3), (3, 16))
        self.assertEqual(sum(BY_NAME["idle"].ms), 6600)
        for clip in CLIPS:
            self.assertEqual(len(clip.samples), len(clip.ms))
        angles = [h for _, h, _ in render.shots("atlas", None) if h is not None]
        self.assertCountEqual(angles, list(range(0, 360, 45)) * 4)
        self.assertEqual(list(render.shots("hd", ["running-right"]))[-1][0], 426)
        self.assertEqual(len(list(render.shots("hd", None))), 87)

    def test_alpha_resample(self):
        im = Image.new("RGBA", (768, 832), (255, 0, 0, 0))
        im.paste((0, 255, 0, 255), (83, 52, 503, 790))
        reduced = pack.downsample(im)
        self.assertEqual(reduced.size, CELL)
        self.assertEqual(reduced.getpixel((0, 0)), (0, 0, 0, 0))
        self.assertEqual(reduced.getchannel("R").getextrema(), (0, 0))

    @unittest.skipUnless(shutil.which("node"), "Run in the preview workspace to compare layouts")
    def test_matches_preview(self):
        script = """
        import {getAnimationStates, getFrameSource} from './src/lib/sprite.ts';
        const rows = getAnimationStates(3).map(c => [c.id, c.frameDurationsMs,
          Array.from({length:c.frames}, (_,i) => getFrameSource(c,i))]);
        console.log(JSON.stringify(rows));
        """
        rows = json.loads(subprocess.check_output(
            ["node", "--experimental-strip-types", "--input-type=module", "-e", script],
            cwd=render.ROOT))
        self.assertCountEqual(BY_NAME, [row[0] for row in rows])
        for name, timings, frames in rows:
            clip = BY_NAME[name]
            if name != "neutral":
                self.assertEqual(timings, list(clip.ms))
            self.assertEqual([(f["column"], f["row"]) for f in frames],
                             [clip.slot(i) for i in range(len(clip.samples))])

    def test_corrupt_cells(self):
        sheet = Image.new("RGBA", ATLAS)
        for slot, (clip, idx) in SLOTS.items():
            x, y = box(*slot)[:2]
            lift = 14 if clip.name == "jumping" and idx in (1, 2) else 0
            sheet.paste((100 + idx, 10, 90, 255), (x+20, y+30-lift, x+170, y+180-lift))
        self.assertIn("look", check_pixels(sheet))
        for color, expected in [((22, 0, 0, 0), "residue"), ((22, 0, 0, 255), "Unused")]:
            sheet.putpixel((1490, 3400), color)
            with self.assertRaisesRegex(ValueError, expected):
                check_pixels(sheet)
        sheet.putpixel((1490, 3400), (0, 0, 0, 0))
        sheet.paste(sheet.crop(box(0, 4)), box(1, 4))
        sheet.paste(sheet.crop(box(0, 4)), box(2, 4))
        with self.assertRaisesRegex(ValueError, "lift"):
            check_pixels(sheet)

    def test_frame_not_reused_when_project_changes(self):
        # Use two different local files as distinct source revisions.
        src = Path(__file__)
        shot = {"layout": render.sha256(src.with_name("layout.py")),
                "source": render.sha256(src), "worker": render.sha256(render.WORKER),
                "key": "abc", "size": [768, 832]}
        batch = [json.dumps(shot), '{"frame.png":"abc"}']
        with (patch.object(Path, "read_text", side_effect=batch * 2),
              patch.object(Path, "is_file", return_value=True),
              patch.object(render, "project", side_effect=[src, render.WORKER])):
            render.check_batch("pet", "atlas", ["frame.png"])
            with self.assertRaisesRegex(ValueError, "changed"):
                render.check_batch("pet", "atlas", ["frame.png"])


if __name__ == "__main__":
    unittest.main()

"""V3 slot, Blender timeline and desktop cadence shared by the CLI tools."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "output" / "blender"
PETS = ("renne", "blackmi", "miaomiao", "mango")
CELL = (192, 208)
ATLAS = (CELL[0] * 8, CELL[1] * 17)
RUN = (411, 415, 419, 423)
BEATS = (120,) * 4


@dataclass(frozen=True)
class Clip:
    name: str
    row: int
    samples: tuple[int, ...]
    ms: tuple[int, ...]
    heading: int | None = None

    def slot(self, index):
        if self.name == "neutral":
            return 6, 0
        return index % 8, self.row + index // 8

    def filename(self, index):
        return f"{self.name}-{index:02d}.png"


CLIPS = (
    Clip("idle", 0, (1, 61, 91, 129), (2010, 990, 1260, 2340)),
    Clip("running-right", 1, RUN, BEATS, 90),
    Clip("running-left", 2, RUN, BEATS, 270),
    Clip("waving", 3, (201, 205, 209, 214), (140, 140, 140, 280)),
    Clip("jumping", 4, (231, 236, 242, 247), (175, 175, 175, 315)),
    Clip("failed", 5, (261, 269, 278, 286), (280, 280, 280, 380)),
    Clip("waiting", 6, (301, 308, 315, 321), (225, 225, 225, 335)),
    Clip("running", 7, (341, 346, 352, 357), (180, 180, 180, 280)),
    Clip("review", 8, (371, 378, 385, 391), (225, 225, 225, 355)),
    Clip("look", 9, tuple(range(431, 511, 5)), (160,) * 16),
    Clip("up", 11, RUN, BEATS, 0),
    Clip("down", 12, RUN, BEATS, 180),
    Clip("up-right", 13, RUN, BEATS, 45),
    Clip("up-left", 14, RUN, BEATS, 315),
    Clip("down-right", 15, RUN, BEATS, 135),
    Clip("down-left", 16, RUN, BEATS, 225),
    Clip("neutral", 0, (521,), (1000,)),
)
BY_NAME = {c.name: c for c in CLIPS}
SLOTS = {c.slot(i): (c, i) for c in CLIPS for i in range(len(c.samples))}


def project(pet):
    return ROOT / "blender" / pet / f"{pet}.blend"


def selected(pet):
    return PETS if pet == "all" else (pet,)


def box(col, row):
    w, h = CELL
    return col * w, row * h, (col + 1) * w, (row + 1) * h

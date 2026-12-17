# Editing the Blender pets

Each `blender/<id>/<id>.blend` is the editable source for one character. Keep
Git LFS enabled for both the projects and the packaged WebPs. Use
`git lfs pull` in a fresh checkout before opening or rendering a model. Blender
5.3.1 with Cycles on CPU is the tested production environment. The files have
their own materials, animation data and cameras. They need no downloaded
textures, linked rigs, external simulation caches or startup scripts.

## Edit a character

Work on the saved project in Blender. Save the project before exporting.
Use the frame markers on the 30 fps timeline to inspect a pose. Select the
armature and use Pose Mode to edit a control, then insert keys. Inspect keys
in the Dope Sheet and refine the timing in the Graph Editor. Keep the loop's
closing key equal to its initial pose. Save the independent actions with a
fake user if they are not assigned to an NLA strip.

| Project | Editing controls |
| --- | --- |
| Renne | Edit `Renne • performance` for export. Each take also has a separate action. The `Stage` camera frames the whole body. Inspect the expression at frame 521 with any of the four `Head` cameras. Restore `Stage` before exporting. |
| Blackmi | Edit the active `Blackmi • Performance 01–522` action with the forefoot and hind-leg IK targets, head, ear, gaze and short tail controls. The 14 packed `Tuxedo` images hold the UV paint for the white nose marking, chest, socks and other coat details. |
| Miaomiao | Enter NLA Tweak Mode on a clip to change that action. The front and rear IK targets and plume chain control paw contact and the long tail. Keep the asymmetrical shoulder and face colours on the correct side. |
| Mango | Edit the active `Mango • Performance 01–522` action with the head, gaze, shoulder, pelvis, paw targets and tail chain. Keep the interrupted tabby bars and the rings on the orange tail attached to the mesh. |

### Renne based on the original illustration

Open [renne.blend](renne/renne.blend) to edit the Nocturne model used for
the packaged atlas. The file opens on the front design pose at frame 521. Press
F12 for the finished Cycles colours. The original full-length illustration
guided the front silhouette. The profile and rear curls are reconstructed
from the available angled sprites. The model uses no reference image planes.

Select `Renne` in Pose Mode and edit `Renne • performance`. Play from frame
1 for idle, 201 for the wave, 231 for the jump, 261 for disappointment,
301 for waiting, 341 for work, 371 for review, 411 for the stride and
431 for gaze. Each sequence also has a separate action. Use `lid.L/R`
and its `blink` property, translate `iris.L/R` and adjust `part`, `grin`
or `pout` on `mouth`. The three controls `fall`, `curl` and `tip` on each
side move the long locks. Check raised hands against the curls at frame 209.

Edit `Paint` for the hair highlights, eye colour and blush. The `InkAO`
and `InkShade` point attributes store rest-pose occlusion and key shadows.
Adjust the last two mix nodes in each shaded material for the tint. After
large mesh changes, check these masks under the fringe and along the dress.
The `Ink • after posing` geometry node modifier controls the outline width
after armature deformation. Keep it last in the stack.

Use frame 521 for comparison with the illustration. The slight head tilt
is keyed in the neutral pose. Edit the face symmetrically in rest position.
Keep the large catchlights on the same side of both irises. Check the
tapered outer lashes against the temples at frames 451 and 491, then scrub
through the blink at 83–98. In Edit Mode hover over one lock and press
`L` to select its connected vertices. The thin temple layers and the
long shoulder curls are separate strands. Preserve the openings between
the curls when checking the front and three-quarter views.

The upper arms, forearms and hands have the solved
rotations baked into their keys. Pose them from the shoulder to the fingertips.
Use `thumb` and `finger0` through `finger3` for the separate digits. Check
the wave at 209, the clasp at 315 and the thinking pose at 385. The `hip`,
`knee` and `foot` rotations control each leg. Inspect the soles at 231 and
247 and the stride at 411, 415, 419 and 423.

Edit the cheek profile on `Porcelain • face`. Match `Lashes • velvet.L/R`
and `Sclera • almond.L/R` to the new contour. Check the `Fold` and `Cover`
shape keys on `Amber • iris.L/R` and `Reflections.L/R` with `blink` at
0.2 intervals up to 1.0 so the highlights disappear under the lid.
Compare frames 431, 451, 471 and 491 with the neutral pose at 521.

The `forelock`, `bang.L/R`, `ear.L/R`, `ribbon` and `loop` controls follow
the head. Use `fall`, `curl` and `tip` on each side to shape the long hair.
The `petticoat` control moves both skirt layers. The `sash` and `tail.L/R`
controls move the back bow and its ends. Inspect the profile for clearance
around the cravat, cuffs, hem and hair while the character moves.

### Cat rigs and coats

When retiming the cats, key the paw pads along with the foot controls.
Blackmi's foot property `pressure` is 1 when planted. Mango's `splay`
drives the `Lifted` shape key when the paw leaves the floor. On Miaomiao,
animate the corresponding `Pads.*` bone with each `IK.*` target in the NLA
clip. Check the underside in the wave and the resting paw in the idle.

On Mango, the local X rotation of `Pelvis` drives the `Stride • flank` shape
keys on the torso, both haunches and their matching `Silk` strand guides.
Edit `Basis` at frame 1 for the seated outline and check the stride at
frames 411–427. Keep the fur roots on the skin in both shapes. Inspect the
shoulder-to-hip curve from the front, three-quarter and rear views.

Use Texture Paint or the Image Editor on the embedded coat maps. The eyes,
whiskers and nose are separate geometry. Keep their shapes out of the fur
paint, especially where the head turns in profile.

| Cat | Coat inputs in the Shader Editor |
| --- | --- |
| Blackmi | Each painted surface uses a separate packed `Tuxedo` map on `Coat • unwrap`. Edit the cheek and breast maps separately. |
| Miaomiao | The `Pigment chart` UV layer addresses the packed `Miaomiao • coat pigment source`. The `Porcelain` attribute controls its influence over the `Pigment` vertex colours. The strands have their own `Tint`. |
| Mango | The `Mango • markings` UV layer samples the packed orange coat. Use the `Local overcoat` mask to blend with the `Tabby` vertex colours. Preserve the ring pattern on the tail. |

Use Vertex Paint for colour attributes and the Shader Editor for the finish.
Keep the coat UV layers when remeshing. Repack changed images before saving.
Inspect the corresponding groom after changes. Edit the strand guides and
their material colours when changing coat length or colour boundaries.
View a rendered frame with F12 to check fine hair, masks and eye reflections.
For a replacement image texture, use **File → External Data → Pack Resources**
and save the project. The export worker checks for external dependencies on load.

## Timeline and camera

| Motion | First frame | V3 sample frames |
| --- | ---: | --- |
| Idle | 1 | 1, 61, 91, 129 |
| Waving | 201 | 201, 205, 209, 214 |
| Jumping | 231 | 231, 236, 242, 247 |
| Failed | 261 | 261, 269, 278, 286 |
| Waiting | 301 | 301, 308, 315, 321 |
| Working (`running`) | 341 | 341, 346, 352, 357 |
| Review | 371 | 371, 378, 385, 391 |
| Gait | 411 | 411, 415, 419, 423 |
| Gaze | 431 | Every fifth frame through 506 |
| Neutral | 521 | 521 |

The model faces −Y with +Z up. The portrait camera covers standing or sitting
poses and the jump. For the eight runs the export worker creates an orthographic
camera in memory and films one stride around the model. The scene properties
`run_target` and `run_scale` set the shared centre and framing. The optional
`run_side` and `run_pitch` angles control elevation. `run_reveal` turns the
side camera toward the face to clear Renne's hair. Keep a margin around both
the feet and moving extremities. Never rescale individual frames. The 16
gaze directions start at screen up and advance clockwise by 22.5°.

## Render and inspect

Run from the repository root using Python 3.12 and Blender 5.3. Set `BLENDER`
to the executable if it is outside PATH and the default Windows install location.
Set `HATCH_PET_SCRIPTS` to the installed desktop hatch-pet scripts folder
containing `validate_atlas.py` if auto-detection fails.

```powershell
uv venv --python 3.12 output/blender/.venv
$py = "output/blender/.venv/Scripts/python.exe"
uv pip install --python $py -r tools/pets/requirements.txt
& $py -m unittest discover -s tools/pets -v
& $py tools/pets/render.py all --mode audit
& $py tools/pets/render.py renne --mode proof
& $py tools/pets/render.py mango --mode proof --scale 2 --action jumping
& $py tools/pets/preview.py all --mode views
```

Use a single ID (`renne`, `blackmi`, `miaomiao`, `mango`) or `all`.
Proof and audit outputs are isolated from production. Repeat `--action`
to select a subset. Use `--threads` to limit CPU use. The worker never
resaves a project. Outputs go under `output/blender/<id>/` and stay local.

```powershell
& $py tools/pets/render.py all --mode atlas --resume
& $py tools/pets/pack.py all
& $py tools/pets/preview.py all --mode desktop
& $py tools/pets/render.py all --mode hd --resume
& $py tools/pets/preview.py all --mode hd
```

- The atlas pass renders 77 transparent 768 × 832 PNGs per pet. The packer
  uses premultiplied alpha when downsampling, clears invisible RGB and checks
  that decoding the lossless WebP gives the original RGBA pixels. It writes a
  candidate only. Check `qa/` for reports.
- The `views` pass photographs the neutral pose at frame 521, with a fixed
  scale for each model. Inspect `studio/views.png` for the front, three-quarter,
  side and rear views. The four-model contact sheet is `output/blender/studio.png`.
- `desktop/index.html` plays the packaged cells with their native timings.
  Inspect the two contact sheet sizes on light and dark backgrounds, the
  eight-direction sheet, and the jump landing loop. Check asymmetry, paw
  contact, eye directions, clipping and legibility at 112 × 121.
  Rendering all four desktop previews also creates `output/blender/lineup.png`
  and the side-by-side animated `output/blender/desktop-motion.png`.
- The HD reel uses 87 continuous source frames from waving, working,
  running right and jumping, with repeated cycles for inspection. The MP4
  is 1152 × 1248 at 30 fps. Other HD sequences can be rendered separately
  with `--mode hd --action look` and the other action IDs.
- The default Cycles sample counts match the packaged renders. The cats use
  6 for the atlases and 4 for HD. Renne uses 7 and 5 respectively for the
  embroidery and hair highlights. The renderer disables denoising for Renne
  to preserve the painted lines. Use `--samples` to override the sample count
  or `--no-denoise` to disable denoising for the cats.
- Resume skips completed frames whose source, worker, layout and settings
  match. Keep the same scale, samples and denoising for an entire batch.
  A changed project needs a fresh matching batch. Run one worker at a time
  for a given pet and output mode.

## Replace the packages

After visual review, install the candidates together. The install pass rebuilds
them from the checked frame sets and requires official v3 validation for every
selected pet before replacing any existing WebP. The desktop continuity script
requires an 11-row input, so only that measurement uses a lossless crop of
the first 11 rows including both unchanged gaze rows. The structural validator
reads the complete 17-row file. Inspect warnings in the context of the model's
silhouette. Check any reported holes against the original transparent render.

```powershell
& $py tools/pets/pack.py all --install
& $py tools/pets/validate.py all --installed
pnpm run check
pnpm run build
```

Leave the package IDs and manifest paths intact. The preview and desktop read
the same WebPs. The website build requires no Blender or Python dependencies.

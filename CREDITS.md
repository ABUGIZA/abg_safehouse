# abg_safehouse — credits and licences

## Models and textures (stream)

Everything was built from code for this resource with `source/build.py` (Blender 5.2 + Sollumz):
- geometry: `source/scene.py`;
- procedural materials: `source/texlib.py`, `source/mats.py`;
- painted textures: `source/gen_tex.py`.

The pin-board photos are crops of this project's own in-game screenshots (`source/phase0_shots`, `source/phase1_shots`).
Nothing was downloaded.

## Sounds (html/sounds)

Built by `source/make_sounds.py`:
- impacts (clunks, thuds, clicks): real recordings from Kenney's "Impact Sounds" pack, CC0 (public domain), https://www.kenney.nl;
- continuous layers (sliding rumble, friction, motor, air hiss, beeps): synthesized by the script and timed to the animations.

## Game data

`stream/cs4_07_0.ybn` is GTA V's own terrain collision file of the area, edited by `source/build_blockout.py`: 10
triangles under the stair opening are removed and 24 added around it. It contains game data that belongs to Rockstar
Games / Take-Two, works only with a legitimate copy of GTA V on FiveM, and is not covered by this resource's licence.

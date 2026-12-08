# abg_safehouse — guide for AI assistants and developers

> **عربي:** هذا الملف للذكاء الاصطناعي وللمبرمجين. أعطه للذكاء الاصطناعي كما هو مع طلبك، مثلاً: «اقرأ AI_GUIDE.md وانقل البيت إلى هذه الإحداثيات» أو «اجعل الباب يفتح لوظيفة الشرطة فقط».

You are helping a FiveM server owner change this resource. Read this whole file first. Work in small steps, keep a
copy of `stream/` before rebuilding, and tell the owner exactly what to restart and how to test.

## 1. What it is

The resource has two parts:
- a custom interior (MLO) placed in Sandy Shores;
- a script that drives its moving parts.

The house is 12 × 8 m, floor at z ≈ 34.2, heading 45°. Rooms:
- house rooms: living room, kitchen, bedroom;
- under the bed: a stair opening, 18 risers down to a landing 3.3 m below the floor;
- behind a hidden door in the landing wall: the secret room.

Moving parts are separate props that the client spawns inside the interior rooms:
- `abg_bed`: slides 1.2 m in 2.5 s, revealing the stair opening;
- `abg_lamp_off` / `abg_lamp_on`: the bedside lamp, the ox_target trigger for the bed;
- `abg_keypanel`: a 35 cm plate in the landing wall that flips down in 0.6 s;
- `abg_key_*`: 38 key models attached to the panel;
- `abg_secretdoor`: opens in three steps over 3 s (back, hold, slide sideways);
- a button inside the secret room: opens or closes the door.

The keypad display is a DUI page (`html/dui.html`) drawn onto a texture of the panel (`abg_safehouse_tx` / `abg_dui`).

## 2. Rules that must not be broken

1. **The server is the authority.**
   - `server/main.lua` owns the state `{ bed, panel, door }` and publishes it in the global state bag `abg_safehouse`.
   - Clients only send requests (`abg_safehouse:lamp`, `:panel`, `:code`, `:button`). The server checks distance,
     who holds the keypad, and lockout.
2. **The door code never leaves the server.** It lives in `server/config.lua` (a `server_scripts` file, never
   downloaded). The server compares the typed text. Never send the code, or a hint of it, to clients.
3. **Generated files are never edited by hand:** `shared/layout.lua` and everything in `stream/`. They are written by
   `source/build.py` from `source/layout.py` and `source/scene.py`.
4. `stream/_manifest.ymf` must stay. Without it the client crashes when the area streams
   (`GTA5_b3258.exe+93419F`, null interior proxy). The game only creates the interior proxy when the pack manifest
   lists the `.ymap` with the `INTERIOR_DATA` flag. Regenerate it with `source/make_manifest.py` if the
   ymap / ytyp / MLO / collision names ever change.

## 3. Files

| File | Role |
|---|---|
| `fxmanifest.lua` | `this_is_a_map`, ytyp registration, scripts, NUI files |
| `shared/layout.lua` | Generated: world origin, heading, local positions of every moving part, the keys, the doorway box |
| `shared/config.lua` | Settings + `ABG_World(localPos)` / `ABG_Local(worldPos)` helpers (house-local ⇄ world) |
| `server/config.lua` | `ServerConfig.Code` only (server side) |
| `server/main.lua` | State, request checks, auto-close timer that waits while someone stands in the doorway |
| `client/main.lua` | Spawns the props in their rooms, animates them from the state bag, ox_target zones, keypad camera + NUI focus, mouse ray onto the 3D keys, sounds |
| `html/index.html` | NUI: keyboard input capture + sound playback (`html/sounds/*.ogg`) |
| `html/dui.html` | The dot display on the keypad |
| `stream/` | `abg_sh_*` interior models, props, `abg_safehouse_tx.ytd` textures, `abg_safehouse.ybn` interior collision, `abg_safehouse.ymap`/`.ytyp` (MLO), `abg_safehouse_props.ytyp`, **`cs4_07_0.ybn` = the game's terrain collision with the stair hole cut**, `_manifest.ymf` |

All positions in the scripts are **house-local**: x along the 12 m side, y along the 8 m side, z = 0 on the house
floor. Convert with `ABG_World` / `ABG_Local`, so the scripts work at any origin.

## 4. Common tasks

### Change the code, timings, labels, sound
- The code: `server/config.lua`.
- Everything else: `shared/config.lua`.
- Then `restart abg_safehouse`.

### Only some players may open the door (job, item, gang…)
In `server/main.lua`, the `abg_safehouse:code` handler (and `abg_safehouse:button` if wanted): before `openDoor()`,
check the player with your framework, for example Qbox `exports.qbx_core:GetPlayer(src).PlayerData.job.name`, or an
ox_inventory item count. Refuse with
`TriggerClientEvent('abg_safehouse:codeAnswer', src, 'wrong', Config.LockoutSeconds * 1000)`. Always check on the
server, not in the client.

### Several codes, or a code per player
Replace the single comparison in the `:code` handler with a lookup table in `server/config.lua`.

### Add a stash / wardrobe in the secret room
1. Get the world position with `ABG_World(vec3(x, y, z))`. The room spans x −5.3…1.7, y −4.15…0.85, z −3.3.
2. Add an ox_target zone there (client).
3. Open your inventory's stash from the server, e.g. `exports.ox_inventory:RegisterStash(...)`, then `forceOpenInventory`.
   No rebuild is needed.

## 5. Moving the house to another place

Changing `origin` in `shared/layout.lua` is **not enough**:
- the interior's position is baked into `abg_safehouse.ymap`;
- the stair hole is cut into the terrain collision file of the original spot (`cs4_07_0.ybn`).

At a new place the stairs would be blocked by the ground, and the old spot would keep a hole. The house has to be
rebuilt with the tools in `source/`. Everything is generated from `source/layout.py`.

**Needs:**
- Blender 5.2 with Sollumz 2.9 (its Python libraries `szio` and `pymateria` are used directly; no CodeWalker step);
- system Python with numpy and Pillow;
- a legitimate GTA V install, to extract one terrain collision file with OpenIV or CodeWalker.

**Steps:**
1. **Pick the spot.** It must be:
   - flat ground at least 14 × 10 m, with little height difference (the floor sits 0.25 m above the highest ground
     point under the 12 × 8 m footprint);
   - clear of buildings, roads, fences and trees;
   - clear of anything underground (tunnels, interiors), because the basement reaches 3.6 m below the floor.

   Note the centre (x, y) and the heading. Local −Y is the front door side; heading 0 makes the door face south (−Y).
2. **Find the terrain collision file under the stair hole.** The hole is at local x 0.9…4.5, y 1.6…3.0.
   - Use CodeWalker's world view with collision shown, or check which static `.ybn` of the area contains the ground
     triangles there.
   - The name looks like `cs4_07_0`, `cs1_05_2`, etc. It is the normal file, not `hi@…` (that one is vehicle-only).
   - Extract the original from the game files.
3. **Edit `source/layout.py`:** `WORLD_X`, `WORLD_Y`, `HEADING_DEG` (degrees, counter-clockwise from world +X) and
   `VANILLA_YBN` (the name from step 2).
4. **Textures**, once, with system Python: `python source/gen_tex.py <tex cache dir>`.
5. **Build** (writes into `stream/` and `shared/layout.lua`):
   ```
   blender -b --python source/build.py -- <path to the ORIGINAL extracted .ybn> <resource>/stream <tex cache dir>
   ```
   - The floor height is computed from that terrain.
   - The new cut terrain file is written under its own name.
6. **Delete `stream/cs4_07_0.ybn`** if the new file has a different name. Otherwise the old spot keeps its hole.
7. `stream/_manifest.ymf` stays valid: the ymap, ytyp, MLO and collision names do not change when moving.
8. Optional check: `blender -b --python source/verify_walk.py -- <resource>/stream <original .ybn>` walks a 1.80 m
   test body along the route against the exported collision (no obstacles expected with the cut file). Its route
   points are house-local, so they move with the house.
9. **Restart the game client** (stream files are not reloaded by a resource restart) and walk the whole path:
   street → door → bedroom → lamp → stairs → panel → code → secret room → button.

**If the house must stand on a slope:**
- raise `FLOOR_ABOVE_TERRAIN` and check that the outside base model (`abg_sh_base`) covers the gap;
- the basement ceiling must stay under the lowest ground point (`BASE_CEIL` in `layout.py`).

## 6. Changing the look

All geometry is code:
- shapes: `source/scene.py`;
- materials: `source/mats.py`, `source/texlib.py`;
- painted textures: `source/gen_tex.py`;
- sizes: `source/layout.py`.

Rebuild as in section 5, steps 4–5, using the extracted original terrain file. Keep:
- the room boxes and the portals between them consistent, or parts of the interior stop drawing from some angles;
- every moving part's origin as described in `layout.py` (the scripts place them by those origins).

## 7. Known pitfalls (each one was hit and fixed during development)

- **A prop's embedded collision is ignored when its archetype's physics dictionary is empty.** The build writes the
  model's own name there. Keep it, or the bed and door have no collision.
- Vanilla interior props (`v_res_*`, `v_corp_*`) do not appear inside a custom interior. Use `prop_*` models or
  model the furniture in `scene.py` (that is why the furniture here is built from code).
- Missing `_manifest.ymf` makes the client crash near the house (section 2).
- Stream changes need a game restart; script and sound changes only `restart abg_safehouse`.
- Resource restart closes everything (bed, panel, door) for everyone.

## 8. Test checklist

1. **Lamp:** turns on and the bed slides.
2. **Second press:** the lamp goes off and the bed returns.
3. **Walking:** walk down the stairs and back up.
4. **Panel:** it flips down and the camera moves close.
   - A wrong code shows DENIED, then WAIT for 3 s.
   - The right code shows GRANTED, and the door opens.
5. **Door:**
   - It closes by itself after `Config.DoorOpenSeconds`.
   - It does not close while you stand in the doorway.
   - The inside button opens and closes it.
6. **Two players:** the second sees the same state, also after joining late.

# The Ninth Bend · frostcar

Blender 5.3.1, EEVEE, AgX, 3840 × 2160, 24 fps. Two twelve-second sequences share a file. The road, village, skerries, aurora and mountain ranges are invented miniature sets evoking Iceland. They do not reproduce the geometry of any stop in the route study. The car, striped paper pail, fried chicken, boats and birds are original meshes. No downloaded objects, fonts, scripts inside the file, music or product marks are used.

## Edit

| Local frames | Film seconds | Picture and sound cue |
|---|---|---|
| 1–96 | 0–4 | A moving car rounds a lamp-lit bend beneath the aurora. Put the opening title in the upper left. Distant sea, wind and rising road noise. |
| 97–192 | 4–8 | Cut down to wheel height and move along the near side until the food emblem fills the frame. Powder hiss, close tyre noise. |
| 193–288 | 8–12 | Match cut to a late-night meal on the passenger seat, then a slow push toward rising steam. Paper rustle and the passing lights. |
| 289–360 | 92–95 | The same car in the first light. Follow its side windows toward the tailgate. Return of wind and gull calls. |
| 361–576 | 95–104 | Climb above the winding road to reveal the fishing village and sunlit sea. Tail lights recede, waves and birds. |

Allow a fade behind captions in bright scenes. The main subject sits in the middle or right of the frame. No geographic labels are attached. The dark strip at the top left of the night sky is available for the opening title. The final image carries no title inside Blender.

## Background builds

Run from the repository root. Use the shared render queue for every invocation. All previews and test renders go beside the blend file, outside the final frames directory.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
A="$HOME/.cache/one-way-feast/art"
D=studio/frostcar
Q="$A/frostcar"
run_frost_blender() {
    nice -n 18 .venv/bin/python -B studio/render_queue.py blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 "$@"
}
run_frost_blender -P "$D/check_car.py"
run_frost_blender -P "$D/build.py" -- "$Q" --preview 1 103 240 576 --scale 32 --samples 6
run_frost_blender -P "$D/build.py" -- "$Q"
run_frost_blender "$Q/shot.blend" -P "$D/verify.py" -- 103 240 576
```

The last invocation checks the cold-loaded file and renders just the optional test frame numbers. Omit the double dash and numbers for checks only. The path audit uses zstd. The delivery path stored in Blender is `//frames/shot_` with four automatically appended digits. Use frames 1–288 and 289–576 at the two ranges in the edit table.

## Vehicle

Add this directory to the Blender Python search path and import `vehicle.build_car`. It returns the empty root and four tyre objects. Parent or uniformly scale the root. The model faces local +X, rests on Z = 0 and is 4.2 units long. The axles lie at X = ±1.31 and tyre radius is 0.40. Increment local Y rotation by distance divided by radius. The body carries emissive glass but no light objects. The road film adds local fixtures, lighting, contact patches and snow effects separately.

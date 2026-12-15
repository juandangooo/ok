# Grumpy Trail Duck 🦆🎄

A Jeep-ducking duck for the holidays. A rubber duck in a grumpy green costume hoodie, with a floppy Santa hat and a Jeep-style spare tire on its back. The bottom has a magnet pocket and the words **DUCK / DUCK / JEEP**.

![Grumpy Trail Duck](preview.png)

![All views](preview_views.png)

## Files (`out/`)

| File | Use it for |
|---|---|
| `grumpy_trail_duck_multicolor.3mf` | **Multi-color printers (Bambu AMS, Prusa MMU, etc.).** It's one object with 7 colored parts. Open it and assign a filament to each part. |
| `grumpy_trail_duck_single.stl` | **Single-color printers.** It's one solid piece. Print it in lime green, then paint the details. |
| `parts/*.stl` | The color parts as separate files, if your slicer prefers adding parts by hand (Add Part → load the STL). |

Size: **59 × 48 × 62 mm** (about 2.4 in tall), which is classic Jeep-duck size. Scale it in the slicer if you want: 80 % gives a mini, 120 % gives a dash buddy.

## Colors

| Part | Suggested filament |
|---|---|
| Costume, hood, tufts, wings | Lime green |
| Brows + nose | Dark green (or black) |
| Duck face + grumpy hood eyes | Yellow |
| Beak | Orange |
| Duck eyes, pupils, tire | Black |
| Hat | Red |
| Hat trim, pom-pom, wheel rim | White |

**Only 4 slots?** Load lime green, red, white and black. Set the brows and nose to black, and set the face, hood eyes and beak to white, then paint those yellow and orange.

## Print settings

- **Orientation:** flat bottom on the bed, as exported.
- **Supports:** yes, but tree/organic supports only, and only for the hat pom-pom, the hat tip and the underside of the beak. The bottom text and magnet pocket face the bed and print without supports.
- **Layer height:** 0.12–0.16 mm looks best on the face and tread.
- **Walls:** 3. **Infill:** 15 % gyroid.
- **Brim:** not needed. The base is a wide 29 × 23 mm flat oval.

## Magnet (for the hood or the dash)

The pocket fits a **10 × 3 mm neodymium disc magnet**. Glue it in with CA or epoxy. Put a small felt or rubber pad over it so it doesn't scratch the paint.

## Regenerating

The duck is generated in code (signed distance fields → marching cubes → exact boolean cuts for the bottom):

```bash
pip install numpy scipy scikit-image trimesh manifold3d matplotlib
python3 generate.py            # 0.28 mm voxels (default)
DUCK_RES=0.25 python3 generate.py   # what's in out/
```

You can tweak the magnet size (`MAGNET_D`, `MAGNET_H`) and the bottom text (`BOTTOM_LINES`) near the bottom of `generate.py`.

Original design made for personal Jeep ducking. "Jeep" is a trademark of FCA US LLC, and this duck isn't affiliated with it.

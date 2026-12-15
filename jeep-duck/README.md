# Grinch Jeep Duck 🦆🎄

A Jeep-ducking duck dressed as the Grinch. It has the Grinch's details:
- **shaggy fur** all over the costume
- the **heavy-lidded scowl** under thick, furrowed **dark-green brows**
- a **snout with a little dark nose**
- **long skinny arms** with **steepled fingers** under the chin, the classic scheming pose
- wispy hair tufts and a slouchy **Santa hat with fluffy trim and pom-pom**

For the Jeep, it adds a **spare tire on its back**, a **magnet pocket** underneath, and **DUCK / DUCK / JEEP** engraved on the bottom.

![Grinch Jeep Duck](preview.png)

![All views](preview_views.png)

## Files (`out/`)

| File | Use it for |
|---|---|
| `grinch_jeep_duck_multicolor.3mf` | **Multi-color printers (Bambu AMS, Prusa MMU, etc.).** It's one object with 7 colored parts. Open it and assign a filament to each part. |
| `grinch_jeep_duck_single.stl` | **Single-color printers.** It's one solid piece. Print it in lime green, then paint the details. |
| `parts/*.stl` | The color parts as separate files, if your slicer prefers adding parts by hand (Add Part → load the STL). |

Size: **59 × 48 × 62 mm** (about 2.4 in tall), which is classic Jeep-duck size. Scale it in the slicer if you want: 80 % gives a mini, 120 % gives a dash buddy.

## Colors

| Part | Suggested filament |
|---|---|
| Fur costume, hood, arms, fingers, eyelids, tufts | Lime green |
| Brows | Dark green (or black) |
| Duck face + Grinch eyes | Yellow |
| Beak | Orange |
| Duck eyes, Grinch pupils, Grinch nose, tire | Black |
| Hat | Red |
| Hat trim, pom-pom, wheel rim | White |

**Only 4 slots?** Load lime green, red, white and black. Set the brows to black, and set the face, hood eyes and beak to white, then paint those yellow and orange.

## Print settings

- **Orientation:** flat bottom on the bed, as exported.
- **Supports:** yes, but tree/organic supports only, and only for the hat pom-pom, the hat tip and the underside of the beak. The bottom text and magnet pocket face the bed and print without supports.
- **Layer height:** 0.12 mm brings out the fur strands best. 0.16 mm is fine for a faster print.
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

Fan art for personal Jeep ducking. Please don't sell it. The Grinch is © Dr. Seuss Enterprises, "Jeep" is a trademark of FCA US LLC, and this duck isn't affiliated with either.

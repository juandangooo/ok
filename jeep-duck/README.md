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
| Duck eyes, Grinch pupils, Grinch nose, tire and wheel | Black |
| Hat | Red |
| Hat trim, pom-pom | White |

**Only 4 slots?** Load lime green, red, white and black. Set the brows to black, and set the face, hood eyes and beak to white, then paint those yellow and orange.

## Opening it in Bambu Studio / OrcaSlicer

1. Open `grinch_jeep_duck_multicolor.3mf`. Bambu Studio shows "not from Bambu Lab, load geometry data and color data only". That's expected.
2. A color-mapping window opens with the model's 7 colors. Match each color to a filament, or let it add new filaments for them. Two colors can share one filament (for example dark green → black).
3. To add filament slots by hand, click **+** next to *Project Filaments*. To change a part's filament afterwards, open the **Objects** tab, expand *Grinch Jeep Duck* and set the filament number next to each part (they're named by color).

### Single AMS (4 colors)

A P2S with one AMS has 4 slots, so there are two ready-made 4-color files. Each of the 7 design colors is moved to the nearest available filament.

| File | Filaments | What changes |
|---|---|---|
| `grinch_jeep_duck_4color_green_red_yellow_black.3mf` (**recommended**) | lime green, red, yellow, black | Keeps the yellow rubber-duck face and the Grinch's yellow eyes. The hat trim and pom-pom become gold/yellow, and the beak is red. |
| `grinch_jeep_duck_4color_green_red_white_black.3mf` | lime green, red, white, black | Keeps the white Santa trim. The duck face and Grinch eyes become white, and the beak is red. |

In both files the brows are black. Load the 4 filaments into the AMS and match them in the color-mapping window when you open the file.

![4-color versions](preview_4color.png)

Regenerate them from `out/parts` without rebuilding the model: `python3 make_4color.py`.

## Why does it take so long? (print time)

A multi-color print spends most of its time swapping filament, not printing. Each layer that has *n* colors costs *n − 1* AMS swaps. Each swap takes over a minute and flushes filament into the prime tower. This duck has color details from the beak to the hat tip, so the 4-color files need about **450 swaps at 0.2 mm layers** (the 7-color file needs about 510). The duck itself is only about 26 g of plastic.

Ways to cut it down:
- **Print several ducks at once.** Swaps happen per layer, not per duck, so 4–6 ducks on one plate take barely longer than one. That's ideal for Jeep ducking.
- **Lower the flushing.** Click *Purging volumes* (next to Project Filaments) and set the multiplier to about 0.6–0.7. Under Others, turn on *Flush into objects' infill*.
- **Thicker layers.** At 0.24 mm the print has about 20 % fewer layers, so about 20 % fewer swaps, at the cost of some fur detail.
- **Print in one color and paint.** `grinch_jeep_duck_single.stl` has no swaps at all.

The wheel is black (a "steel wheel"), because a white rim cost about 60 more swaps.

## Print settings

- **Orientation:** flat bottom on the bed, as exported.
- **Supports:** turn them on (Bambu warns about floating regions without them). Use tree/organic supports only, and only for the hat pom-pom, the hat tip and the underside of the beak. The bottom text and magnet pocket face the bed and print without supports.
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

# Backpack buckle replacement (side-release, 25 mm and 20 mm)

A new **male + female pair** for the roll-top strap. Printing both halves means they're guaranteed to mate. You don't need to match the old female.

![latched](preview/latched.png)
![parts](preview/parts_as_printed.png)

## 1. Which size? Measure the strap
Measure the **width of the strap (the webbing)** with a ruler.
No ruler? Use a bank card: its short side is 54 mm, so a 25 mm strap is just under half of it.

| Strap width | Print |
|---|---|
| about **25 mm** (1 inch), the likely size from your photos | `buckle_25mm.3mf` |
| about **20 mm** (3/4 inch) | `buckle_20mm.3mf` |

## 2. Print (Bambu Studio)
Open the `.3mf`. The male and female are already flat on the plate.

| Setting | Use |
|---|---|
| Filament | **PETG** if you have it (tougher, flexes without cracking). **PLA** works too. |
| Process | 0.20 mm layers, **4 walls**, **100 % infill** (Strength tab) |
| Supports | none |

It takes about 25 minutes. Both parts print with no supports: the female's roof and window tops are short bridges (9 mm or less).

## 3. Thread the straps (no sewing)
Both ends are ladder-locks, the same as the original.
1. **Old buckle off:** slide the strap out through the break in the old male, and unthread the old female.
2. **Each strap into its half:**
   1. Push the strap end **up through the slot nearest the clip**.
   2. Bring it **over the ridged middle bar**.
   3. Push it **down through the outer slot**.
   4. Pull it tight.
   5. The male goes on the strap the old male was on, and the female on the other strap.
3. **Click them together:** push the male straight into the female until it clicks.
   To release, squeeze the two teeth showing in the side windows and pull apart.

## What `build_buckle.py` checks (both sizes)
- **Clean geometry:** both parts are watertight, one body each, flat on the bed, and still watertight after a float32 save and reload (what the slicer reads).
- **Printable sizes:** no feature thinner than 0.8 mm in any layer of the buckle bodies.
- **The click:**
  - with the arms flexed, the male slides all the way home;
  - with them relaxed, the teeth block the way, so they **have to snap** into the windows;
  - once latched, a pull moves it at most 0.35 mm before the teeth catch;
  - squeezed, it slides straight out;
  - the flexed arms never hit the centre prong.
- **The arms won't crack:** each click bends them to about 1.24 % strain (PLA is fine below about 1.5 %, PETG to about 3 %).
- **Strap slots:** 1 mm wider than the strap and 3.5 mm long, enough for a doubled strap about 1.5 mm thick.

Regenerate with `python3 build_buckle.py && python3 make_files.py`.

---

# Simpler option: G-hook for 1 inch strap (`ghook_1inch.3mf`)
Two solid pieces with **nothing that bends or snaps**.

![hooked](preview/ghook_hooked.png) ![cutaway](preview/ghook_cutaway.png)

- **G-hook** (blue) goes on the **top strap**. It prints **standing on its side**, so the hook's curve lies in the print layers, which is its strongest direction.
- **Catch plate** goes on the **bottom strap**. It prints **upside down**, so its raised catch bar sits on the bed and needs no supports.
- **Thread both** like the buckle: up through the slot nearest the hook or catch, over the middle bar, down through the outer slot.
- **Close it:** drop the hook into the catch plate's window, slide the tip under the bar, and pull the strap tight.
  To open, push the hook 3 mm toward the catch plate and lift.
- **Checked:**
  - under tension the hook seats on the bar within 0.35 mm;
  - when slack, the tucked tip stops it lifting off;
  - the opening path is clear;
  - in a hard 150 N yank the hook stays at about 1/5 of the plastic's strength.
- **Print settings:** PETG or PLA, 4 walls, 100 % infill, no supports. Turn on a **brim** for the G-hook, because it stands 33 mm tall on a narrow base.

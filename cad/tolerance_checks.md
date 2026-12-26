# Tolerance and clearance checks

"CAD" means read from or calculated on the 3D model. Nothing was measured on a print. Assumed print error: about ±0.2 mm on outer sizes, and holes 0.1 to 0.3 mm too small.

## Moving parts

| Gap | CAD value | Rule | Result |
|---|---|---|---|
| Propeller to camera mount, full turn | **4.96 mm** | 4 mm | passes |
| Propeller to battery deck | 6.54 mm | 4 mm | passes |
| Propeller to metal posts | 7.90 mm | 4 mm | passes |
| Propeller to battery | 13.8 mm | 4 mm | passes |
| Propeller to camera screws | about 6 to 8 mm, by hand | 4 mm | the CAD tool gave no result |
| Propeller circle to propeller circle | about 30 mm: 160 - 2 x 64.8 | 10 mm | calculated; the automatic sweep of all propellers together gave **no result** |

The first gaps were measured before the last small edits to the camera mount base and the feet. Those edits do not face the blades. Measure again if any part near a blade changes.

The arm bends an estimated 1.9 mm at full thrust and a blade also flexes. The real gap in flight is therefore smaller than 4.96 mm. Check it in tests B1 and B2.

## Overlap and movement

| Check | Result |
|---|---|
| All parts as assembled, exact shapes | no overlap |
| Camera tilted through 0 to 30° | no overlap |
| All four propellers turning together | **the tool gave no result**; see the calculated 30 mm above |

## Strength estimates

From the CAD stress tool, for a good PETG print (arm: 5 walls, 60 % infill; leg: 4 walls, 40 %). The load cases are in [`strength/`](strength).

| Load | Margin | Limit | Note |
|---|---|---|---|
| Full thrust on one arm: 15.8 N, 20 h in total, 40 °C | 4.4 | 3 | bends 1.9 mm, limit 2 mm |
| Hard landing: 200 N up through a leg into the arm | 1.7 | 1.5 | |
| Leg knocked: 120 N sideways and 120 N up on one foot | 1.7 | 1.5 | |

A poor print could break at about 0.55 to 0.66 of the two landing loads. Not covered: crashes, vibration, repeated landings, screws, and a motor mount hotter than 40 °C.

## Holes and fits

| Fit | CAD | Part | Gap | After printing |
|---|---|---|---|---|
| M3 clearance holes, all plates, arms and legs | 3.4 mm | 3.0 mm | 0.4 mm | drill to 3.4 mm if tight |
| Camera pivot, M2 | 2.3 mm | 2.0 mm | 0.3 mm | drill to 2.3 mm if tight |
| Motor holes | four on a 16 mm **circle** | 2207 drawing | | not a 16 x 16 mm square: check your motor |
| Shaft relief under the motor | 8 mm | 5 mm shaft | 1.5 mm per side | must not touch the shaft clip |
| Electronics stack | 30.5 x 30.5 mm | listing | 0.4 mm on the screws | |
| Battery tray | 78.8 x 38.8 mm | 78 x 38 mm pack | 0.4 mm per side | packs vary by several mm: measure first |
| Camera slot | 19 mm camera | assumed size | | check the real camera |
| Strap slots | 3 x 23 mm | 20 mm strap | 3 mm | |

## Thin walls (rule: 2 mm)

| Part | Thinnest | Result |
|---|---|---|
| Arm | 2.30 mm | passes |
| Leg | 2.68 mm | passes |
| Camera mount | 2.5 mm | passes |
| Battery deck | 2.09 mm | passes |
| Middle plate | 2.27 mm | passes |
| Bottom plate | **0.29 mm** | **fails**. It lies between the engraved letters of FRONT. Judged cosmetic, but it was not corrected |

## Heights in the electronics stack

| | Height, mm |
|---|---|
| Middle plate, top | 20.0 |
| Speed controller | 25.0 to 30.6 |
| Flight controller | 34.6 to 39.2 |
| End of the M3 x 40 screws | 40.0 |
| Battery strap, lowest point | 41.5 |

**There is no room for a third board in this stack.** The optional power board must go at the back, or the posts and screws must become longer.

## Print fit

All six parts are closed solids, need no supports, and fit a 220 x 220 mm bed. The largest side is 116.6 mm. CI repeats the closed-solid, single-body and size checks on every push.

## First-print check

- [ ] Print one arm and one leg first.
- [ ] Measure the arm height (14.0 mm) and two M3 holes. Accept ±0.2 mm.
- [ ] Fit a motor: all four screws start by hand and the motor turns freely.
- [ ] Slide the battery into the deck.
- [ ] Measure the smallest propeller gap by hand, with the battery unplugged.

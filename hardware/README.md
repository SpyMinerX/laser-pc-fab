# F2 laser PCB test board

A 50 × 30 mm single-sided SMD board for testing direct copper ablation with an xTool F2.
It has no vias and no drilling. Parts mount on the copper side.

- **Left:** a 555 LED blinker (about 1.5 Hz) that checks the board actually works.
- **Right:** a calibration coupon. It tells you the smallest trace and gap your settings can hold.

![preview](out/preview.png)

## Files (`out/`)

| File | Use |
|---|---|
| `laser_isolation.svg` | **Start here.** Removes only a 0.5 mm ring around every copper feature. Much faster; the leftover copper floats harmlessly. |
| `laser_full_clear.svg` | Removes all non-copper area. Slower, but cleaner and easier to solder. |
| `copper_positive.svg` | Copper drawn black, for an "invert" workflow or for reference. |
| `outline.svg` | Board outline and fiducial crosses, for framing and placement. |
| `make_pcb.py` | Generator. Edit it and rerun `python make_pcb.py` (needs `shapely` and `matplotlib`). It checks every net is connected, net-to-net clearance is at least 0.3 mm (actual minimum 0.5 mm), and every pad is on its net. |

The SVGs are sized in real millimetres (`width="50mm"`), so they import into xTool Creative Space at 1:1. Check that XCS shows 50 × 30 mm after import.
**Do not mirror.** You are looking straight down at the copper, and the parts go on that side.

## BOM

| Ref | Part | Package |
|---|---|---|
| U1 | NE555 (or TLC555/LMC555 for 3.3 V) | SOIC-8 |
| R1 | 1 kΩ | 1206 |
| R2 | 47 kΩ | 1206 |
| R3 | 330 Ω | 1206 |
| C1 | 10 µF ceramic | 1206 |
| C3 | 100 nF | 1206 |
| D1 | LED, any colour | 1206. **Cathode on the bottom pad**, the one toward the GND trace. |
| J1 | 2 wires / battery leads | Pads marked `GND` and `+V` |

Supply 5 V (4.5–9 V works; at 9 V use about 680 Ω for R3). Pin 5 (CTRL) is intentionally left unconnected.
Blink rate f ≈ 1.44 / ((R1 + 2·R2)·C1). Change R2 or C1 to change it.

## Coupon: what to read off it

- **Top row, trace width (left → right):** 0.6, 0.4, 0.3, 0.2, 0.15, 0.1 mm. The thinnest line that survives unbroken is your minimum trace.
- **Middle row, gap between bar pairs (left → right):** 0.6, 0.4, 0.3, 0.2, 0.15, 0.1 mm. Use a multimeter: the smallest gap with no continuity is your minimum clearance.
- **Bottom row, pad arrays:** 0.65 mm pitch (TSSOP) and 0.5 mm pitch (QFN/QFP). Check whether the pads are separated cleanly.
- **Fiducials:** three dots in the corners. If you move the board between passes, re-align on them.

The circuit itself uses at least 0.4 mm traces and 0.5 mm gaps, so it should work even if the coupon shows your limits are coarser.

## Process

1. **Blank:** single-sided FR4 or FR1, 35 µm (1 oz) copper, cut a bit larger than 50 × 30 mm. Scrub it with a scouring pad and wipe with IPA. Fingerprints and oxide cause uneven ablation.
2. **Fixture:** tape or clamp the blank flat. Focus on the copper surface.
3. **Material test first:** on a scrap of the same board, run XCS's material-test grid (power × speed, with a fill line interval of about 0.01–0.03 mm and several passes). Pick the gentlest setting that leaves bare, matte substrate with no copper sheen. Burning too deep chars FR4 and can make it slightly conductive. Copper reflects the laser strongly, so expect to need several passes, not one.
4. **Engrave** `laser_isolation.svg` as a *fill* job. Cross-hatching (alternating 0°/90° passes) gives cleaner edges. Don't move the board until you've inspected it.
5. **Inspect:** under a loupe, look for copper whiskers in the gaps, especially between the SOIC-8 pads. Beep every adjacent net pair with a multimeter: VCC–GND, pin 1–2, and so on. Run another pass if needed.
6. **Clean:** IPA and a soft brush to remove soot, then a light scuff. Optional: tin the pads, or coat with solder mask or lacquer after assembly.
7. **Cut out:** score along the outline and snap it, or use a fine saw. Cutting FR4 with a fiber laser is slow, chars the edge and gives off nasty fumes.

⚠ **Fumes:** ablating copper-clad FR4 (brominated epoxy and glass) or FR1 (phenolic) produces toxic smoke. Run it only with the F2's exhaust or a filter connected and the enclosure closed.

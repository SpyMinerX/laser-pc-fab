# KiCad → laser files

`tools/kicad2laser.py` turns a KiCad board into the same kind of laser files as the test board.
It also accepts a plain Gerber file, so boards from other EDA tools work too.

## Setup (once)

```powershell
pip install -r requirements.txt
```

You need KiCad 8 or newer. The tool finds `kicad-cli` on its own: on PATH, in `C:\Program Files\KiCad\*`, or in the usual macOS and Linux locations. You can also pass `--kicad-cli PATH`.

## Use

```powershell
# SMD board with parts on the top copper (the normal case for this project)
python tools\kicad2laser.py path\to\board.kicad_pcb

# classic single-sided THT board, copper on the bottom (mirrored automatically)
python tools\kicad2laser.py path\to\board.kicad_pcb --layer B.Cu

# Gerber from any EDA tool
python tools\kicad2laser.py copper.gbr --outline edge_cuts.gbr --drill holes.drl
```

Output goes to `laser_out\` next to the board. Change it with `-o folder`.

| File | Use in XCS |
|---|---|
| `*-isolation.svg` | **Default.** Laser fill removes a ring (`--iso`, 0.5 mm) around all copper |
| `*-full_clear.svg` | Laser fill removes all copper that isn't part of the circuit |
| `*-copper.svg` | Copper drawn black, for reference or an invert workflow |
| `*-outline.svg` | Board edge as a red line, to frame or score along |
| `*-preview.png` | Visual check. Red circles mark gaps narrower than `--min-gap` |

All SVGs are 1:1 in millimetres with the origin at the board's top-left corner.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--layer F.Cu / B.Cu` | `F.Cu` | Copper layer to export. `B.Cu` is mirrored so you can laser it copper-side up |
| `--iso MM` | `0.5` | Isolation ring width. A smaller ring means a faster job |
| `--min-gap MM` | `0.2` | Warn about copper gaps below this. Set it to the **proven min gap** from your coupon tests |
| `--drill-mark MM` | `0.4` | Small copper-free dot at each drill hole, to centre the drill bit. `0` turns them off |
| `--mirror` | off | Force mirroring for Gerber input |
| `-o DIR` | `laser_out` | Output folder |

## Designing in KiCad for the laser

Set these in **Board Setup → Design Rules** before routing, based on your coupon results:

- **Min clearance:** your proven min gap plus a margin. Start with **0.3 mm**.
- **Min track width:** **0.3–0.4 mm**. Thin traces lift off when the laser heats them.
- **Single layer:** route everything on F.Cu. When something has to cross, use a 0 Ω 1206 resistor as a jumper (a trace can pass between its pads).
- **Pads:** use the *HandSolder* footprint variants (larger pads).
- **Zones:** a GND pour is fine. Isolation mode only cuts around it, which saves laser time.
- **Edge.Cuts:** draw a closed outline, or the tool uses the copper bounds plus `--margin`.

Silkscreen, solder mask and text on non-copper layers are ignored. Only the copper layer is lasered.

## How it works

1. `kicad-cli pcb export gerbers --disable-aperture-macros` exports the copper layer and
   Edge.Cuts, and `kicad-cli pcb export drill` exports the holes.
2. A small Gerber parser turns pads, tracks, arcs and zones (including clear polarity) into exact polygons with shapely.
3. The isolation area is `copper grown by --iso, minus copper, clipped to the board`.
4. The tool writes the SVGs as filled `evenodd` paths, so the holes survive import.

If your own Gerbers use aperture macros (KiCad's default), the tool stops and tells you to re-export
with **Disable aperture macros** ticked. The `.kicad_pcb` input handles this for you.

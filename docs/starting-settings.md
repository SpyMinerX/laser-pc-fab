# Starting settings: FR4, 35 µm copper

> **These are starting points for a test grid, not proven settings.** xTool doesn't publish
> copper-clad PCB settings. Your blanks, focus and machine will shift the numbers. Run the grid,
> pick the best cell, and record it in `experiments/`.

> **This project uses the F2 Ultra (dual-laser).** Go straight to the
> [F2 Ultra grid](#xtool-f2-ultra-60-w-mopa-test-grid). The 5 W F2 section is kept for anyone else
> using this repo.

## First, which F2 do you have?

| Model | Infrared laser | What it means for PCBs |
|---|---|---|
| **xTool F2** | 1064 nm, **5 W** average power (xTool FAQ) | It works, but it's **slow**. Expect many passes. Start with the coupon, not the full board. |
| **xTool F2 Ultra** | **60 W MOPA** fiber, adjustable frequency and pulse width | Plenty of power. The risk is burning the FR4, not leaving copper behind. |

Check this in XCS's device info or on the label on the machine.
Always use the **infrared (1064 nm)** source for copper ablation, not the blue diode.

## Fixed settings for both

| Setting | Value | Why |
|---|---|---|
| Mode | Fill / engrave (vector fill of the SVG) | The SVG black areas are what gets removed |
| Line interval | **0.03 mm** (≈ 333 lines/cm) to start | Close to the IR spot size; try 0.02 mm next |
| Cross-hatch | **On** (alternate 0° / 90°, or bidirectional + 90° pass) | Clears the ridges between scan lines |
| Focus | On the copper surface (auto-measure) | Measure again for every new blank |
| Air assist / exhaust | Exhaust **on**, lid closed | FR4 fumes are toxic |

## xTool F2 (5 W IR): test grid

Fix **power = 100 %**. Vary speed and passes. Use 5 × 5 mm cells.

| Passes ↓ / Speed → | 100 mm/s | 200 mm/s | 400 mm/s | 800 mm/s |
|---|---|---|---|---|
| 10 | | | | |
| 20 | | | | |
| 40 | | | | |
| 80 | | | | |

**Best first guess: 100 %, 200 mm/s, 0.03 mm interval, 20–40 passes, cross-hatch.**

- If even 80 passes at 100 mm/s leaves copper, the 5 W source probably can't do a full-area clear
  in reasonable time. Use `laser_isolation.svg` with a thinner ring. Edit `ISO = 0.3` in
  `hardware/make_pcb.py` and rerun it.
- If it's just as slow at 0.02 mm interval, keep 0.03 mm.

## xTool F2 Ultra (60 W MOPA): test grid

Fix **passes = 10**, **frequency = 40 kHz**, **pulse width = 200 ns**. Vary power and speed.

| Power ↓ / Speed → | 500 mm/s | 1000 mm/s | 1500 mm/s | 2000 mm/s |
|---|---|---|---|---|
| 30 % | | | | |
| 50 % | | | | |
| 70 % | | | | |
| 90 % | | | | |

**Best first guess: 70 %, 1000 mm/s, 40 kHz, 200 ns, 0.03 mm interval, 10 passes, cross-hatch.**

Then, at the best cell:
- **Passes:** 5 / 10 / 20. Use the lowest count that leaves no copper.
- **Frequency:** 30 / 40 / 60 kHz. Lower frequency gives more energy per pulse and cuts copper
  harder, but heats more.
- **Pulse width:** 100 / 200 / 350 ns.
- **Cleanup pass:** after clearing, try one last pass at low power (about 20 %) and fast speed
  (about 2000 mm/s) to burn off leftover flakes without charring the board.

## Reading the result

| What you see | Meaning | Change |
|---|---|---|
| Shiny copper, barely marked | Too little energy | More passes / slower / more power |
| Dull, brown, patchy copper | Getting there (oxidised, not removed) | More passes |
| Matte light-yellow or green glass weave, no copper sheen | ✅ **Target** | Note it down |
| Black / brown char, pitted weave | Too much: FR4 epoxy burning | Fewer passes / faster / less power |
| Copper lifting at the edges of traces | Heat delamination | Faster speed, more passes at lower power |

**While it runs:** sparks that look blue or green usually mean the laser is still hitting copper.
Sparks that turn orange mean it has reached the fiberglass.
Stop adding passes once a cell runs orange.

**Before you trust a cell:** put the multimeter in continuity mode across the cleared area. Any beep means a thin copper film is
still there, even if it looks clean.

## After the grid

Write the winning settings into the **Current best settings** table in
[experiments/README.md](../experiments/README.md). Then go to Phase 2 (the coupon) in the
[experiment guide](experiment-guide.md).

## Sources

- [xTool F2 FAQ](https://support.xtool.com/article/2818): F2 has a 5 W 1064 nm IR source and a 15 W blue diode
- [Processing Parameters for xTool F2](https://support.xtool.com/article/2672): parameter definitions and lines/cm
- [Processing Parameters for xTool F2 Ultra (Dual-Laser)](https://support.xtool.com/article/2197): 60 W MOPA, what frequency and pulse width do
- [Making circuit boards with an xTool](https://gearsofresistance.substack.com/p/making-circuit-boards-with-a-xtool): spark colour as an end-point check

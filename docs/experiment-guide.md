# Experiment guide: from blank copper to a working board

Work through these phases in order. Each phase is one or more experiments in `experiments/`.
Write a report even when a run fails. Failed runs are where most of the learning comes from.

Change **one variable at a time**, and record everything. When a result surprises you, it's
usually because of something you didn't write down: focus, board cleanliness, or a moved fixture.

---

## Phase 0: Setup and baseline

**Goal:** know your material and have a repeatable fixture.

1. Buy or collect blanks: single-sided **FR4 or FR1, 35 µm (1 oz) copper**. Note the supplier and
   copper thickness in every report.
2. Build a fixture, for example a scrap-wood or 3D-printed corner stop, so a blank always sits in the same spot.
3. Clean procedure (always the same): scouring pad → IPA wipe → don't touch the copper.
4. Measure the blank: size, and thickness with calipers if you have them.
5. Photograph the clean blank. That's your "before" picture.

**Report:** `001-setup-baseline`: material, fixture photo, cleaning method.

**Safety:** FR4 and FR1 fumes are toxic. Always run the exhaust with the enclosure closed.

---

## Phase 1: Material test grid (finding ablation settings)

**Goal:** find the gentlest settings that remove copper completely without burning the substrate.

👉 Start from the grids in [starting-settings.md](starting-settings.md). They're separate for the F2 (5 W IR) and the F2 Ultra (60 W MOPA).

1. In xTool Creative Space (XCS), use the **material test** feature on a scrap blank, with fill or engrave mode.
   - Grid over **power × speed**. Keep the line interval fixed at first (for example 0.02 mm).
   - Number of passes: start with several. Copper reflects strongly.
2. Focus on the copper surface, using the auto-focus or the measured height.
3. Run it. Photograph it under good light, and with a loupe or phone macro.
4. Rate each cell:
   - **0** copper untouched / shiny
   - **1** partially removed (dull, patchy)
   - **2** fully removed, clean substrate ✅
   - **3** removed but substrate charred or burnt too deep ❌
5. Repeat with **line interval** as the variable (0.01 / 0.02 / 0.03 mm) at the best power and speed.
6. Repeat with **number of passes**, and with **cross-hatching** (alternating 0°/90°) on or off.

**Write down the "best cell":** power, speed, frequency (if adjustable), line interval, passes, hatch.

**Report:** one per grid, for example `002-grid-power-speed`, `003-grid-interval`.

---

## Phase 2: Coupon only (resolution)

**Goal:** learn the smallest trace and gap you can hold with the Phase 1 settings.

1. In XCS, import `hardware/out/laser_isolation.svg`. Check that the size is **50 × 30 mm** after import.
2. Optional: crop to just the right-hand coupon area to save time and copper.
3. Engrave with your best settings.
4. Measure:
   - **Trace row** (0.6 / 0.4 / 0.3 / 0.2 / 0.15 / 0.1 mm): which survive unbroken? Check continuity end to end.
   - **Gap row** (same values): which pairs read **open** (no continuity)?
   - **Pad rows** (0.65 / 0.5 mm pitch): any shorts between neighbours?
   - If you have calipers or a microscope, measure the actual trace widths. Lasers usually make traces narrower than designed.
5. Photograph it at macro range, with a ruler or coin in frame for scale.

**Result to record:** minimum reliable trace, minimum reliable gap, and the measured width error (designed vs real).

**Report:** `004-coupon-run1`, and repeat after any settings change.

---

## Phase 3: Full test board

**Goal:** a complete, electrically correct board.

1. Engrave the full `laser_isolation.svg` (or `laser_full_clear.svg` to compare).
2. **Don't move the board** until you've inspected it. If it needs another pass, run it in place.
3. Electrical check before soldering. Beep every pair with a multimeter:
   - VCC ↔ GND must be **open**
   - each SOIC-8 pin ↔ its neighbours must be **open**, except pins 2 and 6, which are the same net
   - each net end to end must be **closed**: J1 GND → D1 cathode, J1 VCC → U1 pin 8 and pin 4
4. Cut out the board (score and snap, or saw). Clean it with IPA.
5. Photograph the bare board from the front, plus macros of the SOIC-8 area.

**Report:** `005-full-board-run1`.

---

## Phase 4: Assembly and function

**Goal:** the LED blinks.

1. Solder in this order: U1 → resistors and capacitors → D1 (cathode on the bottom pad, toward GND) → power wires.
2. Before powering up, measure VCC ↔ GND resistance again. It should not be a short.
3. Power it from 5 V, current-limited if you have a bench supply.
4. Record: does it blink? Blink rate (count over 10 s)? Supply current?
5. Take photos and a short video or GIF of it blinking.

**Report:** `006-assembly`.

---

## Phase 5: Iterate

Use the experiments so far to change the design or the process. Ideas:

- Shrink the design rules in `hardware/make_pcb.py` to what Phase 2 proved, then try a denser board.
- Compare isolation mode with full clear: time, solderability and looks.
- Try a solder-mask substitute (UV mask, lacquer) or tinning.
- Try the 0.65 / 0.5 mm pitch parts for real, such as a TSSOP chip.
- Re-test with a different board supplier or copper thickness.

---

## Photo tips

- Use the same lighting every time. Diffuse light at a low angle shows copper vs substrate best.
- Always include scale: a ruler, calipers or a coin.
- Name files descriptively: `03-coupon-gaps-macro.jpg`, not `IMG_4471.jpg`.
- Shrink photos before committing (about 1600 px wide is plenty) to keep the repo small.

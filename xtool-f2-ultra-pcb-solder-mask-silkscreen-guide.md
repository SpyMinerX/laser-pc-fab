# DIY PCB Fabrication Guide: xTool F2 Ultra & White Toner Silkscreen

This guide summarizes the complete, low-cost workflow for fabricating custom PCBs—including copper ablation, spray-paint solder mask laser stripping, and white-toner silkscreen transfer—using an **xTool F2 Ultra** (60 W MOPA fiber + 40 W blue diode), **LightBurn**, and a **white toner printer**.

---

## 1. Complete End-to-End Workflow Overview

1. **Set Up a Fixed Corner Jig:** Tape or clamp a scrap wood/acrylic L-bracket onto the F2 Ultra workbed and engrave a crisp 90° alignment corner using **Absolute Coords** in LightBurn. Do not move this jig between steps.
2. **Ablate Copper Traces (60 W MOPA Fiber):** Place your blank copper-clad board (FR1 recommended for cleaner cutting and less fiberglass dust, or FR4) into the corner jig and run the inverted copper isolation/clearance layer.
3. **Apply Solder Mask Paint:** Remove the board, clean it with 99% isopropyl alcohol (IPA), and spray 1–2 thin, even mist coats of matte dark or high-temperature paint. Let it dry completely.
4. **Open Solder Pads (40 W Blue Diode or 60 W MOPA):** Drop the painted board back into the exact same corner jig and run the solder mask pad-opening layer to vaporize the paint off the copper pads.
5. **Clean & Inspect:** Gently wipe away any paint ash or soot on the exposed copper pads with IPA so solder wets reliably.
6. **Apply White Toner Silkscreen:** Print your mirrored silkscreen onto hard-surface 1-step transfer paper using a white toner printer, align it over the cured paint, and heat-press it onto the board.
7. **Cut Board Outline (Optional):** Return the board to the corner jig and use the 60 W MOPA fiber laser to cut the PCB perimeter.

---

## 2. xTool F2 Ultra Starting Laser Settings (LightBurn 2.2+)

> **Important:** Because the F2 Ultra features a **60 W MOPA fiber laser** and a **40 W blue diode laser**, start conservatively on a scrap piece of copper-clad board to dial in your exact copper thickness (0.5 oz vs. 1 oz) and paint thickness.

| Layer / Task | Laser Source | Speed | Power | MOPA Pulse / Freq / Interval | Passes & Process Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Copper Removal** *(1 oz / 35 µm copper)* | **60 W MOPA Fiber** | 3,000–4,500 mm/s | 55–70% | **Pulse:** 60–100 ns<br>**Freq:** 80–120 kHz<br>**Interval:** 0.025 mm | **3–5 passes.** Use alternating cross-hatch angles (0°/90° or 45°/135°) to prevent heat warping. Short pulse width vaporizes copper cleanly with minimal heat into the substrate. |
| **2. Copper Cleanup Pass** *(polishes traces & gaps)* | **60 W MOPA Fiber** | 4,500–6,000 mm/s | 25–35% | **Pulse:** 20–40 ns<br>**Freq:** 150–200 kHz<br>**Interval:** 0.025 mm | **1 pass.** Removes dark carbon/oxide residue so traces do not short. |
| **3. Paint Removal — Pads** *(Primary Option)* | **40 W Blue Diode** | 2,500–3,500 mm/s | 8–15% | **Interval:** 0.03 mm | **1 pass.** The 455 nm diode absorbs into dark paint and reflects off bare copper. Keep power low to avoid overheating pads. |
| **3b. Paint Removal — Pads** *(Alternative Option)* | **60 W MOPA Fiber** | 4,000–5,000 mm/s | 12–18% | **Pulse:** 4–20 ns<br>**Freq:** 150–200 kHz<br>**Interval:** 0.03 mm | **1 pass.** Ultra-short MOPA pulses vaporize paint immediately and reflect off bare copper underneath. |
| **4. PCB Board Outline Cut** *(Optional)* | **60 W MOPA Fiber** | 1,000–1,500 mm/s | 85–95% | **Pulse:** 200 ns<br>**Freq:** 40–60 kHz | **15–25 passes.** Cuts through FR1 or FR4 boards. Requires strong fume extraction. |

### Software Notes: LightBurn vs. xTool Studio
* **LightBurn (v2.2.0+):** Best for multi-layer SVG/DXF Gerber workflows, cross-hatching, flood-fill control, and assigning both the IR MOPA and Blue Diode sources to separate color layers within one project. Use **Absolute Coords** with a physical corner jig rather than camera alignment.
* **xTool Studio:** Useful if you want native dual 48 MP camera preview (~0.2 mm accuracy), though a physical corner jig (~0.02–0.05 mm repeatability) is recommended for fine-pitch SMD pads.

---

## 3. Solder Mask Material Options

| Material Option | Cost | Application & Patterning | Heat Resistance | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **High-Temp Engine Enamel / Caliper Spray Paint** *(Recommended)* | ~€5–€10 per can | Spray 1–2 thin matte dark coats; ablate pads with F2 Ultra | High (300 °C–650 °C rated) | Durable, soldering-iron-resistant mask with zero chemicals |
| **Matte Black / Dark Green Acrylic Spray Paint** | ~€3–€5 per can | Spray thin matte coat; ablate pads with F2 Ultra | Low–Moderate | Ultra-cheap prototypes; absorbs 1064 nm & 455 nm beams cleanly |
| **UV-Curable Solder Mask Ink** | ~€5–€10 per syringe | Spread under transparency film + glass plate; cure with 365–405 nm UV lamp; wipe uncured pads with IPA/acetone | High (thermoset epoxy) | Fine-pitch SMD boards requiring maximum chemical/heat durability |
| **Dry-Film Photosensitive Solder Mask** | ~€5–€12 per roll | Laminate onto PCB; expose under UV lamp through pad transparency; develop in sodium carbonate | High | Bubble-free, uniform mask thickness |
| **Cheap Nitrocellulose Nail Polish** | ~€1–€2 per bottle | Brush over traces manually or ablate pads | Low | Quick spot-masking on small boards |
| **Rosin Flux + 99% IPA** | ~€2–€4 | Dissolve crushed pine rosin in IPA and brush on | Melts during soldering | Preventing copper oxidation + built-in soldering flux |

### Paint Selection Tips for Laser Ablation
* **Choose matte, dark colors** (matte black, dark green, dark blue). Avoid glossy white or metallic paints, which reflect laser energy or leave conductive metallic flakes behind.
* **Keep coats thin.** Thick paint requires multiple laser passes, which increases heat buildup and can char pad edges or lift copper traces.

---

## 4. Silkscreen Options for White Toner Printers

| Transfer Media | Application Method | Pros for PCBs | Cons for PCBs |
| :--- | :--- | :--- | :--- |
| **Hard-Surface 1-Step Transfer Paper** *(e.g., FOREVER Multi-Trans, Ghost Multitrans)* — **Recommended** | Print mirrored in white; press at ~140 °C with a heat press or firm iron; peel backing | Transfers pure toner only with zero background film or glue halo; handles soldering heat well | Requires firm, even pressure and a fully cured/dry paint layer |
| **Clear Laser Waterslide Decal Foil** *(e.g., Ghost DECAL Foil)* | Print right-reading (unmirrored) in white; soak in water; slide film onto PCB | Zero heat required; easy to slide into exact alignment | Leaves a thin clear carrier film that can melt if touched directly by a soldering iron |
| **Yellow PCB Toner Transfer Paper** | Print mirrored in white; iron onto cured mask; peel once cool | Very inexpensive and widely available | Less consistent release on painted surfaces compared to Multi-Trans |

### Silkscreen Application Tips
* **Watch press temperature on spray paint:** If transferring onto standard acrylic spray paint rather than high-temp enamel or cured UV ink, keep your press/iron temperature lower (~110–120 °C) and use a sheet of parchment/silicone paper so the paint does not stick to the transfer sheet.
* **Clip silkscreen away from pads:** Ensure no white toner overlaps onto exposed copper pads, as melted toner prevents solder from wetting.

---

## 5. Safety & Ventilation Checklist
* **Fume Extraction:** Vaporizing spray paint, copper, and FR4 fiberglass generates hazardous VOCs and fine particulates. Run dedicated exhaust/fume extraction directly at the enclosure.
* **Eye & Enclosure Safety:** Always keep the F2 Ultra protective shield closed during operation—both the 40 W 455 nm blue diode and 60 W 1064 nm MOPA beam reflect strongly off bare copper once paint is removed.

"""
F2 laser PCB test board generator.

Single-sided, SMD-only, no vias, no drilling.
  * Left: 555 LED blinker (NE555 SOIC-8, 1206 passives, 1206 LED)
  * Right: calibration coupon (trace widths, gaps, 0.65 / 0.5 mm pitch pads)

All units mm, origin top-left, y down (same as SVG). The copper is seen from
above with the parts on the copper side, so nothing is mirrored.

Footprint dimensions follow the KiCad standard library:
  SOIC-8_3.9x4.9mm_P1.27mm            pads 1.95 x 0.60 @ x = +/-2.475, pitch 1.27
  R_1206_3216Metric_Pad1.30x1.75mm_HandSolder  pads 1.30 x 1.75 @ +/-1.55
  (C_1206 / LED_1206 hand-solder variants use the same pad geometry)

Outputs (next to this script, in ./out):
  laser_isolation.svg   ablate only an isolation ring around copper (fast)
  laser_full_clear.svg  ablate all non-copper area (slow, cleanest)
  copper_positive.svg   copper as black (for reference / inverted workflows)
  outline.svg           board outline + fiducials (alignment / scoring guide)
  preview.png           rendered preview
"""
import os
from collections import defaultdict

from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from shapely import affinity

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

BOARD_W, BOARD_H = 50.0, 30.0
ISO = 0.5            # isolation ring width for laser_isolation.svg
CLEARANCE = 0.3      # minimum net-to-net gap in the circuit part
COUPON_MARGIN = 0.5  # circuit vs coupon / text / fiducials
SIG = 0.5            # signal trace width
PWR = 0.8            # power trace width

board = box(0, 0, BOARD_W, BOARD_H)

nets = defaultdict(list)      # circuit nets, must be connected + clear
pads = []                     # (ref, net, geometry) for checks
extras = defaultdict(list)    # coupon / text / fiducials, each key independent


def rect(cx, cy, w, h):
    return box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def pad(ref, net, cx, cy, w, h):
    g = rect(cx, cy, w, h)
    nets[net].append(g)
    pads.append((ref, net, g))


def trace(net, pts, w=SIG):
    nets[net].append(LineString(pts).buffer(w / 2, cap_style="round", join_style="round"))


# ---------------------------------------------------------------- footprints
def soic8(ref, cx, cy, netmap):
    """netmap: pin -> net. Pin 1 top-left, 1..4 down the left, 5..8 up the right."""
    for i in range(4):
        y = cy - 1.905 + i * 1.27
        pad(f"{ref}.{i + 1}", netmap[i + 1], cx - 2.475, y, 1.95, 0.6)
        pad(f"{ref}.{8 - i}", netmap[8 - i], cx + 2.475, y, 1.95, 0.6)


def p1206(ref, cx, cy, net_a, net_b, vertical=False):
    """net_a = left (or top) pad, net_b = right (or bottom) pad."""
    if vertical:
        pad(f"{ref}.a", net_a, cx, cy - 1.55, 1.75, 1.30)
        pad(f"{ref}.b", net_b, cx, cy + 1.55, 1.75, 1.30)
    else:
        pad(f"{ref}.a", net_a, cx - 1.55, cy, 1.30, 1.75)
        pad(f"{ref}.b", net_b, cx + 1.55, cy, 1.30, 1.75)


# ---------------------------------------------------------------- circuit
# NE555: 1 GND, 2 TRIG, 3 OUT, 4 RESET, 5 CTRL (n.c.), 6 THR, 7 DIS, 8 VCC
soic8("U1", 14.0, 15.0, {1: "GND", 2: "THR", 3: "OUT", 4: "VCC",
                         5: "CTRL", 6: "THR", 7: "DIS", 8: "VCC"})
p1206("C3", 13.0, 8.0, "GND", "VCC")                   # 100 nF decoupling
p1206("R1", 22.5, 12.6, "VCC", "DIS", vertical=True)   # 1k
p1206("R2", 19.8, 15.9, "DIS", "THR", vertical=True)   # 47k
p1206("C1", 6.3, 14.365, "GND", "THR")                 # 10 uF timing
p1206("R3", 7.0, 19.0, "LEDA", "OUT")                  # 330R
p1206("D1", 5.45, 22.6, "LEDA", "GND", vertical=True)  # LED: anode top, cathode bottom
pad("J1.GND", "GND", 6.0, 4.0, 3.0, 3.5)               # power wire pads
pad("J1.VCC", "VCC", 16.5, 4.0, 3.0, 3.5)

# GND
trace("GND", [(6.0, 4.0), (3.5, 4.0), (3.5, 24.15), (5.45, 24.15)], PWR)
trace("GND", [(3.5, 8.0), (11.5, 8.0), (11.5, 13.095)], PWR)  # C3 + U1.1
trace("GND", [(3.5, 14.365), (4.75, 14.365)], PWR)             # C1
# VCC: J1 -> U1.8, C3, R1, then around the right/bottom to RESET (U1.4)
trace("VCC", [(16.5, 4.0), (16.5, 13.095)], PWR)
trace("VCC", [(14.55, 8.0), (16.5, 8.0)], PWR)
trace("VCC", [(16.5, 11.0), (25.5, 11.0), (25.5, 21.5), (11.5, 21.5), (11.5, 17.0)], PWR)
# TRIG/THR: U1.2 under the chip to U1.6, to C1 and R2
trace("THR", [(11.525, 14.365), (12.8, 14.365), (15.2, 15.635), (16.475, 15.635)], 0.4)
trace("THR", [(11.525, 14.365), (7.85, 14.365)])
trace("THR", [(16.475, 15.635), (18.2, 15.635), (18.2, 17.45), (19.8, 17.45)])
# DIS: U1.7 -> R2 top, R1 bottom
trace("DIS", [(16.475, 14.365), (22.5, 14.365)])
# OUT: U1.3 -> R3
trace("OUT", [(11.525, 15.635), (9.6, 15.635), (9.6, 19.0), (8.55, 19.0)])
# LED anode
trace("LEDA", [(5.45, 19.0), (5.45, 21.05)])

# ---------------------------------------------------------------- text
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

FONT = FontProperties(family="DejaVu Sans", weight="bold")


def text(key, s, x, y, h):
    """Copper text, (x, y) = left baseline, h = font size (mm)."""
    tp = TextPath((0, 0), s, size=h, prop=FONT)
    geom = Polygon()
    for ring in tp.to_polygons():
        if len(ring) >= 3:
            geom = geom.symmetric_difference(Polygon(ring).buffer(0))
    geom = affinity.scale(geom, 1, -1, origin=(0, 0))
    extras[key].append(affinity.translate(geom, x, y))


text("txt_v", "+V", 19.2, 4.8, 2.0)
text("txt_g", "GND", 8.8, 4.8, 1.8)
text("txt_title", "F2 PCB TEST", 31.0, 27.6, 2.4)

# ---------------------------------------------------------------- coupon
WIDTHS = [0.6, 0.4, 0.3, 0.2, 0.15, 0.1]
for i, w in enumerate(WIDTHS):            # row 1: trace width ladder
    x = 32.0 + 2.8 * i
    extras[f"w{i}"].append(LineString([(x, 2.5), (x, 9.5)]).buffer(w / 2, cap_style="flat"))

GAPS = [0.6, 0.4, 0.3, 0.2, 0.15, 0.1]
for i, g in enumerate(GAPS):              # row 2: gap ladder, 0.8 mm bars
    x0 = 31.2 + 3.0 * i
    extras[f"g{i}a"].append(box(x0, 11.5, x0 + 0.8, 18.5))
    extras[f"g{i}b"].append(box(x0 + 0.8 + g, 11.5, x0 + 1.6 + g, 18.5))

for i in range(10):                       # row 3a: 0.65 mm pitch (TSSOP)
    extras[f"p65_{i}"].append(rect(31.5 + 0.65 * i, 21.5, 0.35, 1.5))
for i in range(10):                       # row 3b: 0.5 mm pitch (QFN/QFP)
    extras[f"p50_{i}"].append(rect(40.5 + 0.5 * i, 21.5, 0.25, 1.4))

# fiducials (alignment check if you move the board between passes)
for k, (fx, fy) in enumerate([(1.5, 1.5), (48.5, 28.5), (1.5, 28.5)]):
    extras[f"fid{k}"].append(Point(fx, fy).buffer(0.5, 64))

# ---------------------------------------------------------------- merge
net_geo = {n: unary_union(g) for n, g in nets.items()}
extra_geo = {k: unary_union(g) for k, g in extras.items()}
copper = unary_union(list(net_geo.values()) + list(extra_geo.values()))

# ---------------------------------------------------------------- checks
problems = []
for n, g in net_geo.items():
    parts = 1 if g.geom_type == "Polygon" else len(g.geoms)
    if parts != 1:
        problems.append(f"net {n} is split into {parts} islands")
    if not board.buffer(-0.5).contains(g):
        problems.append(f"net {n} is within 0.5 mm of the board edge")
names = list(net_geo)
min_gap = 99
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        d = net_geo[names[i]].distance(net_geo[names[j]])
        min_gap = min(min_gap, d)
        if d < CLEARANCE:
            problems.append(f"{names[i]} <-> {names[j]} only {d:.3f} mm apart")
circuit = unary_union(list(net_geo.values()))
for k, g in extra_geo.items():
    d = circuit.distance(g)
    if d < COUPON_MARGIN:
        problems.append(f"{k} only {d:.3f} mm from circuit copper")
    if not board.contains(g):
        problems.append(f"{k} leaves the board")
for ref, net, g in pads:
    if not net_geo[net].buffer(1e-6).contains(g):
        problems.append(f"pad {ref} not inside net {net}")

print(f"nets: {len(net_geo)}, min net-to-net gap: {min_gap:.3f} mm")
if problems:
    print("PROBLEMS:\n  " + "\n  ".join(problems))
    raise SystemExit(1)
print("checks OK: every net is one island, clearances >= "
      f"{CLEARANCE} mm, every pad sits on its net")

# ---------------------------------------------------------------- layers
isolation = copper.buffer(ISO, join_style="round").difference(copper).intersection(board)
full_clear = board.difference(copper)


def svg_path(geom):
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    d = []
    for p in polys:
        if p.is_empty:
            continue
        for ring in [p.exterior, *p.interiors]:
            pts = list(ring.coords)
            d.append("M" + " L".join(f"{x:.4f},{y:.4f}" for x, y in pts[:-1]) + " Z")
    return " ".join(d)


def write_svg(name, body):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{BOARD_W}mm" '
                f'height="{BOARD_H}mm" viewBox="0 0 {BOARD_W} {BOARD_H}">\n{body}\n</svg>\n')


def filled(geom):
    return f'<path fill="#000" fill-rule="evenodd" stroke="none" d="{svg_path(geom)}"/>'


# a hairline corner frame keeps the import aligned 1:1 with the board in XCS
frame = (f'<rect x="0" y="0" width="{BOARD_W}" height="{BOARD_H}" fill="none" '
         f'stroke="#ff0000" stroke-width="0.02"/>')
write_svg("laser_isolation.svg", filled(isolation))
write_svg("laser_full_clear.svg", filled(full_clear))
write_svg("copper_positive.svg", filled(copper))
fids = "".join(
    f'<path d="M{x - 1},{y} H{x + 1} M{x},{y - 1} V{y + 1}" stroke="#ff0000" stroke-width="0.05"/>'
    for x, y in [(1.5, 1.5), (48.5, 28.5), (1.5, 28.5)])
write_svg("outline.svg", frame + fids)

# ---------------------------------------------------------------- preview
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath


def patch(geom, **kw):
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    verts, codes = [], []
    for p in polys:
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.coords)
            verts += c
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
    return PathPatch(MPath(verts, codes), **kw)


fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
for ax, title in zip(axes, ["Finished board (copper = orange)",
                            "laser_isolation.svg (black = laser removes copper)"]):
    ax.set_xlim(-1, BOARD_W + 1); ax.set_ylim(BOARD_H + 1, -1); ax.set_aspect("equal")
    ax.set_title(title, fontsize=10); ax.set_xticks([]); ax.set_yticks([])
axes[0].add_patch(patch(board, fc="#3d5a2a", ec="k"))
axes[0].add_patch(patch(copper, fc="#d98c3a", ec="none"))
labels = {"U1": (14, 15), "C3": (13, 9.6), "R1": (24.3, 12.6), "R2": (18.0, 19.6),
          "C1": (6.3, 12.6), "R3": (7.0, 17.3), "D1": (8.0, 22.6)}
for k, (x, y) in labels.items():
    axes[0].text(x, y, k, color="white", fontsize=8, ha="center", va="center", weight="bold")
axes[1].add_patch(patch(board, fc="#d98c3a", ec="k"))
axes[1].add_patch(patch(isolation, fc="black", ec="none"))
plt.tight_layout()
plt.savefig(os.path.join(OUT, "preview.png"), dpi=160)
print("wrote", OUT)

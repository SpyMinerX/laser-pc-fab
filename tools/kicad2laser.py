#!/usr/bin/env python3
"""
kicad2laser: turn a KiCad board (or a Gerber file) into laser-ready SVGs for
direct copper ablation (xTool F2 / F2 Ultra, or any laser that imports SVG).

    python tools/kicad2laser.py my_board.kicad_pcb
    python tools/kicad2laser.py my_board.kicad_pcb --layer B.Cu --iso 0.4
    python tools/kicad2laser.py copper.gbr --outline edge.gbr      # any EDA tool

What it does
  1. runs kicad-cli to export the copper layer, Edge.Cuts and the drill file
     (Gerber with aperture macros disabled, so only simple shapes are needed)
  2. parses them into exact polygons (shapely)
  3. writes, at 1:1 in millimetres:
       <name>-<layer>-isolation.svg   black = remove copper (ring around features)
       <name>-<layer>-full_clear.svg  black = remove all copper that isn't circuit
       <name>-<layer>-copper.svg      black = copper (reference / invert workflows)
       <name>-<layer>-outline.svg     board outline (red hairline)
       <name>-<layer>-preview.png     visual check, tight gaps circled in red
  4. warns about copper gaps below --min-gap (what your laser can reliably clear)

F.Cu is written as seen from above. B.Cu is mirrored automatically, so you can
lay the board copper-side up and laser it. Drill holes are left as small
copper-free dots (--drill-mark) that centre a drill bit. Use 0 to disable them.

Requires: Python 3.9+, shapely, matplotlib (pip install shapely matplotlib)
          KiCad 8+ for .kicad_pcb input (kicad-cli is found automatically)
"""
import argparse
import glob
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree

ARC_STEP = 0.05   # mm chord length for arc discretisation
QS = 16           # quad segments for round buffers


# ============================================================ Gerber parser
class GerberError(Exception):
    pass


def _arc_points(x0, y0, x1, y1, i, j, cw):
    cx, cy = x0 + i, y0 + j
    r = math.hypot(i, j)
    a0 = math.atan2(y0 - cy, x0 - cx)
    a1 = math.atan2(y1 - cy, x1 - cx)
    if cw:
        if a1 >= a0 - 1e-12:
            a1 -= 2 * math.pi
    else:
        if a1 <= a0 + 1e-12:
            a1 += 2 * math.pi
    n = max(4, min(720, int(abs(a1 - a0) * r / ARC_STEP) + 1))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n),
            cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(1, n)]
    return pts + [(x1, y1)]


class Gerber:
    """Minimal RS-274X reader: the subset KiCad writes with
    --disable-aperture-macros (C/R/O/P apertures, D01/D02/D03, G01/G02/G03/G75,
    G36/G37 regions, LPD/LPC polarity, MM/IN units)."""

    def __init__(self, text):
        self.dec = 6
        self.unit = 1.0
        self.aps = {}
        self.ap = None
        self.x = self.y = 0.0
        self.interp = 1
        self.region = False
        self.contour = []
        self.region_polys = []
        self.polarity = "D"
        self.objects = []   # (polarity, geometry)
        self.paths = []     # centre lines of draws (used for Edge.Cuts)
        self._parse(text)

    # -- helpers
    def _num(self, s):
        return int(s) / 10 ** self.dec * self.unit

    def _add(self, geom):
        if not geom.is_empty:
            self.objects.append((self.polarity, geom))

    def _flash_shape(self, x, y):
        kind, p = self.aps[self.ap]
        if kind == "C":
            g = Point(x, y).buffer(p[0] / 2, quad_segs=QS)
            hole = p[1] if len(p) > 1 else 0
        elif kind == "R":
            g = box(x - p[0] / 2, y - p[1] / 2, x + p[0] / 2, y + p[1] / 2)
            hole = p[2] if len(p) > 2 else 0
        elif kind == "O":
            w, h = p[0], p[1]
            if abs(w - h) < 1e-9:
                g = Point(x, y).buffer(w / 2, quad_segs=QS)
            elif w > h:
                g = LineString([(x - (w - h) / 2, y), (x + (w - h) / 2, y)]).buffer(h / 2, quad_segs=QS)
            else:
                g = LineString([(x, y - (h - w) / 2), (x, y + (h - w) / 2)]).buffer(w / 2, quad_segs=QS)
            hole = p[2] if len(p) > 2 else 0
        elif kind == "P":
            d, n = p[0], int(p[1])
            rot = math.radians(p[2]) if len(p) > 2 else 0
            g = Polygon([(x + d / 2 * math.cos(rot + 2 * math.pi * k / n),
                          y + d / 2 * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)])
            hole = p[3] if len(p) > 3 else 0
        else:
            raise GerberError(f"unsupported aperture type {kind}")
        if hole:
            g = g.difference(Point(x, y).buffer(hole / 2, quad_segs=QS))
        return g

    def _draw(self, pts):
        self.paths.append(pts)
        kind, p = self.aps[self.ap]
        if kind == "C" or kind == "O":
            w = p[0] if kind == "C" else min(p[0], p[1])
            if len(pts) == 1 or all(q == pts[0] for q in pts):
                g = Point(pts[0]).buffer(w / 2, quad_segs=QS)
            else:
                g = LineString(pts).buffer(w / 2, quad_segs=QS)
        elif kind == "R":
            hw, hh = p[0] / 2, p[1] / 2
            segs = []
            for (ax, ay), (bx, by) in zip(pts, pts[1:] or pts):
                segs.append(unary_union([box(ax - hw, ay - hh, ax + hw, ay + hh),
                                         box(bx - hw, by - hh, bx + hw, by + hh)]).convex_hull)
            g = unary_union(segs)
        else:
            raise GerberError(f"cannot draw with aperture type {kind}")
        self._add(g)

    def _close_contour(self):
        if len(self.contour) >= 3:
            poly = Polygon(self.contour).buffer(0)
            if not poly.is_empty:
                self.region_polys.append(poly)
        self.contour = []

    # -- main loop
    def _parse(self, text):
        for tok in re.findall(r"%[^%]*%|[^*%]*\*", text, re.S):
            tok = re.sub(r"\s+", "", tok)
            if not tok:
                continue
            if tok.startswith("%"):
                self._extended(tok.strip("%"))
            else:
                self._word(tok.rstrip("*"))

    def _extended(self, body):
        for cmd in filter(None, body.split("*")):
            if cmd.startswith("FS"):
                m = re.match(r"FS([LT])([AI])X(\d)(\d)Y(\d)(\d)", cmd)
                if not m:
                    raise GerberError(f"bad format spec {cmd}")
                if m.group(1) == "T" or m.group(2) == "I":
                    raise GerberError("only leading-zero-omission absolute coordinates are supported")
                self.dec = int(m.group(4))
            elif cmd.startswith("MO"):
                self.unit = 25.4 if cmd[2:4] == "IN" else 1.0
            elif cmd.startswith("LP"):
                self.polarity = cmd[2]
            elif cmd.startswith("AD"):
                m = re.match(r"ADD(\d+)([A-Za-z_$][\w.$]*),?(.*)", cmd)
                kind, params = m.group(2), m.group(3)
                if kind not in ("C", "R", "O", "P"):
                    raise GerberError(
                        f"aperture macro '{kind}' found. Re-export with aperture macros "
                        "disabled (KiCad: 'Disable aperture macros' / --disable-aperture-macros)")
                vals = [float(v) for v in params.split("X") if v]
                if kind == "P":   # diameter, vertices, rotation, hole: only sizes scale
                    vals = [vals[0] * self.unit] + vals[1:3] + [v * self.unit for v in vals[3:]]
                else:
                    vals = [v * self.unit for v in vals]
                self.aps[int(m.group(1))] = (kind, vals)
            elif cmd.startswith("SR") and cmd not in ("SR", "SRX1Y1I0J0"):
                raise GerberError("step-and-repeat (SR) is not supported")
            # AM, TF, TA, TO, TD, IP, ... are ignored

    def _word(self, w):
        if w.startswith("G04") or not w:
            return
        if w in ("M02", "M00", "M01"):
            return
        m = re.match(r"G0?([123])(?=[XYIJD]|$)", w)
        if m:
            self.interp = int(m.group(1))
            w = w[m.end():]
            if not w:
                return
        if w in ("G74",):
            raise GerberError("single-quadrant arcs (G74) are not supported")
        if w in ("G75",):
            return
        if w == "G36":
            self.region, self.contour, self.region_polys = True, [], []
            return
        if w == "G37":
            self._close_contour()
            self._add(unary_union(self.region_polys))
            self.region, self.region_polys = False, []
            return
        m = re.match(r"(?:G54)?D(\d+)$", w)
        if m and int(m.group(1)) >= 10:
            self.ap = int(m.group(1))
            return
        coords = dict(re.findall(r"([XYIJ])([+-]?\d+)", w))
        dm = re.search(r"D0?([123])$", w)
        if not dm:
            return
        op = int(dm.group(1))
        nx = self._num(coords["X"]) if "X" in coords else self.x
        ny = self._num(coords["Y"]) if "Y" in coords else self.y
        if op == 1:
            if self.interp == 1:
                seg = [(nx, ny)]
            else:
                i = self._num(coords.get("I", "0"))
                j = self._num(coords.get("J", "0"))
                seg = _arc_points(self.x, self.y, nx, ny, i, j, cw=self.interp == 2)
            if self.region:
                if not self.contour:
                    self.contour = [(self.x, self.y)]
                self.contour += seg
            else:
                self._draw([(self.x, self.y)] + seg)
        elif op == 2:
            if self.region:
                self._close_contour()
        elif op == 3:
            self._add(self._flash_shape(nx, ny))
        self.x, self.y = nx, ny

    def geometry(self):
        """Fold dark/clear objects in order into one shape."""
        result, batch, pol = Polygon(), [], "D"
        for p, g in self.objects + [("END", None)]:
            if p != pol or p == "END":
                if batch:
                    u = unary_union(batch)
                    result = result.union(u) if pol == "D" else result.difference(u)
                batch, pol = [], p
            if g is not None:
                batch.append(g)
        return result


def outline_from_paths(paths):
    lines = [LineString(p) for p in paths if len(p) >= 2]
    if not lines:
        return None
    faces = sorted(polygonize(unary_union(lines)), key=lambda f: f.area, reverse=True)
    if not faces:
        return None
    board = faces[0]
    holes = [f for f in faces[1:] if board.contains(f.representative_point())]
    return board.difference(unary_union(holes)) if holes else board


def read_excellon(text):
    """Returns [(x, y, dia)] from a decimal-format Excellon file (KiCad default)."""
    tools, cur, unit, holes = {}, None, 1.0, []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(("INCH", "M72")):
            unit = 25.4
        elif line.startswith(("METRIC", "M71")):
            unit = 1.0
        m = re.match(r"T(\d+)C([\d.]+)", line)
        if m:
            tools[int(m.group(1))] = float(m.group(2)) * unit
            continue
        m = re.match(r"T(\d+)$", line)
        if m:
            cur = int(m.group(1))
            continue
        m = re.match(r"X([+-]?[\d.]+)Y([+-]?[\d.]+)$", line)
        if m and cur in tools and "." in line:
            holes.append((float(m.group(1)) * unit, float(m.group(2)) * unit, tools[cur]))
    return holes


# ============================================================ KiCad export
def find_kicad_cli(explicit=None):
    if explicit:
        return explicit
    found = shutil.which("kicad-cli")
    if found:
        return found
    candidates = sorted(glob.glob(r"C:\Program Files\KiCad\*\bin\kicad-cli.exe"), reverse=True)
    candidates += ["/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
                   "/usr/bin/kicad-cli", "/usr/local/bin/kicad-cli"]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise SystemExit("kicad-cli not found. Install KiCad 8+ or pass --kicad-cli PATH")


def kicad_export(cli, pcb, layer, tmp):
    def gerber(lay):
        d = os.path.join(tmp, lay.replace(".", "_"))
        os.makedirs(d, exist_ok=True)
        subprocess.run([cli, "pcb", "export", "gerbers", "--layers", lay,
                        "--disable-aperture-macros", "--no-x2", "--no-netlist",
                        "--no-protel-ext", "-o", d + os.sep, pcb],
                       check=True, capture_output=True)
        files = [f for f in glob.glob(os.path.join(d, "*.gbr"))]
        if len(files) != 1:
            raise SystemExit(f"expected one Gerber for {lay}, got {files}")
        return files[0]

    copper = gerber(layer)
    edge = gerber("Edge.Cuts")
    ddir = os.path.join(tmp, "drill")
    os.makedirs(ddir, exist_ok=True)
    subprocess.run([cli, "pcb", "export", "drill", "--format", "excellon",
                    "--excellon-units", "mm", "--excellon-zeros-format", "decimal",
                    "-o", ddir + os.sep, pcb], check=True, capture_output=True)
    drills = glob.glob(os.path.join(ddir, "*.drl"))
    return copper, edge, drills


# ============================================================ output
def svg_path(geom):
    polys = [geom] if geom.geom_type == "Polygon" else [g for g in getattr(geom, "geoms", []) if g.geom_type == "Polygon"]
    d = []
    for p in polys:
        if p.is_empty:
            continue
        for ring in [p.exterior, *p.interiors]:
            pts = list(ring.coords)[:-1]
            d.append("M" + " L".join(f"{x:.4f},{y:.4f}" for x, y in pts) + " Z")
    return " ".join(d)


def write_svg(path, w, h, body):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.4f}mm" height="{h:.4f}mm" '
                f'viewBox="0 0 {w:.4f} {h:.4f}">\n{body}\n</svg>\n')


def filled(geom):
    return f'<path fill="#000" fill-rule="evenodd" stroke="none" d="{svg_path(geom)}"/>'


def tight_gaps(copper, min_gap):
    polys = [copper] if copper.geom_type == "Polygon" else list(copper.geoms)
    tree = STRtree(polys)
    hits = []
    for i, p in enumerate(polys):
        for j in tree.query(p.buffer(min_gap)):
            j = int(j)
            if j <= i:
                continue
            d = p.distance(polys[j])
            if d < min_gap:
                from shapely.ops import nearest_points
                a, b = nearest_points(p, polys[j])
                hits.append(((a.x + b.x) / 2, (a.y + b.y) / 2, d))
    return hits


def preview(path, board, copper, isolation, hits, w, h, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch, Circle
    from matplotlib.path import Path as MPath

    def patch(geom, **kw):
        polys = [geom] if geom.geom_type == "Polygon" else [g for g in geom.geoms if g.geom_type == "Polygon"]
        verts, codes = [], []
        for p in polys:
            for ring in [p.exterior, *p.interiors]:
                c = list(ring.coords)
                verts += c
                codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
        return PathPatch(MPath(verts, codes), **kw) if verts else None

    fig_w = 14
    fig, axes = plt.subplots(1, 2, figsize=(fig_w, max(3, fig_w / 2 * h / w + 0.8)))
    for ax, t in zip(axes, ["Copper (orange)", "Isolation file (black = laser removes copper)"]):
        ax.set_xlim(-1, w + 1); ax.set_ylim(h + 1, -1); ax.set_aspect("equal")
        ax.set_title(t, fontsize=10); ax.set_xticks([]); ax.set_yticks([])
    for ax, bg, fg in ((axes[0], "#3d5a2a", copper), (axes[1], "#d98c3a", isolation)):
        for g, kw in ((board, dict(fc=bg, ec="k")),
                      (fg, dict(fc="#d98c3a" if ax is axes[0] else "black", ec="none"))):
            pp = patch(g, **kw)
            if pp:
                ax.add_patch(pp)
    for x, y, _ in hits:
        for ax in axes:
            ax.add_patch(Circle((x, y), 0.8, fill=False, ec="red", lw=1.2))
    fig.suptitle(title, fontsize=11)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close(fig)


# ============================================================ main
def main():
    ap = argparse.ArgumentParser(description="KiCad / Gerber -> laser ablation SVGs")
    ap.add_argument("input", help=".kicad_pcb file, or a copper Gerber file")
    ap.add_argument("--layer", default="F.Cu", choices=["F.Cu", "B.Cu"],
                    help="copper layer (B.Cu is mirrored). Default F.Cu")
    ap.add_argument("--outline", help="Edge.Cuts Gerber (only for Gerber input)")
    ap.add_argument("--drill", help="Excellon drill file (only for Gerber input)")
    ap.add_argument("--mirror", action="store_true", help="force mirroring (Gerber input)")
    ap.add_argument("--iso", type=float, default=0.5, help="isolation ring width, mm (default 0.5)")
    ap.add_argument("--min-gap", type=float, default=0.2,
                    help="warn about copper gaps below this, mm (default 0.2)")
    ap.add_argument("--drill-mark", type=float, default=0.4,
                    help="copper-free dot at each drill hole, mm (0 = off, default 0.4)")
    ap.add_argument("--margin", type=float, default=1.0,
                    help="margin around copper when there is no outline, mm")
    ap.add_argument("-o", "--out", help="output folder (default: ./laser_out next to input)")
    ap.add_argument("--kicad-cli", help="path to kicad-cli")
    a = ap.parse_args()

    src = os.path.abspath(a.input)
    name = os.path.splitext(os.path.basename(src))[0]
    out = os.path.abspath(a.out or os.path.join(os.path.dirname(src), "laser_out"))
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="kicad2laser_")
    try:
        if src.lower().endswith(".kicad_pcb"):
            cli = find_kicad_cli(a.kicad_cli)
            print(f"kicad-cli: {cli}")
            cu_file, edge_file, drill_files = kicad_export(cli, src, a.layer, tmp)
            mirror = a.layer == "B.Cu"
            tag = a.layer.replace(".", "_")
        else:
            cu_file, edge_file = src, a.outline
            drill_files = [a.drill] if a.drill else []
            mirror = a.mirror
            tag = "gerber"

        with open(cu_file, encoding="utf-8", errors="replace") as f:
            copper = Gerber(f.read()).geometry()
        if copper.is_empty:
            raise SystemExit(f"no copper found on {a.layer}")

        board = None
        if edge_file:
            with open(edge_file, encoding="utf-8", errors="replace") as f:
                board = outline_from_paths(Gerber(f.read()).paths)
            if board is None:
                print("warning: Edge.Cuts is not a closed outline; using copper bounds")
        if board is None:
            minx, miny, maxx, maxy = copper.bounds
            board = box(minx - a.margin, miny - a.margin, maxx + a.margin, maxy + a.margin)

        holes = []
        for df in drill_files:
            with open(df, encoding="utf-8", errors="replace") as f:
                holes += read_excellon(f.read())
        if a.drill_mark > 0 and holes:
            copper = copper.difference(unary_union(
                [Point(x, y).buffer(min(a.drill_mark, d) / 2, quad_segs=QS) for x, y, d in holes]))

        # Gerber is y-up; SVG is y-down with origin at the board's top-left.
        minx, miny, maxx, maxy = board.bounds
        if mirror:
            m = [-1, 0, 0, -1, maxx, maxy]
        else:
            m = [1, 0, 0, -1, -minx, maxy]
        board = affinity.affine_transform(board, m)
        copper = affinity.affine_transform(copper, m).intersection(board)
        w, h = maxx - minx, maxy - miny

        isolation = copper.buffer(a.iso, quad_segs=QS).difference(copper).intersection(board)
        full_clear = board.difference(copper)
        hits = tight_gaps(copper, a.min_gap)

        base = os.path.join(out, f"{name}-{tag}")
        write_svg(base + "-isolation.svg", w, h, filled(isolation))
        write_svg(base + "-full_clear.svg", w, h, filled(full_clear))
        write_svg(base + "-copper.svg", w, h, filled(copper))
        write_svg(base + "-outline.svg", w, h,
                  f'<path fill="none" stroke="#ff0000" stroke-width="0.05" d="{svg_path(board)}"/>')
        preview(base + "-preview.png", board, copper, isolation, hits, w, h,
                f"{name}  {a.layer if tag != 'gerber' else ''}{'  (mirrored)' if mirror else ''}"
                f"  {w:.1f} x {h:.1f} mm")

        print(f"board: {w:.2f} x {h:.2f} mm{'  (mirrored)' if mirror else ''}")
        print(f"drill marks: {len(holes) if a.drill_mark > 0 else 0}")
        if hits:
            print(f"WARNING: {len(hits)} copper gap(s) below {a.min_gap} mm (circled in preview):")
            for x, y, d in hits[:15]:
                print(f"  {d:.3f} mm at x={x:.2f} y={y:.2f} (mm from top-left)")
        else:
            print(f"all copper gaps >= {a.min_gap} mm")
        print(f"wrote {base}-*.svg / -preview.png")
    except GerberError as e:
        raise SystemExit(f"Gerber error: {e}")
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"kicad-cli failed:\n{e.stderr.decode(errors='replace')}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

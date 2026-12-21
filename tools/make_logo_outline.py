#!/usr/bin/env python3
"""
Turns the "Sparsh" wordmark into clean 2D outlines for the CAD (cad/logo_outline.json).

Only needed if you change the logo text or font:
    pip install matplotlib shapely
    python tools/make_logo_outline.py

The font is Nunito ExtraBold (SIL Open Font License, see cad/fonts/OFL.txt). Its
glyphs have small self-overlaps, which make invalid CAD faces; shapely removes them.
"""
import json
import os

from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.geometry import Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.join(os.path.dirname(HERE), "cad")
FONT = os.path.join(CAD, "fonts", "Nunito-ExtraBold.ttf")
TEXT, SIZE = "Sparsh", 12.9          # font size in mm (v2.2: +17% over 11.0; word ~41 mm wide)


def main():
    path = TextPath((0, 0), TEXT, size=SIZE, prop=FontProperties(fname=FONT))
    polys = [Polygon(p).buffer(0) for p in path.to_polygons(closed_only=True)]
    outer = [p for p in polys if not any(q is not p and q.contains(p) for q in polys)]
    inner = [p for p in polys if not any(p is q for q in outer)]
    shape = unary_union(outer)
    if inner:
        shape = shape.difference(unary_union(inner))
    shape = shape.simplify(0.01)
    x0, y0, x1, y1 = shape.bounds
    dx = -(x0 + x1) / 2                       # centre in x; y = 0 stays on the baseline
    out = []
    for g in getattr(shape, "geoms", [shape]):
        out.append(dict(outer=[(round(x + dx, 3), round(y, 3)) for x, y in g.exterior.coords],
                        holes=[[(round(x + dx, 3), round(y, 3)) for x, y in h.coords]
                               for h in g.interiors]))
    data = dict(text=TEXT, font="Nunito ExtraBold (OFL)", size_mm=SIZE,
                width_mm=round(x1 - x0, 2), y_min=round(y0, 2), y_max=round(y1, 2), polygons=out)
    with open(os.path.join(CAD, "logo_outline.json"), "w") as f:
        json.dump(data, f)
    print(f"{len(out)} outlines, {x1 - x0:.1f} x {y1 - y0:.1f} mm -> cad/logo_outline.json")


if __name__ == "__main__":
    main()

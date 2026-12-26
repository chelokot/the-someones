"""Writes the city into one file for the game: metres around the tree of our yard, x to the east and z to the south, kept as whole centimetres."""
import math, pickle, struct, sys
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
import land

P = pickle.load(open("build/plan.pickle", "rb"))
HERE = Point(2242, 1330)
NEAR, CLOSE = 240, 150
out = bytearray()
here = lambda shape: affinity.scale(affinity.translate(shape, -HERE.x, -HERE.y), 1, -1, origin=(0, 0))
whole = lambda values: out.extend(np.rint(np.asarray(values, float)).astype("<i4").tobytes())
frame = land.FRAME
near, close = HERE.buffer(NEAR), HERE.buffer(CLOSE)


def surface(shape, fine):
    """Triangles of a flat shape, with its corners in centimetres."""
    corners, index, known = [], [], {}
    for g in land.parts(shape.simplify(.08 if fine else .6)):
        if g.area < .5: continue
        for t in shapely.constrained_delaunay_triangles(g).geoms:
            (ax, ay), (bx, by), (cx, cy) = list(t.exterior.coords)[:3]
            three = [(ax, ay), (bx, by), (cx, cy)]
            if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) < 0: three.reverse()
            for x, y in three:
                k = (round((x - HERE.x) * 100), round((HERE.y - y) * 100))
                if k not in known: known[k] = len(corners); corners.append(k)
                index.append(known[k])
    whole([len(corners), len(index)]); whole(corners); whole(index)
    return len(index) // 3


wide = lambda s: s["width"] / 2 - (3.6 if s["width"] > 12 else 2.6 if s["width"] > 9 else 2.2)
carriage = unary_union([s["line"].buffer(max(wide(s), 1.5), cap_style="flat", join_style="mitre") for s in P["streets"] if s["kind"] not in ("walk", "quay")])
paved = unary_union([s["line"].buffer(s["width"] / 2 + 5, join_style="mitre") for s in P["streets"]])
water = P["water"].intersection(frame)
bridges = unary_union([b.buffer(10.5, cap_style="flat") for b in P["bridges"]])
dry = frame.difference(water)
squares = unary_union([s["shape"] for s in P["squares"]])
green = unary_union([*P["greens"], *[p["shape"] for p in P["parks"]]]).buffer(.01)
yards = P["yards"].intersection(frame)
roofed = unary_union([b["shape"].buffer(.02) for b in P["buildings"] if b["use"] != "public"])
road = carriage.intersection(dry).difference(yards)
lawns = green.difference(unary_union([carriage, squares, yards])).intersection(dry).difference(roofed)
walks = dry.difference(unary_union([road, lawns, yards, squares]))
ours = box(HERE.x - 19.7, HERE.y - 15.5, HERE.x + 19.7, HERE.y + 15.5)
walks, lawns, yards = [shape.difference(ours) for shape in (walks, lawns, yards)]
size = [surface(s, fine) for part, fine in ((near, True), (frame.difference(near), False)) for s in [shape.intersection(part) for shape in (road, walks, lawns, squares, yards)]]
size += [surface(water, False)]

# the pavement is on the right of every kerb
kerbs = [(p, q) for g in map(shapely.geometry.polygon.orient, land.parts(road.intersection(close))) for ring in [g.exterior, *g.interiors] for p, q in zip(ring.simplify(.1).coords, ring.simplify(.1).coords[1:]) if not close.exterior.distance(LineString([p, q])) < .5]
quays = [(p, q) for g in land.parts(water) for ring in [g.exterior, *g.interiors] for p, q in zip(ring.simplify(.4).coords, ring.simplify(.4).coords[1:])]
for edges in (kerbs, quays):
    whole([len(edges)]); whole([[(p[0] - HERE.x) * 100, (HERE.y - p[1]) * 100, (q[0] - HERE.x) * 100, (HERE.y - q[1]) * 100] for p, q in edges])

USES = {"homes": 0, "works": 1, "school": 2, "public": 3}
OUR_ROWS = box(HERE.x - 33, HERE.y - 28.5, HERE.x + 30.9, HERE.y + 29.5)
plain = [b for b in P["buildings"] if not b.get("name") and b["shape"].within(frame) and not OUR_ROWS.contains(b["shape"].centroid)]
index = STRtree([b["shape"] for b in P["buildings"]])


def rectangle(b):
    shape, fronts = b["shape"], b.get("fronts") or []
    if fronts:
        p, q = max(fronts, key=lambda s: math.dist(*s)); long = math.dist(p, q)
        way = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
        along = [(x - p[0]) * way[0] + (y - p[1]) * way[1] for s in fronts for x, y in s if abs((s[1][0] - s[0][0]) * way[0] + (s[1][1] - s[0][1]) * way[1]) > math.dist(*s) * .8]
        a, z = min(along), max(along)
        p, q = (p[0] + way[0] * a, p[1] + way[1] * a), (p[0] + way[0] * z, p[1] + way[1] * z)
    else:
        c = list(shape.minimum_rotated_rectangle.exterior.coords)
        p, q = (c[0], c[1]) if math.dist(c[0], c[1]) >= math.dist(c[1], c[2]) else (c[1], c[2])
    long = math.dist(p, q)
    c = shape.centroid
    deep = (-(q[1] - p[1]) / long, (q[0] - p[0]) / long)
    reach = max((x - p[0]) * deep[0] + (y - p[1]) * deep[1] for x, y in shape.exterior.coords)
    if (c.x - p[0]) * deep[0] + (c.y - p[1]) * deep[1] < 0:
        p, q, deep = q, p, (-deep[0], -deep[1])
        reach = max((x - p[0]) * deep[0] + (y - p[1]) * deep[1] for x, y in shape.exterior.coords)
    return p, q, deep, min(reach, max(shape.area / long, 5) * 1.12)


def beside(b, spot, way):
    """How far the next house is on this side, and how high."""
    for gap in (.4, 2, 4, 7):
        at = Point(spot[0] + way[0] * gap, spot[1] + way[1] * gap)
        for i in index.query(at):
            o = P["buildings"][i]
            if o is not b and o["shape"].contains(at): return 0 if gap < 1 else gap, o["floors"]
    return 9, 0


houses = []
for b in plain:
    p, q, deep, reach = rectangle(b)
    long = math.dist(p, q)
    if long < 3 or reach < 3: continue
    way = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
    away = b["shape"].distance(HERE)
    sides = [9, 0, 9, 0]
    if away < NEAR:
        for k, (end, sign) in enumerate(((p, -1), (q, 1))):
            sides[k * 2:k * 2 + 2] = beside(b, (end[0] + deep[0] * reach / 2, end[1] + deep[1] * reach / 2), (way[0] * sign, way[1] * sign))
    houses.append([(p[0] - HERE.x) * 100, (HERE.y - p[1]) * 100, (q[0] - HERE.x) * 100, (HERE.y - q[1]) * 100, reach * 100, b["floors"], b["era"], USES[b["use"]], int(bool(b.get("shop"))), sides[0] * 100, sides[1], sides[2] * 100, sides[3]])
whole([len(houses)]); whole(houses)

named = [b for b in P["buildings"] if b.get("name") and b["shape"].within(frame)]
names = sorted({b["name"] for b in named})
whole([len(named)])
for b in named:
    ring = shapely.geometry.polygon.orient(b["shape"].simplify(.2), 1)
    whole([names.index(b["name"]), b["floors"], len(ring.interiors) + 1])
    for r in [ring.exterior, *ring.interiors]:
        whole([len(r.coords) - 1]); whole([((x - HERE.x) * 100, (HERE.y - y) * 100) for x, y in r.coords[:-1]])
    surface(ring, True)
whole([len(names)])
for n in names: whole([len(n)]); out.extend(n.encode())

blocked = unary_union([ours, roofed.buffer(.6), carriage])
shapely.prepare(blocked)
trees = [((x - HERE.x) * 100, (HERE.y - y) * 100, r * 100) for x, y, r in P["trees"] if frame.contains(Point(x, y)) and not blocked.contains(Point(x, y))]
whole([len(trees)]); whole(trees)
lines = [(0, 0, l) for ls in P["trams"].values() for l in ls] + [(1, 0, P["viaduct"]), (2, 0, P["rail"])] + [(3, s["width"], s["line"]) for s in P["streets"] if s["line"].distance(HERE) < NEAR and s["kind"] != "walk"] + [(4, 0, b) for b in P["bridges"]]
whole([len(lines)])
for kind, width, l in lines:
    points = [(x, y) for x, y in l.simplify(.05).coords]
    whole([kind, width * 100, len(points)]); whole([((x - HERE.x) * 100, (HERE.y - y) * 100) for x, y in points])
open(sys.argv[1], "wb").write(out)
print(len(out), "bytes", dict(triangles=size, kerbs=len(kerbs), quays=len(quays), houses=len(houses), close=sum(1 for h in houses if math.hypot(h[0], h[1]) < 11000), named=len(named), trees=len(trees), lines=len(lines)), names)

"""Writes the city into one file for the game: metres around the tree of our yard, x to the east and z to the south, kept as whole centimetres."""
import math, pickle, struct, sys
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
import land
from rules import lawful, rectangle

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
yards = unary_union([P["yards"], *P["behind"]]).intersection(frame)
roofed = unary_union([b["shape"].buffer(.02) for b in P["buildings"] if b["use"] != "public"])
road = carriage.intersection(dry).difference(yards)
counters = unary_union([LineString(rectangle(b)[:2]).buffer(3, cap_style="flat") for b in P["buildings"] if b.get("shop")])
lawns = green.difference(unary_union([carriage, squares, yards, counters])).intersection(dry).difference(roofed)
walks = dry.difference(unary_union([road, lawns, yards, squares]))
ours = box(HERE.x - 19.7, HERE.y - 15.5, HERE.x + 19.7, HERE.y + 15.5)
walks, lawns, yards = [shape.difference(ours) for shape in (walks, lawns, yards)]
squares = squares.difference(carriage)
size = [surface(s, fine) for part, fine in ((near, True), (frame.difference(near), False)) for s in [shape.intersection(part) for shape in (road, walks, lawns, squares, yards)]]
size += [surface(water, False)]

# the pavement is on the right of every kerb
kerbs = [(p, q) for g in map(shapely.geometry.polygon.orient, land.parts(road.intersection(close))) for ring in [g.exterior, *g.interiors] for p, q in zip(ring.simplify(.1).coords, ring.simplify(.1).coords[1:]) if not close.exterior.distance(LineString([p, q])) < .5]
quays = [(p, q) for g in land.parts(water) for ring in [g.exterior, *g.interiors] for p, q in zip(ring.simplify(.4).coords, ring.simplify(.4).coords[1:])]
fenced = shapely.line_merge(unary_union([w for w in P["walls"] if w.intersects(near)]).difference(roofed.buffer(.45)))
walls = [(p, q) for g in land.parts(fenced, "LineString") for line in [g.simplify(.45)] for p, q in zip(line.coords, line.coords[1:]) if math.dist(p, q) > .6]
for edges in (kerbs, quays, walls):
    whole([len(edges)]); whole([[(p[0] - HERE.x) * 100, (HERE.y - p[1]) * 100, (q[0] - HERE.x) * 100, (HERE.y - q[1]) * 100] for p, q in edges])

USES = {"homes": 0, "works": 1, "school": 2, "public": 3}
OUR_ROWS = box(HERE.x - 33, HERE.y - 28.5, HERE.x + 30.9, HERE.y + 29.5)
plain = [b for b in P["buildings"] if not b.get("name") and b["shape"].within(frame) and not OUR_ROWS.contains(b["shape"].centroid)]
index = STRtree([b["shape"] for b in P["buildings"]])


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
    use, floors = b["use"], b["floors"]
    if use == "homes":
        if allowed := lawful(long, reach, floors): reach, floors = allowed
        else: use, floors = "works", 1
    way = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
    sides = [side for end, sign in ((p, -1), (q, 1)) for side in beside(b, (end[0] + deep[0] * reach / 2, end[1] + deep[1] * reach / 2), (way[0] * sign, way[1] * sign))]
    houses.append([(p[0] - HERE.x) * 100, (HERE.y - p[1]) * 100, (q[0] - HERE.x) * 100, (HERE.y - q[1]) * 100, reach * 100, floors, b["era"], USES[use], int(bool(b.get("shop")) and use == "homes"), sides[0] * 100, sides[1], sides[2] * 100, sides[3]])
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
THINGS = ["shed", "bed", "washing", "bench", "table", "swing", "bins", "bikes", "wood", "shrub", "market", "station", "seat", "green", "ferry"]
things = []
for t in P["things"]:
    x, y = t["at"]
    if not frame.contains(Point(x, y)) or t["what"] in ("shrub", "wood") and not near.contains(Point(x, y)): continue
    if not blocked.intersects(t["foot"].buffer(-.3)):
        things.append((THINGS.index(t["what"]), (x - HERE.x) * 100, (HERE.y - y) * 100, t["turn"] * 100))

for s in P["squares"]:
    use, turn, radius = {
        "Market Square": ("market", -4, 12), "Station Square": ("station", -8, 21),
        "Threeways": ("seat", -13, 4), "Abbot's Green": ("green", 42, 8), "Ferry Square": ("ferry", 0, 15),
    }[s["name"]]
    lanes = [l["line"].buffer(l["width"] / 2) for l in P["streets"] if l["line"].distance(s["shape"]) < 25]
    trunks = [Point(x, y).buffer(1.5) for x, y, _ in P["trees"] if s["shape"].distance(Point(x, y)) < 3]
    for island in land.parts(s["shape"].difference(unary_union(lanes + trunks))):
        if island.area < math.pi * radius ** 2: continue
        circle = shapely.maximum_inscribed_circle(island, tolerance=.2)
        if circle.length < radius: continue
        x, y = circle.coords[0]
        things.append((THINGS.index(use), (x - HERE.x) * 100, (HERE.y - y) * 100, turn * 100))
whole([len(things)]); whole(things)
lines = [(0, 0, l) for ls in P["trams"].values() for l in ls] + [(1, 0, P["viaduct"]), (2, 0, P["rail"])] + [(3, s["width"], s["line"]) for s in P["streets"] if s["line"].distance(HERE) < NEAR and s["kind"] != "walk"] + [(4, 0, b) for b in P["bridges"]]
whole([len(lines)])
for kind, width, l in lines:
    points = [(x, y) for x, y in l.simplify(.05).coords]
    whole([kind, width * 100, len(points)]); whole([((x - HERE.x) * 100, (HERE.y - y) * 100) for x, y in points])
open(sys.argv[1], "wb").write(out)
print(len(out), "bytes", dict(triangles=size, kerbs=len(kerbs), quays=len(quays), houses=len(houses), close=sum(1 for h in houses if math.hypot(h[0], h[1]) < 11000), named=len(named), trees=len(trees), lines=len(lines)), names)

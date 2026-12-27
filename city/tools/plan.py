"""The plan of the city: streets, blocks and buildings, in metres, x to the east and y to the north."""
from shapely import voronoi_polygons
from shapely.geometry import MultiPoint
from land import *

# ---------------------------------------------------------------- streets made by hand

streets = []


def street(name, kind, width, points, is_smooth=True, **more):
    line = LineString(smooth(points)) if is_smooth and len(points) > 2 else LineString(points)
    streets.append(dict(name=name, kind=kind, width=width, line=line, **more))
    return line


RING = street("Rampart Boulevard", "boulevard", 34, [(1035, 1392), (1050, 1560), (1130, 1730), (1300, 1862), (1530, 1920), (1780, 1890), (1970, 1755), (2062, 1580), (2090, 1390), (2085, 1200), (2062, 1035), (2040, 930), (1960, 800), (1760, 706)])
WALL = street("Wall Street", "lane", 9, [(1128, 1360), (1140, 1530), (1205, 1660), (1340, 1770), (1535, 1822), (1750, 1795), (1900, 1690), (1975, 1550), (2000, 1390), (1996, 1220), (1978, 1062)])
MARKET = (1560, 1420)
street("High Street", "high", 15, [(1220, 1452), (1330, 1440), (1450, 1436), (1560, 1420), (1700, 1432), (1850, 1424), (2000, 1396), (2090, 1390)])
street("Salt Road", "high", 19, [(2090, 1388), (2160, 1372), (2190, 1368.4), (2203, 1368.4), (2240, 1368.4), (2262, 1368.4), (2280, 1368.4), (2302, 1366), (2350, 1348), (2495, 1279), (2640, 1236), (2790, 1210), (3100, 1168), (3400, 1150), (3780, 1160)])
street("Mill Road", "high", 18, [(1560, 1420), (1552, 1560), (1575, 1700), (1562, 1822), (1560, 1920), (1600, 2060), (1690, 2230), (1705, 2400), (1760, 2790)])
street("Abbot Street", "high", 13, [(1560, 1420), (1450, 1540), (1330, 1640), (1235, 1700), (1160, 1768), (1040, 1890), (880, 1985), (700, 2075), (560, 2290), (470, 2520), (430, 2790)])
street("Bridge Street", "high", 14, [(1560, 1420), (1575, 1300), (1590, 1180), (1580, 1090)])
street("Ferry Road", "high", 18, [(1580, 1090), (1560, 960), (1520, 800), (1470, 640), (1400, 400), (1300, 150), (1240, -170)])
street("West Bridge", "avenue", 22, [(1035, 1392), (900, 1340), (760, 1230), (560, 1110), (300, 1020), (-170, 960)])
street("Long Avenue", "boulevard", 32, [(1040, 2250), (2255, 2130), (2640, 2092), (2900, 2060)], False)
street("Long Avenue", "boulevard", 32, [(2900, 2060), (3150, 2070), (3420, 2130), (3780, 2230)])
street("Long Avenue", "avenue", 26, [(1040, 2250), (940, 2300), (800, 2330), (620, 2290)])
street("Orchard Avenue", "avenue", 26, [(2255, 2130), (2275, 2400), (2310, 2790)], False)
street("Orchard Avenue", "avenue", 26, [(2220, 1684), (2255, 2130)], False)
street("Station Avenue", "boulevard", 34, [(1995, 1715), (2220, 1684), (2478, 1650)], False)
street("Dockland Road", "avenue", 22, [(2078, 1090), (2240, 1066), (2400, 1028), (2550, 966), (2700, 880), (2860, 790), (3010, 740), (3250, 770), (3500, 760), (3780, 740)])
street("South Bank", "avenue", 22, [(-170, 700), (200, 730), (560, 800), (900, 810), (1200, 790), (1520, 800)])
street("South Bank", "avenue", 24, [(1520, 800), (1760, 706), (2050, 640), (2330, 590), (2560, 540)])
street("Shipwright Way", "avenue", 22, [(2330, 590), (2420, 420), (2560, 220), (2690, -170)])
street("Windmill Rise", "street", 13, [(900, 1340), (770, 1480), (690, 1650), (650, 1800), (690, 1950), (700, 2075)])
street("Marsh Road", "avenue", 22, [(2900, 2060), (2935, 1900), (2960, 1790), (2985, 1650), (3020, 1450), (3060, 1175), (3040, 940), (3010, 740)])
street("Castle Quay", "quay", 13, [(1128, 1360), (1215, 1306), (1330, 1258), (1460, 1206), (1590, 1172), (1760, 1132), (1978, 1090)])

# our quarter, drawn street by street
OURS = Polygon([(2090, 1690), (2560, 1620), (2690, 1600), (2776, 1520), (2770, 1210), (2800, 850), (2560, 940), (2400, 1000), (2240, 1036), (2064, 1020)])
ROPEWALK = street("Ropewalk", "walk", 11, [(2089, 1184), (2478, 1277)], False)
street("Station Street", "street", 17, [(2540, 1600), (2523, 1450), (2495, 1279)])
street("Station Street", "street", 17, [(2495, 1279), (2474, 1150), (2446, 1008)])
street("Tanner Street", "street", 13, [(2205, 1686), (2201, 1515), (2203.6, 1400), (2203.6, 1368), (2203.6, 1330), (2203.6, 1290), (2207, 1213), (2216, 1047)])
street("Lantern Street", "street", 13, [(2352, 1666), (2349, 1500), (2351, 1331), (2352, 1247), (2350, 1034)])
street("Bath Street", "street", 13, [(2068, 1528), (2200, 1515), (2349, 1500), (2527, 1482), (2648, 1462), (2752, 1446)])
street("Cooper Street", "street", 12, [(2076, 1118), (2212, 1128), (2351, 1136), (2473, 1146), (2560, 1132), (2642, 1112), (2752, 1092)])
street("Foundry Street", "street", 13, [(2654, 1586), (2648, 1462), (2640, 1236), (2642, 1112), (2652, 908)])
street("Arches Lane", "lane", 9, [(2752, 1520), (2750, 1380), (2746, 1219), (2752, 1092), (2772, 840)])
street("Ash Lane", "lane", 8, [(2203.6, 1298.3), (2351, 1298.3)], False)
street("Hemp Lane", "lane", 8, [(2089, 1303), (2203.6, 1298.3)], False)

# ---------------------------------------------------------------- the railway

RAIL = LineString(smooth([(2560, 1622), (2700, 1632), (2900, 1690), (3200, 1760), (3780, 1840)]))
VIADUCT = LineString(smooth([(2940, 1701), (2850, 1650), (2792, 1540), (2778, 1380), (2772, 1210), (2790, 1050), (2850, 930), (2960, 850), (3120, 815), (3330, 815), (3560, 805)]))
STATION = Polygon([(2552, 1585), (2760, 1602), (2752, 1668), (2546, 1655)])
YARDS = unary_union([Polygon([(2700, 1590), (2960, 1650), (3210, 1715), (3210, 1810), (2960, 1755), (2700, 1680)]), RAIL.buffer(16)])
RAILWAY = unary_union([YARDS, VIADUCT.buffer(7), STATION])

# ---------------------------------------------------------------- parks and places with a purpose

def cells(west, south, east, north, angle=-5.6, pitch=(118, 84), at=(1040, 2250), inset=7.5):
    """A piece of the grid of Newfields: parks there take whole blocks."""
    return affinity.rotate(box(at[0] + west * pitch[0] + inset, at[1] + south * pitch[1] + inset, at[0] + east * pitch[0] - inset, at[1] + north * pitch[1] - inset), angle, origin=at)


def seated(i, j, boxes):
    """A great house that has one block of the grid of Newfields to itself."""
    x, y = 1040 + (i + .5) * 118, 2250 + (j + .5) * 84
    return affinity.rotate(affinity.translate(unary_union([box(*b) for b in boxes]), x, y), -5.6, origin=(1040, 2250))


BELT = Polygon(list(RING.coords)[:0] + [p for p in RING.coords if p[1] > 1030] + [p for p in reversed(WALL.coords)])
PARKS = [
    dict(name="Windmill Hill", shape=Polygon(smooth([(300, 1800), (470, 1770), (560, 1880), (560, 2050), (440, 2150), (290, 2110), (240, 1950), (300, 1800)]))),
    dict(name="", shape=BELT),
    dict(name="Northern Cemetery", shape=cells(6, 2, 8, 4)),
    dict(name="Orchard Park", shape=cells(7, -2, 9, 0)),
    dict(name="Bell Square", shape=cells(3, 1, 4, 2)),
    dict(name="", shape=cells(1, 3, 2, 4)),
    dict(name="Plane Tree Square", shape=cells(11, 1, 12, 2)),
    dict(name="", shape=cells(12, -4, 13, -3)),
    dict(name="", shape=cells(14, -1, 15, 0)),
    dict(name="", shape=cells(5, -3, 6, -2)),
    dict(name="", shape=cells(0, -5, 1, -4)),
    dict(name="", shape=cells(2, 3, 3, 4, 14, (96, 70), (1500, 700), 6.5)),
    dict(name="Netmakers' Square", shape=cells(4, 0, 5, 1, 14, (96, 70), (1500, 700), 6.5)),
    dict(name="", shape=cells(6, -4, 7, -3, 14, (96, 70), (1500, 700), 6.5)),
    dict(name="", shape=cells(-5, 1, -4, 2, 14, (96, 70), (1500, 700), 6.5)),
    dict(name="", shape=cells(-2, 4, -1, 5, 14, (96, 70), (1500, 700), 6.5)),
    dict(name="Southfield Park", shape=Polygon(smooth([(1660, 60), (1880, 40), (1960, 170), (1840, 260), (1680, 210), (1660, 60)]))),
    dict(name="Northfield Park", shape=Polygon(smooth([(3080, 2280), (3260, 2250), (3340, 2390), (3200, 2490), (3080, 2420), (3080, 2280)]))),
    dict(name="", shape=Polygon(smooth([(560, 1380), (660, 1350), (700, 1430), (610, 1480), (560, 1380)]))),
    dict(name="", shape=Polygon(smooth([(170, 330), (120, 200), (260, 130), (330, 210), (170, 330)]))),
    dict(name="Gasworks Green", shape=Polygon([(2860, 1230), (2935, 1220), (2925, 1262), (2862, 1275)])),
    dict(name="Quay Gardens", shape=Polygon([(2980, 590), (3060, 480), (3100, 560), (3040, 660)])),
    dict(name="Overwater Green", shape=cells(-4, -4, -2, -2, 14, (96, 70), (1500, 700), 6.5)),
    dict(name="Tenter Ground", shape=Polygon([(2360, 1042), (2438, 1026), (2456, 1133), (2360, 1127)])),
    dict(name="Saltmarsh Park", shape=Polygon([(3180, 1185), (3560, 1172), (3580, 1330), (3200, 1345)])),
    dict(name="The Allotments", shape=Polygon([(3010, 1820), (3330, 1880), (3330, 1990), (3000, 1960)])),
    dict(name="", shape=Point(480, 640).buffer(62)),
    dict(name="The Slips", shape=Polygon([(2640, 60), (2790, 60), (2890, 230), (2760, 250)])),
]
PARK = unary_union([p["shape"] for p in PARKS]).buffer(0)
SQUARES = [
    dict(name="Market Square", shape=affinity.rotate(box(1512, 1382, 1608, 1458), -4)),
    dict(name="Station Square", shape=Polygon([(2462, 1622), (2548, 1604), (2552, 1672), (2470, 1684)])),
    dict(name="Threeways", shape=Polygon([(2436, 1287), (2462, 1262), (2522, 1258), (2530, 1288), (2498, 1302)])),
    dict(name="Abbot's Green", shape=Polygon([(1395, 1555), (1448, 1512), (1482, 1550), (1428, 1592)])),
    dict(name="Ferry Square", shape=Polygon([(1532, 905), (1598, 905), (1590, 835), (1520, 838)])),
]

LANDMARKS = [
    dict(name="The Castle", era=0, floors=5, shape=unary_union([affinity.rotate(box(1152, 1440, 1202, 1452), 12), affinity.rotate(box(1152, 1490, 1202, 1502), 12), affinity.rotate(box(1146, 1440, 1158, 1502), 12), Point(1200, 1500).buffer(10), Point(1148, 1446).buffer(9)])),
    dict(name="Minster", era=0, floors=8, shape=unary_union([box(1622, 1504, 1692, 1524), box(1660, 1490, 1674, 1538), box(1612, 1505, 1625, 1523)])),
    dict(name="Town Hall", era=0, floors=6, shape=affinity.rotate(unary_union([box(1618, 1386, 1650, 1452), box(1640, 1386, 1676, 1400), box(1640, 1438, 1676, 1452)]), -4)),
    dict(name="Central Station", era=1, floors=4, shape=STATION),
    dict(name="Opera", era=1, floors=6, shape=affinity.translate(affinity.rotate(unary_union([box(-20, -26, 20, 18), box(-13, 14, 13, 30)]), -44, origin=(0, 0)), 1934, 1726)),
    dict(name="University", era=1, floors=4, campus=True, shape=seated(2, -4, [(-46, -26, 46, -12), (-46, -26, -33, 28), (33, -26, 46, 28), (-7, -26, 7, 14)])),
    dict(name="Hospital", era=2, floors=4, campus=True, shape=seated(1, -1, [(-46, -29, -33, 29), (-7, -29, 7, 29), (33, -29, 46, 29), (-46, -5, 46, 5)])),
    dict(name="St Elmo's", era=1, floors=6, shape=affinity.rotate(unary_union([box(2540, 1296, 2582, 1312), box(2558, 1289, 2568, 1319), box(2532, 1300, 2542, 1308)]), -17)),
    dict(name="Salt Market", era=1, floors=2, shape=affinity.rotate(box(2542, 1168, 2618, 1216), -14)),
    dict(name="Bath House", era=1, floors=3, shape=affinity.rotate(box(2224, 1457, 2270, 1496), -5)),
    dict(name="Stadium", era=2, floors=4, shape=affinity.scale(Point(300, 330).buffer(1), 105, 82).difference(affinity.scale(Point(300, 330).buffer(1), 70, 50))),
    dict(name="The Gasworks", era=1, floors=4, shape=unary_union([Point(2905, 1330).buffer(30), Point(2905, 1405).buffer(30), Point(2950, 1282).buffer(20)])),
    dict(name="Power Station", era=2, floors=8, shape=unary_union([affinity.rotate(box(3110, 850, 3230, 905), 1), Point(3245, 878).buffer(6)])),
    dict(name="Observatory", era=1, floors=3, shape=unary_union([Point(420, 1965).buffer(13), box(396, 1955, 420, 1975)])),
    dict(name="Harbour Baths", era=4, floors=1, shape=affinity.rotate(unary_union([box(2330, 938, 2392, 943), box(2330, 958, 2392, 963), box(2330, 938, 2335, 963), box(2358, 938, 2362, 963), box(2387, 938, 2392, 963)]), -17, origin=(2360, 950))),
    dict(name="Lighthouse", era=1, floors=7, shape=Point(3132, 392).buffer(7)),
]
LANDMARK = unary_union([l["shape"] for l in LANDMARKS])

# ---------------------------------------------------------------- the rest of the streets, each part of the city by its own rule

QUARTERS = [
    dict(name="Old Town", kind="old", era=0, area=Polygon([p for p in WALL.coords] + [(1978, 1080), (1590, 1160), (1210, 1290)])),
    dict(name="Ropewalk", kind="ours", era=1, area=OURS),
    dict(name="Newfields", kind="grid", era=1, angle=-5.6, pitch=(118, 84), width=15, at=(1040, 2250), area=Polygon([(1050, 1330), (1062, 1560), (1130, 1745), (1300, 1880), (1530, 1938), (1790, 1905), (1995, 1770), (2110, 1690), (2560, 1660), (2680, 1700), (2900, 1790), (2930, 2060), (2700, 2240), (2560, 2800), (1160, 2800), (1070, 2400), (900, 2160), (905, 2000)])),
    dict(name="Westhill", kind="hill", era=1, area=Polygon([(-170, 1040), (300, 1030), (560, 1120), (760, 1240), (900, 1345), (820, 1600), (800, 1900), (880, 2170), (1060, 2420), (1150, 2800), (-170, 2800)])),
    dict(name="Orchard End", kind="garden", era=2, area=Polygon([(-170, -170), (900, -170), (960, 300), (1000, 800), (1000, 1320), (880, 1320), (560, 1100), (300, 1010), (-170, 950)])),
    dict(name="Overwater", kind="grid", era=1, angle=14, pitch=(96, 70), width=13, at=(1500, 700), area=Polygon([(960, 300), (1000, 1360), (1270, 1190), (1690, 1050), (2060, 990), (2330, 910), (2420, 560), (2330, 380), (1400, 330)])),
    dict(name="Southfield", kind="slabs", era=3, angle=14, pitch=(210, 170), width=14, at=(1400, 330), area=Polygon([(900, -170), (960, 310), (1400, 340), (2330, 400), (2420, 420), (2690, -170)])),
    dict(name="The Slips", kind="new", era=4, angle=-20, pitch=(92, 78), width=14, at=(2560, 540), area=Polygon([(2330, 910), (2420, 560), (2330, 400), (2420, 420), (2690, -170), (2990, -170), (3050, 380), (2790, 690), (2480, 870)])),
    dict(name="The Docks", kind="works", era=2, angle=-4, pitch=(190, 120), width=14, at=(3010, 740), area=Polygon([(2800, 850), (2776, 1210), (2780, 1520), (2850, 1640), (2985, 1680), (3060, 1165), (3780, 1160), (3780, 430), (3170, 400), (2990, 640)])),
    dict(name="Saltmarsh", kind="rows", era=2, angle=4, pitch=(150, 58), width=11, at=(3060, 1360), area=Polygon([(2985, 1650), (3060, 1175), (3780, 1160), (3780, 1840), (3200, 1730), (2985, 1680)])),
    dict(name="Northfield", kind="slabs", era=3, angle=4, pitch=(220, 180), width=14, at=(2900, 2060), area=Polygon([(2900, 1790), (3200, 1790), (3780, 1880), (3780, 2800), (2560, 2800), (2700, 2230), (2920, 2060)])),
]


def quarter_at(point):
    for q in QUARTERS:
        if q["area"].contains(point):
            return q
    return min(QUARTERS, key=lambda q: q["area"].distance(point))


def lattice(quarter):
    (a, b), at = quarter["pitch"], quarter["at"]
    lines, far = [], 2600
    for k in range(-40, 40):
        lines.append(LineString([(at[0] - far, at[1] + k * b), (at[0] + far, at[1] + k * b)]))
        lines.append(LineString([(at[0] + k * a, at[1] - far), (at[0] + k * a, at[1] + far)]))
    return [affinity.rotate(l, quarter["angle"], origin=at) for l in lines]


def split_old(face, depth=0):
    if face.area < 4300 or depth > 9:
        return []
    for _ in range(70):
        made = cut_old(face, depth)
        if made is None:
            continue
        lines, pieces = made
        return lines + [l for piece in pieces for l in split_old(piece, depth + 1)]
    return []


def cut_old(face, depth):
    """One lane through a block of the old town, or nothing when the halves would come out too thin."""
    frame = face.minimum_rotated_rectangle
    c = list(frame.exterior.coords)
    long, short = (c[0], c[1]), (c[1], c[2])
    if math.dist(*long) < math.dist(*short):
        long, short = short, long
    if math.dist(*long) < 76:
        return None
    t = random.uniform(.3, .7)
    m = (long[0][0] + (long[1][0] - long[0][0]) * t, long[0][1] + (long[1][1] - long[0][1]) * t)
    way = math.atan2(short[1][1] - short[0][1], short[1][0] - short[0][0]) + random.uniform(-.45, .45)
    d = (math.cos(way), math.sin(way))
    bow = random.uniform(-9, 9)
    side = (-d[1], d[0])
    cut = LineString(smooth([(m[0] - d[0] * 600, m[1] - d[1] * 600), (m[0] + side[0] * bow, m[1] + side[1] * bow), (m[0] + d[0] * 600, m[1] + d[1] * 600)]))
    made = [l for l in parts(cut.intersection(face), "LineString")]
    pieces = list(polygonize(unary_union([face.exterior, *made])))
    if len(pieces) < 2 or any(p.area < 1500 or 4 * math.pi * p.area / p.length ** 2 < .42 for p in pieces):
        return None
    return [(l, 8 if depth < 3 else 6) for l in made], pieces


def roads_of(quarter, faces):
    kind, out = quarter["kind"], []
    if kind in ("grid", "slabs", "works", "rows", "new"):
        bars = lattice(quarter)
        for face in faces:
            for bar in bars:
                for piece in parts(bar.intersection(face), "LineString"):
                    if piece.length > 34:
                        out.append((piece, quarter["width"]))
    if kind == "old":
        for face in faces:
            out += split_old(face)
    if kind == "hill":
        winding = [l for level in (9, 15, 22, 30, 39, 49) for l in contour(level)]
        spokes = [LineString(smooth([(400 + math.cos(a) * r, 1960 + math.sin(a) * r * 1.1) for r, a in ((190, t), (330, t + .1), (480, t + .02), (700, t + .12), (1200, t + .05))])) for t in np.arange(.2, 6.3, .62)]
        for face in faces:
            for bar in winding + spokes:
                out += [(p, 10) for p in parts(bar.intersection(face), "LineString") if p.length > 50]
    if kind == "garden":
        heart = (480, 640)

        def bend(r, t):
            loose = min(1, max(0, r - 150) / 300)
            return 1 + loose * (.11 * math.sin(2 * t + .8) + .07 * math.sin(3 * t + 2) + .04 * math.sin(5 * t))
        rounds = [LineString([(heart[0] + math.cos(t) * r * bend(r, t) * 1.12, heart[1] + math.sin(t) * r * bend(r, t)) for t in np.linspace(0, 2 * math.pi, 90)]) for r in (76, 150, 226, 304, 384, 466, 550, 640)]
        spokes = []
        for k in range(8):
            t = k * math.pi / 4 + .2
            spokes.append(LineString([(heart[0] + math.cos(t) * 76, heart[1] + math.sin(t) * 70), (heart[0] + math.cos(t) * 700, heart[1] + math.sin(t) * 640)]))
            spokes.append(LineString([(heart[0] + math.cos(t + .39) * 270, heart[1] + math.sin(t + .39) * 246), (heart[0] + math.cos(t + .39) * 700, heart[1] + math.sin(t + .39) * 640)]))
        for face in faces:
            for bar in rounds + spokes:
                out += [(p, 10) for p in parts(bar.intersection(face), "LineString") if p.length > 40]
    return out


HELD = unary_union([WATER.buffer(4), PARK.buffer(4), YARDS.buffer(4), LANDMARK.buffer(9), *[s["shape"] for s in SQUARES]])
main = unary_union([s["line"] for s in streets])
taken = Polygon()
for q in QUARTERS:
    q["land"] = make_valid(q["area"].buffer(0).difference(taken))
    taken = taken.union(q["area"].buffer(0))
    if q["kind"] == "ours":
        continue
    free = make_valid(q["land"].difference(unary_union([WATER.buffer(2), PARK.buffer(2), YARDS.buffer(2)])))
    faces = [g for g in polygonize(unary_union([main, *[r for g in parts(free) for r in [g.exterior, *g.interiors]]])) if free.contains(g.representative_point()) and g.area > 900]
    for line, width in roads_of(q, faces):
        streets += [dict(name="", kind="street" if width > 9 else "lane", width=width, line=piece, quarter=q["name"]) for piece in parts(line.difference(HELD), "LineString") if piece.length > 24]
seams = [dict(name="", kind="street", width=12, line=piece) for q in QUARTERS if q["kind"] not in ("old", "ours") for piece in parts(make_valid(q["land"]).boundary.difference(unary_union([HELD, main.buffer(38)])), "LineString") if piece.length > 60]
for seam in seams:
    if not any(seam["line"].buffer(20).contains(s["line"]) for s in streets if s["line"].length > 60 and s["line"].distance(seam["line"]) < 1 and s.get("seam")):
        streets.append(dict(seam, seam=True))

BRIDGES = [piece for s in streets for piece in parts(s["line"].intersection(RIVER_BED), "LineString") if s["name"]]

# ---------------------------------------------------------------- blocks

paved = unary_union([s["line"].buffer(s["width"] / 2, cap_style="flat", join_style="mitre") for s in streets])
land = OUTER.difference(unary_union([paved, WATER.buffer(9), RAILWAY.buffer(3), PARK, *[s["shape"] for s in SQUARES]]))
blocks = []
for shape in parts(make_valid(land)):
    shape = shape.simplify(.6)
    if shape.area < 260 or shape.buffer(-5).is_empty:
        continue
    p = shape.representative_point()
    q = quarter_at(p)
    blocks.append(dict(shape=shape, quarter=q["name"], kind=q["kind"], era=q["era"]))

SCHOOL = Point(2697, 1345)
OUR_BLOCK = Point(2240, 1330)
buildings, trees, greens, courts, YARDS_BEHIND, walls, things = [], [], [], [], [], [], []
HERE = (2242, 1330)
YARD = box(HERE[0] - 19.7, HERE[1] - 15.5, HERE[0] + 19.7, HERE[1] + 15.5)
OUR_HOUSES = [
    (-32, -28.9, -19.8, -15.5, 5, ""), (-19.8, -28.9, -12.4, -15.5, 4, ""), (-12.4, -28.9, -5, -15.5, 5, ""), (-5, -28.9, 7.9, -15.5, 5, ""), (7.9, -28.9, 15.3, -15.5, 4, ""), (15.3, -28.9, 23, -15.5, 5, ""), (23, -28.9, 30.7, -15.5, 4, ""),
    (-32, 15.5, -19.8, 27.7, 4, ""), *[(-19.8 + 7.92 * i, 15.5, -11.88 + 7.92 * i, 27.7, [4, 3, 4, 3, 4][i], "") for i in range(5)], (19.8, 15.5, 30.7, 27.7, 4, ""),
    *[(-31.9, -15.5 + 7.75 * i, -19.7, -7.75 + 7.75 * i, [4, 5, 4, 4][i], "") for i in range(4)],
    *[(19.7, -15.5 + 7.75 * i, 30.7, -7.75 + 7.75 * i, 4, "") for i in range(4)],
]
FRONTS = {}


def cut_corners(shape, by):
    cut = shape.buffer(-by, join_style="mitre", mitre_limit=8).buffer(by, join_style="bevel")
    return max(parts(cut), key=lambda g: g.area) if not cut.is_empty else shape


def ring_of(block, depth, parcel, inside=None):
    """Cuts a band along the edge of a block into parcels, each with its own front."""
    if block.geom_type != "Polygon":
        made = [ring_of(g, depth, parcel) for g in parts(block)]
        return [p for m in made for p in m[0]], unary_union([m[1] for m in made])
    core = inside if inside is not None else block.buffer(-depth, join_style="mitre")
    if core.area < 170:
        core = Polygon()
    band = block.difference(core)
    corners = list(block.simplify(1.2).exterior.coords)
    cuts = []
    for a, b in zip(corners, corners[1:]):
        length = math.dist(a, b)
        if length < 5:
            continue
        way = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        inward = (-way[1], way[0])
        if not block.contains(Point((a[0] + b[0]) / 2 + inward[0] * 3, (a[1] + b[1]) / 2 + inward[1] * 3)):
            inward = (way[1], -way[0])
        spare = min(depth, length / 2)
        room = length - 2 * spare
        n = max(1, round(room / parcel))
        stops = [spare + room * k / n + (random.uniform(-.14, .14) * parcel if 0 < k < n else 0) for k in range(n + 1)] if room > 4 else [length / 2]
        for s in stops:
            f = (a[0] + way[0] * s, a[1] + way[1] * s)
            cuts.append(LineString([(f[0] - inward[0] * 2.5, f[1] - inward[1] * 2.5), (f[0] + inward[0] * (depth + 2.2), f[1] + inward[1] * (depth + 2.2))]))
    pieces = [p for p in polygonize(unary_union([*[g.exterior for g in parts(band)], *[i for g in parts(band) for i in g.interiors], *cuts])) if band.buffer(.1).contains(p.representative_point())]
    pieces = [p for p in pieces if p.area > 14]
    edge = block.exterior.buffer(.25)
    for p in pieces:
        FRONTS[p.wkb] = [s for s in zip(p.exterior.coords, p.exterior.coords[1:]) if math.dist(*s) > 1.5 and edge.contains(Point((s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2))]
    return pieces, core


def add(shape, floors, era, use="homes", **more):
    for g in parts(shape):
        if g.area > (120 if era == 4 else 12):
            buildings.append(dict(shape=g, floors=floors, era=era, use=use, fronts=FRONTS.get(g.wkb, []), **more))


def plant(area, count, size=(2.6, 4.6)):
    if area.is_empty:
        return
    x0, y0, x1, y1 = area.bounds
    done = tries = 0
    while done < count and tries < count * 12:
        tries += 1
        p = Point(random.uniform(x0, x1), random.uniform(y0, y1))
        if area.contains(p):
            trees.append((p.x, p.y, random.uniform(*size)))
            done += 1


def back_of(p, core):
    """The longest straight wall of a parcel that looks into the block, from one neighbour to the other."""
    lines = [LineString(ends) for l in parts(p.exterior.intersection(core.boundary.buffer(.3)).simplify(.4), "LineString") for ends in zip(l.coords, l.coords[1:])]
    return max(lines, key=lambda l: l.length, default=None)


def shares(core, parcels, depth):
    """What of the land behind the houses belongs to whom: all that is nearer to their back wall than to any other, up to a depth. The rest is for everybody."""
    spots, owners = [], []
    for i, p in enumerate(parcels):
        line = back_of(p, core)
        if line is None or line.length < 7:
            continue
        for at in np.arange(.6, line.length, 1.5):
            spots.append(line.interpolate(at))
            owners.append((i, line))
    if len(spots) < 3:
        return [], core
    index, cells = STRtree(spots), {}
    for cell in voronoi_polygons(MultiPoint(spots), extend_to=core.buffer(20)).geoms:
        for k in index.query(cell, predicate="contains"):
            cells.setdefault(owners[k][0], (owners[k][1], []))[1].append(cell)
    plots = []
    for i, (line, own) in sorted(cells.items()):
        land = unary_union(own).intersection(core).intersection(line.buffer(depth, cap_style="flat"))
        land = max(parts(land), key=lambda g: g.area, default=None)
        if land is not None and land.area > 25:
            walls.append(land.exterior)
            plots.append((parcels[i], line, land.simplify(.2)))
    common = core.difference(unary_union([land for _, _, land in plots]).buffer(.3)).buffer(-1.5).buffer(1.5)
    return plots, common


def backs(core, parcels, era, chance, depth=19):
    """Everything behind the houses of a block: paved yards at their doors, back buildings against the walls between neighbours, gardens with what people need there, and a green for all in the middle."""
    plots, common = shares(core, parcels, depth)
    built = []
    for p, line, land in plots:
        (ax, ay), (bx, by) = line.coords
        way = ((bx - ax) / line.length, (by - ay) / line.length)
        inward = (-way[1], way[0]) if land.contains(Point((ax + bx) / 2 - way[1], (ay + by) / 2 + way[0])) else (way[1], -way[0])
        spot = lambda along, out: (ax + way[0] * along + inward[0] * out, ay + way[1] * along + inward[1] * out)
        block = lambda x0, x1, z0, z1: Polygon([spot(x0, z0), spot(x1, z0), spot(x1, z1), spot(x0, z1)])
        turn = math.degrees(math.atan2(way[1], way[0]))
        yard = land.intersection(line.buffer(random.uniform(4.2, 6), cap_style="flat"))
        made = []
        if line.length > 13.5 and random.random() < chance:
            wing = block(0, 8.6, -.4, random.uniform(10, 15))
            if land.buffer(.7).contains(wing) and all(wing.distance(o) > 7 for o in built):
                add(wing.difference(p), random.choice([2, 3, 3]), era, "homes", is_back=True)
                made.append(wing)
                yard = yard.union(land.intersection(block(8.6, 12.6, 0, 16)))
        if not made and random.random() < .22:
            shop = block(line.length - 7.5, line.length - .2, depth - 6.2, depth - .4)
            if land.buffer(.6).contains(shop):
                add(shop, 1, 2, "works", is_back=True)
                made.append(shop)
                yard = yard.union(land.intersection(block(line.length - 5, line.length - 2, 0, depth - 6)))
        built += made
        solid = unary_union(made) if made else Polygon()
        (courts if random.random() < .6 else YARDS_BEHIND).append(yard.difference(solid))
        garden = land.difference(unary_union([yard, solid.buffer(.4)])).buffer(-.35)
        if garden.area > 12:
            greens.append(garden.buffer(.35))
            furnish(garden, spot, line.length, turn)
        furnish_yard(yard.difference(solid).buffer(-.3), spot, line.length, turn)
    for g in parts(common):
        shared(g)


def shared(green):
    """A green for everybody in a block: a path all around and across it, a playground, beds to share, and trees."""
    if green.area < 160:
        greens.append(green)
        return
    c = list(green.minimum_rotated_rectangle.exterior.coords)
    ends = sorted(zip(c, c[1:]), key=lambda s: math.dist(*s))
    long = LineString([tuple(np.mean(ends[0], axis=0)), tuple(np.mean(ends[1], axis=0))])
    turn = math.degrees(math.atan2(long.coords[1][1] - long.coords[0][1], long.coords[1][0] - long.coords[0][0]))
    around = unary_union([LineString(g.exterior.coords) for g in parts(green.buffer(-3.4).simplify(.5))])
    across = [long.parallel_offset(at) for at in ((-11, 11) if green.area > 2600 else (0,))]
    cross = [affinity.rotate(long, 90, origin=long.interpolate(at, normalized=True)) for at in ((.3, .7) if green.area > 1500 else (.5,))]
    inner = green.buffer(-3.4)
    paths = unary_union([around.buffer(.9, join_style="mitre"), *[l.intersection(inner).buffer(.8, cap_style="flat") for l in [*across, *cross] if not inner.is_empty]]).intersection(green)
    YARDS_BEHIND.append(paths)
    beds = sorted(parts(green.difference(paths).buffer(-.5)), key=lambda g: -g.area)
    greens.append(green.difference(paths))
    for k, bed in enumerate(beds):
        if bed.area < 40:
            continue
        inside = bed.buffer(-1.2)
        if inside.is_empty:
            continue
        kind = ["play", "beds", "trees", "rest"][k % 4] if len(beds) > 1 else random.choice(["play", "beds", "rest"])
        if kind == "play":
            sand = inside.representative_point().buffer(5).intersection(inside)
            YARDS_BEHIND.append(sand)
            for _ in range(6):
                put(random.choice(["swing", "swing", "bench"]), random_in(sand), turn, sand)
        elif kind == "beds":
            x0, y0, x1, y1 = affinity.rotate(inside, -turn, origin=(0, 0)).bounds
            for x in np.arange(x0 + 2, x1, 4.1):
                for y in np.arange(y0 + 1.2, min(y1, y0 + 13), 2.2):
                    put("bed", affinity.rotate(Point(x, y), turn, origin=(0, 0)), turn, inside)
            put("shed", random_in(inside), turn, inside)
        elif kind == "rest":
            for what in ("table", "bench", "bench", "table", "washing", "washing", "shrub", "shrub"):
                put(what, random_in(inside), turn, inside)
        plant(inside, max(1, int(bed.area / (70 if kind == "trees" else 190))), (2.4, 4.4))
    for l in [*across, *cross]:
        for at in (.25, .5, .75):
            p = l.interpolate(at, normalized=True)
            if inner.contains(p):
                put("bench", Point(p.x + 1.6 * math.sin(math.radians(turn)), p.y - 1.6 * math.cos(math.radians(turn))), turn)


def random_in(shape):
    x0, y0, x1, y1 = shape.bounds
    for _ in range(60):
        p = Point(random.uniform(x0, x1), random.uniform(y0, y1))
        if shape.contains(p):
            return p
    return shape.representative_point()


SIZE = dict(shed=(2.6, 2), bed=(3.2, 1.3), washing=(3, 1), bench=(1.8, .8), table=(2.2, 2.2), swing=(3, 1.6), bins=(2.2, .9), bikes=(2.4, 1.6), wood=(2, .8), shrub=(1, 1))


def put(what, at, turn, within=None):
    w, d = SIZE[what]
    foot = affinity.rotate(box(at.x - w / 2, at.y - d / 2, at.x + w / 2, at.y + d / 2), turn, origin=(at.x, at.y))
    if within is not None and not within.contains(foot) or any(foot.intersects(things[k]["foot"]) for k in range(max(0, len(things) - 14), len(things))):
        return False
    things.append(dict(what=what, at=(at.x, at.y), turn=turn, foot=foot.buffer(.25)))
    return True


def furnish(garden, spot, wide, turn):
    """A garden is worked: beds in rows, a shed at the end, a line to dry washing, one tree."""
    for out in (17.2, 15.5):
        if put("shed", Point(spot(random.choice([1.9, wide - 1.9]), out)), turn, garden):
            break
    for k in range(random.choice([0, 1, 2, 3, 4])):
        put("bed", Point(spot(wide * .3 + (k % 2) * 3.7, 8.5 + (k // 2) * 2.1)), turn, garden)
    if random.random() < .6:
        put("washing", Point(spot(random.uniform(2.5, max(2.6, wide - 2.5)), random.uniform(7, 10))), turn, garden)
    for what in random.sample(["bench", "table", "swing", "shrub", "shrub", "wood"], 3):
        put(what, random_in(garden), turn, garden)
    if random.random() < .75:
        p = random_in(garden.buffer(-1) if garden.buffer(-1).area > 3 else garden)
        trees.append((p.x, p.y, random.uniform(1.5, 2.6)))


def furnish_yard(yard, spot, wide, turn):
    if yard.is_empty:
        return
    put("bins", Point(spot(random.uniform(1.6, max(1.7, wide - 1.6)), .8)), turn, yard)
    for what in random.sample(["bikes", "wood", "shrub", "bench", "shrub"], 2):
        put(what, Point(spot(random.uniform(1.5, max(1.6, wide - 1.5)), random.uniform(1, 3.4))), turn, yard)


for block in blocks:
    shape, kind, era = block["shape"], block["kind"], block["era"]
    busy = LANDMARK.buffer(5)
    if shape.intersects(LANDMARK):
        hall = shape.intersection(LANDMARK).convex_hull.buffer(11)
        gate = shape.exterior.interpolate(shape.exterior.project(hall.centroid))
        way = (gate.x - hall.centroid.x, gate.y - hall.centroid.y)
        busy = unary_union([busy, unary_union([hall, affinity.translate(hall, *way)]).convex_hull])
        rest = shape.difference(busy)
        lots = [g for g in parts(rest.buffer(-1)) if g.area > 420]
        plant(rest.buffer(-3), int(rest.area / 330))
        if any(l.get("campus") and l["shape"].intersects(shape) for l in LANDMARKS) or shape.intersection(LANDMARK).area / shape.area > .12 or kind in ("hill", "garden"):
            greens.append(shape)
            continue
        greens.append(shape.intersection(busy))
        for g in lots:
            ps, core = ring_of(g, 11, 15)
            for p in ps:
                add(p, random.choice([3, 4, 4, 5]), era)
            backs(core, ps, era, .6)
        continue
    if shape.contains(SCHOOL):
        block["use"] = "school"
        x0, y0, x1, y1 = shape.bounds
        body = shape.buffer(-5).intersection(unary_union([box(x0, 1330, x1, 1346), box(x0, 1330, x0 + 22, 1400), box(x1 - 22, 1330, x1, 1400)]))
        add(body, 4, 1, "school", name="Foundry Street School")
        plant(shape.buffer(-4).difference(body.buffer(3)), 16)
        continue
    if kind in ("grid", "ours"):
        if kind == "grid":
            shape = cut_corners(shape, 7 if block["quarter"] == "Newfields" else 4)
            block["shape"] = shape
        if shape.area < 700:
            greens.append(shape)
            plant(shape.buffer(-2), int(shape.area / 90))
            continue
        ps, core = ring_of(shape, 12.5 if kind == "grid" else 12, 19 if kind == "grid" else 16)
        if shape.contains(OUR_BLOCK):
            back = box(HERE[0] + 30.7, 1000, 2400, 1600)
            for x0, y0, x1, y1, floors, name in OUR_HOUSES:
                add(box(HERE[0] + x0, HERE[1] - y1, HERE[0] + x1, HERE[1] - y0), floors, 1, name=name, is_ours=True)
            ours = [p for p in ps if p.intersection(back).area > 60]
            for p in ours:
                add(p.intersection(back), random.choice([4, 5, 5]), 1)
            core = core.intersection(back)
            shed = affinity.rotate(box(2290, 1322, 2312, 1330), -3)
            add(shed, 1, 2, "works", is_back=True, is_ours=True)
            greens.append(YARD)
            backs(core.difference(shed.buffer(1)), ours, 1, 0, 14)
            trees.append((*HERE, 6.4))
        for p in [] if shape.contains(OUR_BLOCK) else ps:
            floors = random.choice([4, 5, 5, 5, 6] if block["quarter"] != "Overwater" else [3, 4, 4, 5])
            when = era if random.random() > .12 else random.choice([2, 3, 4])
            add(p, floors, when)
        if shape.contains(OUR_BLOCK):
            block["use"] = "ours"
            continue
        backs(core, ps, era, .7 if kind == "ours" or block["quarter"] == "Overwater" else .4)
    elif kind == "old":
        ps, core = ring_of(shape, 12, 10)
        for p in ps:
            add(p, random.choice([2, 3, 3, 4]), 0 if random.random() > .15 else 1)
        backs(core, ps, 0, .25, 15)
    elif kind == "new":
        ps, core = ring_of(cut_corners(shape.buffer(-3), 3), 14, 34)
        for i, p in enumerate(ps):
            if random.random() < .8:
                add(p, random.choice([5, 6, 7, 7, 9]), 4)
        greens.append(core)
        plant(core.buffer(-3), int(core.area / 230))
    elif kind == "rows":
        ps, core = ring_of(shape.buffer(-3), 8.5, 27)
        for p in ps:
            add(p, 2, 2)
        greens.append(shape.difference(core))
        backs(core, ps, 2, 0, 17)
    elif kind in ("hill", "garden"):
        greens.append(shape)
        inner = shape.buffer(-6)
        for g in parts(inner):
            edge = g.simplify(1).exterior
            step, at = (31 if kind == "hill" else 23), 8
            placed = []
            while at < edge.length - 8:
                a, b = edge.interpolate(at), edge.interpolate(at + 1)
                way = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
                w, d = (random.uniform(12, 17), random.uniform(11, 14)) if kind == "hill" else (random.uniform(13, 16), 9)
                home = affinity.rotate(box(-w / 2, 1, w / 2, 1 + d), way, origin=(0, 0))
                for flip in (1, -1):
                    h = affinity.translate(home if flip == 1 else affinity.rotate(home, 180, origin=(0, 0)), a.x, a.y)
                    if g.buffer(.5).contains(h) and not any(h.distance(o) < 3.5 for o in placed):
                        placed.append(h)
                        add(h, 2 if kind == "garden" else random.choice([2, 3, 3]), era if random.random() > .2 else 3)
                        break
                at += step * random.uniform(.9, 1.15)
            free = g.difference(unary_union(placed).buffer(3)) if placed else g
            plant(free, int(free.area / (210 if kind == "hill" else 260)))
    elif kind == "slabs":
        greens.append(shape)
        inner, turn = shape.buffer(-10), random.choice([0, 90])
        if inner.is_empty:
            continue
        q = next(q for q in QUARTERS if q["name"] == block["quarter"])
        c, placed = inner.centroid, []
        for i in range(-6, 7):
            for j in range(-6, 7):
                x, y = c.x + i * 84, c.y + j * 46
                slab = affinity.rotate(box(x - 34, y - 6, x + 34, y + 6), q["angle"] + turn, origin=c)
                if inner.contains(slab):
                    placed.append(slab)
                    add(slab, random.choice([5, 5, 5, 9]), 3)
        for i in range(-6, 7):
            for j in range(-6, 7):
                tower = affinity.rotate(box(c.x + i * 60 - 11, c.y + j * 60 - 11, c.x + i * 60 + 11, c.y + j * 60 + 11), q["angle"], origin=c)
                if inner.contains(tower) and not any(tower.distance(o) < 24 for o in placed) and random.random() < .5:
                    placed.append(tower)
                    add(tower, random.choice([12, 14, 16]), 3)
        free = inner.difference(unary_union(placed).buffer(5)) if placed else inner
        plant(free, int(free.area / 330), (3, 5.4))
    elif kind == "works":
        def sheds(lot, depth=0):
            frame = lot.minimum_rotated_rectangle
            c = list(frame.exterior.coords)
            long, short = (c[0], c[1]), (c[1], c[2])
            if math.dist(*long) < math.dist(*short):
                long, short = short, long
            if math.dist(*long) > 95 and depth < 4:
                t = random.uniform(.4, .6)
                m = (long[0][0] + (long[1][0] - long[0][0]) * t, long[0][1] + (long[1][1] - long[0][1]) * t)
                d = (short[1][0] - short[0][0], short[1][1] - short[0][1])
                cut = LineString([(m[0] - d[0] * 2, m[1] - d[1] * 2), (m[0] + d[0] * 2, m[1] + d[1] * 2)])
                for piece in polygonize(unary_union([lot.exterior, cut])):
                    sheds(piece, depth + 1)
                return
            body = lot.buffer(-7, join_style="mitre")
            if body.area > 300 and random.random() < .86:
                add(body.intersection(body.minimum_rotated_rectangle), random.choice([2, 2, 3]), random.choice([1, 2, 2, 3]), "works")
        for g in parts(shape.buffer(-2)):
            sheds(g)

for l in LANDMARKS:
    for g in parts(l["shape"]):
        buildings.append(dict(shape=g, floors=l["floors"], era=l["era"], use="public", name=l["name"]))

for p in PARKS:
    count = int(p["shape"].area / (150 if p["name"] not in ("The Allotments",) else 700))
    plant(p["shape"].buffer(-5).difference(unary_union([RING.buffer(18), LANDMARK.buffer(5), *[s["line"].buffer(s["width"] / 2 + 2) for s in streets if s["name"]]])), count, (3, 6))
for s in streets:
    if s["kind"] in ("boulevard", "avenue", "high"):
        inset, step, size = (2.7, 17, (1.8, 2.4)) if s["kind"] == "high" else (4.5, 13, (2.6, 3.6))
        for side in (-1, 1):
            row = s["line"].parallel_offset(s["width"] / 2 - inset, "left" if side == 1 else "right")
            for g in parts(row, "LineString"):
                for at in np.arange(6, g.length, step):
                    p = g.interpolate(at)
                    if not WATER.buffer(4).contains(p):
                        trees.append((p.x, p.y, random.uniform(*size)))

LINE_OF = {}
PLAN = dict(
    streets=streets, blocks=blocks, buildings=buildings, trees=trees, greens=greens, behind=YARDS_BEHIND, walls=walls, things=things, water=WATER.difference(ISLAND), island=ISLAND, parks=PARKS, squares=SQUARES, landmarks=LANDMARKS,
    rail=RAIL, viaduct=VIADUCT, yards=YARDS, station=STATION, quarters=QUARTERS, river=LineString(RIVER), ring=RING, ours=OURS, bridges=BRIDGES,
)

if __name__ == "__main__":
    import pickle
    pickle.dump(PLAN, open("build/plan.pickle", "wb"))
    print(len(streets), "streets", len(blocks), "blocks", len(buildings), "buildings", len(trees), "trees")

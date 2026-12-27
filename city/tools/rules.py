"""What may be built in the city, and how many people live in it."""
import math

# square metres of floor for everybody who lives in a house, with walls, stairs and shops: homes of 76 with two people each take 70 % of it
ROOM = 54


def rectangle(b):
    """The front of a building, the way from it to the yard, and how far that goes."""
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


def lawful(long, deep, floors):
    """The size a dwelling may have, or nothing where nobody may live: rooms need light, and nobody climbs more than six floors without a lift."""
    if long < 5.2 or deep < 6.6: return None
    deep = min(max(deep, 8.5), 14)
    if deep < 10.4 or long < 7.2: floors = min(floors, 4)
    return deep, floors if long >= 13.2 else min(floors, 6)


def people(b):
    p, q, _, deep = rectangle(b)
    long = math.dist(p, q)
    allowed = lawful(long, deep, b["floors"])
    return long * allowed[0] * allowed[1] / ROOM if allowed else 0

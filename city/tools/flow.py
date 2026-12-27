"""Who walks where. People go from home to other homes, work and the station, nearer places more often; the streets that gather them get the shops."""
import math, pickle, random
import networkx as nx
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
import land, rules

random.seed(3)
P = pickle.load(open("build/plan.pickle", "rb"))
lines = [s["line"] for s in P["streets"]]
net = unary_union(lines)
net = [g for g in land.parts(net, "LineString") if g.length > .5]
key = lambda p: (round(p[0] / 4), round(p[1] / 4))
nodes, edges = {}, []
for g in net:
    a, b = key(g.coords[0]), key(g.coords[-1])
    for k, p in ((a, g.coords[0]), (b, g.coords[-1])): nodes.setdefault(k, (len(nodes), p))
    if a != b: edges.append((nodes[a][0], nodes[b][0], g))
at = np.array([p for _, p in sorted(nodes.values(), key=lambda v: v[0])])
tree = cKDTree(at)
for i, j in tree.query_pairs(9):
    edges.append((i, j, LineString([at[i], at[j]])))
n = len(at)
graph = nx.Graph()
for i, j, g in edges:
    if not graph.has_edge(i, j) or graph[i][j]["w"] > g.length: graph.add_edge(i, j, w=max(g.length, .5))
whole = max(nx.connected_components(graph), key=len)
print(n, "crossings,", round(100 * len(whole) / n), "% joined")

homes = [b for b in P["buildings"] if b["use"] == "homes"]
for b in homes: b["people"] = rules.people(b)
people, work = np.zeros(n), np.zeros(n)
inside = np.array(sorted(whole)); near = cKDTree(at[inside])
for b in P["buildings"]:
    c = b["shape"].centroid
    k = inside[near.query((c.x, c.y))[1]]
    if b["use"] == "homes": people[k] += b["people"]; work[k] += b["people"] * .35
    else: work[k] += b["shape"].area * b["floors"] / (90 if b["use"] == "works" else 26)
for x, y in ((2505, 1650), (1560, 1420)): work[inside[near.query((x, y))[1]]] += 2600
rows, cols, w = zip(*[(i, j, d["w"]) for i, j, d in graph.edges(data=True)])
m = csr_matrix((w + w, (rows + cols, cols + rows)), shape=(n, n))
load = {}
total = 0
for s in inside:
    if people[s] < 1: continue
    far, last = dijkstra(m, indices=s, return_predecessors=True, limit=2400)
    pull = np.where(np.isfinite(far), work * np.exp(-far / 520), 0); pull[s] = 0
    if pull.sum() == 0: continue
    trips = people[s] * pull / pull.sum()
    order = np.argsort(-np.where(np.isfinite(far), far, -1))
    carried = trips.copy()
    for v in order:
        if not np.isfinite(far[v]) or v == s or carried[v] <= 0: continue
        u = last[v]
        load[(min(u, v), max(u, v))] = load.get((min(u, v), max(u, v)), 0) + carried[v]
        carried[u] += carried[v]
flows = [(g, load.get((min(i, j), max(i, j)), 0)) for i, j, g in edges]
print("people", round(people.sum()), "in our quarter", round(sum(b["people"] for b in homes if P["ours"].contains(b["shape"].centroid))))

busy = STRtree([g for g, _ in flows])
front = []
for b in homes:
    c = b["shape"]
    if b.get("is_back") or c.area < 60 or not b["people"]: continue
    best = 0
    for k in busy.query(c.buffer(15)):
        g, f = flows[k]
        if g.distance(c) < 13.5 and f > best: best = f
    b["passing"] = best
    front.append(b)
front.sort(key=lambda b: -b["passing"])
shops = round(people.sum() / 75)
for b in front[:shops]: b["shop"] = True
print("shops", shops, "in our quarter", sum(1 for b in front[:shops] if P["ours"].contains(b["shape"].centroid)))

TRAMS = {
    1: [("Salt Road", None), ("High Street", None), ("Abbot Street", None)],
    2: [("Ferry Road", None), ("Bridge Street", None), ("Mill Road", None)],
    3: [("Rampart Boulevard", None), ("South Bank", None)],
    4: [("Station Avenue", None), ("Station Street", None), ("Dockland Road", None), ("Orchard Avenue", None)],
    5: [("Long Avenue", None), ("Marsh Road", None)],
}
tram = {k: [s["line"] for s in P["streets"] if s["name"] in [v for v, _ in names]] for k, names in TRAMS.items()}
stops = []
for lines_ in tram.values():
    for l in lines_:
        count = max(1, round(l.length / 340))
        for k in range(count + 1):
            p = l.interpolate(k / count, normalized=True)
            if land.FRAME.contains(p) and not any(math.dist(p.coords[0], q) < 170 for q in stops): stops.append(p.coords[0])


def reach(places):
    """How far on foot from every crossing to the nearest of these places."""
    seeds = {}
    for p in places: k = inside[near.query(p)[1]]; seeds[k] = min(seeds.get(k, 1e9), math.dist(at[k], p))
    far = dijkstra(m, indices=list(seeds))
    return np.min(far + np.array(list(seeds.values()))[:, None], axis=0)


gates = [p for park in P["parks"] if park["shape"].area > 4500 for r in land.parts(park["shape"]) for p in [r.exterior.interpolate(d).coords[0] for d in np.arange(0, r.exterior.length, 40)]]
counters = [b["shape"].centroid.coords[0] for b in front[:shops]]
to_park, to_tram, to_shop = reach(gates), reach(stops), reach(counters)
share = lambda far, limit: round(100 * people[far <= limit].sum() / people.sum())
facts = dict(people=int(people.sum()), parks=share(to_park, 300), trams=share(to_tram, 400), shops=share(to_shop, 250), stops=len(stops), shop_count=shops)
top = sorted(((sum(f * g.length for g, f in flows if s["line"].buffer(3).contains(g)) / s["line"].length, s["name"]) for s in P["streets"] if s["name"]), reverse=True)
print(facts)
seen = []
for f, name in top:
    if name not in seen: seen.append(name); print(round(f), name)
    if len(seen) > 14: break
P.update(flows=flows, trams=tram, stops=stops, facts=facts)
pickle.dump(P, open("build/plan.pickle", "wb"))

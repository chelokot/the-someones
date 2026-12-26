#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct { double a[10]; } Q;
typedef struct { double cost; int from, to, stamp; } Move;
typedef struct { int *at, count, room; } List;

static int count, bodies, *corners, *stamps;
static const float *spots;
static const uint64_t *panels;
static Q *errors;
static List *round_;
static Move *heap;
static int heaped, heap_room;
static char *gone, *rim;

static void list_add(List *l, int x) {
    if (l->count == l->room) l->at = realloc(l->at, (l->room = l->room ? l->room * 2 : 8) * sizeof(int));
    l->at[l->count++] = x;
}

static const float *spot(int v, int b) { return spots + 3 * ((size_t)b * count + v); }

static void across(int a, int b, int c, int m, double *n) {
    const float *p = spot(a, m), *q = spot(b, m), *r = spot(c, m);
    double x[3], y[3];
    for (int k = 0; k < 3; k++) { x[k] = q[k] - p[k]; y[k] = r[k] - p[k]; }
    n[0] = x[1] * y[2] - x[2] * y[1]; n[1] = x[2] * y[0] - x[0] * y[2]; n[2] = x[0] * y[1] - x[1] * y[0];
}

static void plane(Q *q, const double *n, const float *p, double weight) {
    double size = sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]);
    if (size < 1e-14) return;
    double v[4] = {n[0] / size, n[1] / size, n[2] / size, 0};
    v[3] = -(v[0] * p[0] + v[1] * p[1] + v[2] * p[2]);
    for (int i = 0, k = 0; i < 4; i++) for (int j = i; j < 4; j++) q->a[k++] += weight * v[i] * v[j];
}

static double off(const Q *q, const float *p) {
    double v[4] = {p[0], p[1], p[2], 1}, sum = 0;
    for (int i = 0, k = 0; i < 4; i++) for (int j = i; j < 4; j++) sum += q->a[k++] * v[i] * v[j] * (i == j ? 1 : 2);
    return sum;
}

static int shared(int u, int v) {
    int n = 0;
    for (int i = 0; i < round_[u].count; i++) { int *f = corners + 3 * round_[u].at[i]; n += f[0] == v || f[1] == v || f[2] == v; }
    return n;
}

static void push(Move m) {
    if (heaped == heap_room) heap = realloc(heap, (heap_room = heap_room ? heap_room * 2 : 4096) * sizeof(Move));
    int i = heaped++;
    while (i && heap[(i - 1) / 2].cost > m.cost) { heap[i] = heap[(i - 1) / 2]; i = (i - 1) / 2; }
    heap[i] = m;
}

static Move pop(void) {
    Move top = heap[0], last = heap[--heaped];
    int i = 0;
    for (;;) {
        int c = 2 * i + 1;
        if (c >= heaped) break;
        if (c + 1 < heaped && heap[c + 1].cost < heap[c].cost) c++;
        if (heap[c].cost >= last.cost) break;
        heap[i] = heap[c];
        i = c;
    }
    heap[i] = last;
    return top;
}

static void consider(int u, int v) {
    if ((panels[u] & ~panels[v]) || (rim[u] && (!rim[v] || shared(u, v) != 1))) return;
    double cost = 0;
    for (int b = 0; b < bodies; b++) {
        const float *p = spot(u, b), *q = spot(v, b);
        double far = 0;
        for (int k = 0; k < 3; k++) far += (p[k] - q[k]) * (p[k] - q[k]);
        cost += off(&errors[u * bodies + b], q) + off(&errors[v * bodies + b], q) + far * far * 2e-3;
    }
    push((Move){cost, u, v, stamps[u] + stamps[v]});
}

static int allowed(int u, int v) {
    int ring[512], n = 0, common = 0;
    for (int i = 0; i < round_[u].count; i++) for (int k = 0; k < 3; k++) {
        int w = corners[3 * round_[u].at[i] + k], known = w == u || w == v;
        for (int j = 0; j < n && !known; j++) known = ring[j] == w;
        if (!known && n < 512) ring[n++] = w;
    }
    for (int j = 0; j < n; j++) {
        int meets = 0;
        for (int i = 0; i < round_[v].count && !meets; i++) { int *f = corners + 3 * round_[v].at[i]; meets = f[0] == ring[j] || f[1] == ring[j] || f[2] == ring[j]; }
        common += meets;
    }
    if (common != shared(u, v)) return 0;
    for (int i = 0; i < round_[u].count; i++) {
        int *f = corners + 3 * round_[u].at[i], g[3];
        if (f[0] == v || f[1] == v || f[2] == v) continue;
        for (int k = 0; k < 3; k++) g[k] = f[k] == u ? v : f[k];
        for (int b = 0; b < bodies; b++) {
            double was[3], now[3];
            across(f[0], f[1], f[2], b, was);
            across(g[0], g[1], g[2], b, now);
            double together = was[0] * now[0] + was[1] * now[1] + was[2] * now[2];
            double sizes = sqrt((was[0] * was[0] + was[1] * was[1] + was[2] * was[2]) * (now[0] * now[0] + now[1] * now[1] + now[2] * now[2]));
            if (together < .25 * sizes) return 0;
        }
    }
    return 1;
}

int thin(int count_, int bodies_, const float *spots_, const uint64_t *panels_, int faces, int *corners_, int wanted, double worst) {
    count = count_; bodies = bodies_; spots = spots_; panels = panels_; corners = corners_;
    stamps = calloc(count, sizeof(int)); errors = calloc((size_t)count * bodies, sizeof(Q)); round_ = calloc(count, sizeof(List));
    gone = calloc(faces, 1); rim = calloc(count, 1);
    heap = 0; heaped = heap_room = 0;
    for (int f = 0; f < faces; f++) for (int k = 0; k < 3; k++) list_add(&round_[corners[3 * f + k]], f);
    for (int f = 0; f < faces; f++) for (int b = 0; b < bodies; b++) {
        int *c = corners + 3 * f;
        double n[3];
        across(c[0], c[1], c[2], b, n);
        double area = sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) / 2;
        for (int k = 0; k < 3; k++) plane(&errors[c[k] * bodies + b], n, spot(c[0], b), area);
        for (int k = 0; k < 3; k++) {
            int u = c[k], v = c[(k + 1) % 3];
            if (shared(u, v) != 1 && panels[u] == panels[v]) continue;
            if (shared(u, v) == 1) rim[u] = rim[v] = 1;
            const float *p = spot(u, b), *q = spot(v, b);
            double e[3] = {q[0] - p[0], q[1] - p[1], q[2] - p[2]}, w[3] = {e[1] * n[2] - e[2] * n[1], e[2] * n[0] - e[0] * n[2], e[0] * n[1] - e[1] * n[0]};
            double strong = 6 * (e[0] * e[0] + e[1] * e[1] + e[2] * e[2]);
            plane(&errors[u * bodies + b], w, p, strong);
            plane(&errors[v * bodies + b], w, p, strong);
        }
    }
    for (int f = 0; f < faces; f++) for (int k = 0; k < 3; k++) { consider(corners[3 * f + k], corners[3 * f + (k + 1) % 3]); consider(corners[3 * f + (k + 1) % 3], corners[3 * f + k]); }
    int left = faces;
    while (left > wanted && heaped) {
        Move m = pop();
        if (m.cost > worst) break;
        int u = m.from, v = m.to;
        if (m.stamp != stamps[u] + stamps[v] || !shared(u, v) || !allowed(u, v)) continue;
        for (int b = 0; b < bodies; b++) for (int k = 0; k < 10; k++) errors[v * bodies + b].a[k] += errors[u * bodies + b].a[k];
        List old = round_[u];
        round_[u] = (List){0};
        for (int i = 0; i < old.count; i++) {
            int *f = corners + 3 * old.at[i];
            if (f[0] == v || f[1] == v || f[2] == v) {
                gone[old.at[i]] = 1;
                left--;
                for (int k = 0; k < 3; k++) if (f[k] != u) {
                    List *l = &round_[f[k]];
                    for (int j = 0; j < l->count; j++) if (l->at[j] == old.at[i]) { l->at[j] = l->at[--l->count]; break; }
                }
            } else {
                for (int k = 0; k < 3; k++) if (f[k] == u) f[k] = v;
                list_add(&round_[v], old.at[i]);
            }
        }
        free(old.at);
        stamps[u] += 1 << 20;
        stamps[v]++;
        for (int i = 0; i < round_[v].count; i++) for (int k = 0; k < 3; k++) {
            int w = corners[3 * round_[v].at[i] + k];
            if (w != v) { consider(w, v); consider(v, w); }
        }
    }
    int n = 0;
    for (int f = 0; f < faces; f++) if (!gone[f]) memmove(corners + 3 * n++, corners + 3 * f, 3 * sizeof(int));
    for (int v = 0; v < count; v++) free(round_[v].at);
    free(stamps); free(errors); free(round_); free(gone); free(rim); free(heap);
    return n;
}

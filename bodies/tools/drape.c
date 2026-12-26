#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z; } V;

static V sub(V a, V b) { return (V){a.x - b.x, a.y - b.y, a.z - b.z}; }
static V along(V a, V b, float s) { return (V){a.x + b.x * s, a.y + b.y * s, a.z + b.z * s}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }

#define CELLS (1 << 17)
typedef struct { float size; int count, *first, *next; const V *spots; } Grid;

static unsigned cell(int x, int y, int z) { return ((unsigned)(x * 73856093) ^ (unsigned)(y * 19349663) ^ (unsigned)(z * 83492791)) & (CELLS - 1); }

static Grid grid_new(int count, float size) { return (Grid){size, count, malloc(CELLS * sizeof(int)), malloc(count * sizeof(int)), 0}; }

static void grid_fill(Grid *g, const V *spots) {
    g->spots = spots;
    memset(g->first, -1, CELLS * sizeof(int));
    for (int i = 0; i < g->count; i++) {
        unsigned c = cell(floorf(spots[i].x / g->size), floorf(spots[i].y / g->size), floorf(spots[i].z / g->size));
        g->next[i] = g->first[c];
        g->first[c] = i;
    }
}

#define NEAR(g, p, j) \
    for (int cx = floorf((p).x / (g).size) - 1, ex = cx + 3; cx < ex; cx++) \
    for (int cy = floorf((p).y / (g).size) - 1, ey = cy + 3; cy < ey; cy++) \
    for (int cz = floorf((p).z / (g).size) - 1, ez = cz + 3; cz < ez; cz++) \
    for (int j = (g).first[cell(cx, cy, cz)]; j >= 0; j = (g).next[j])

typedef struct { int a, b; float length, give; } Thread;

#define TOUCHES 24

void drape(int count, V *spots, const V *aim, const float *pins, int links, const int *ends, const float *lengths, const float *gives,
           const int *limbs, int skins, const V *skin, const V *out, const int *skin_limbs, float gap, float grip, float thick, float gravity, float drag, int frames, int steps) {
    float dt = 1.f / 60 / steps;
    V *was = malloc(count * sizeof(V)), *speed = calloc(count, sizeof(V)), *start = malloc(count * sizeof(V)), *wall = malloc(count * sizeof(V)), *wall_out = malloc(count * sizeof(V));
    Thread *threads = malloc(links * sizeof(Thread));
    int *touch = malloc(count * TOUCHES * sizeof(int)), *touches = calloc(count, sizeof(int));
    char *walled = calloc(count, 1);
    memcpy(start, spots, count * sizeof(V));
    for (int i = 0; i < links; i++) threads[i] = (Thread){ends[2 * i], ends[2 * i + 1], lengths[i], gives[i] / (dt * dt)};
    Grid body = grid_new(skins, .025f), own = grid_new(count, thick * 1.6f);
    grid_fill(&body, skin);
    for (int frame = 0; frame < frames; frame++) for (int step = 0; step < steps; step++) {
        if (step % 5 == 0) {
            if (thick > 0) grid_fill(&own, spots);
            for (int i = 0; i < count; i++) {
                float best = .0016f, sum = 0;
                int nearest = -1;
                NEAR(body, spots[i], j) if (limbs[i] & skin_limbs[j]) { V d = sub(spots[i], skin[j]); float far = dot(d, d); if (far < best) { best = far; nearest = j; } }
                walled[i] = nearest >= 0;
                V at = {0}, way = {0};
                if (walled[i]) {
                    float wide = sqrtf(best) + .008f;
                    NEAR(body, spots[i], j) if (limbs[i] & skin_limbs[j]) {
                        V d = sub(spots[i], skin[j]); float far = sqrtf(dot(d, d));
                        if (far < wide && dot(out[j], out[nearest]) > .2f) { float w = 1 - far / wide; w *= w; at = along(at, skin[j], w); way = along(way, out[j], w); sum += w; }
                    }
                    wall[i] = (V){at.x / sum, at.y / sum, at.z / sum};
                    float size = sqrtf(dot(way, way)) + 1e-9f;
                    wall_out[i] = (V){way.x / size, way.y / size, way.z / size};
                }
                touches[i] = 0;
                if (thick > 0) NEAR(own, spots[i], j) if (j > i && touches[i] < TOUCHES) {
                    V d = sub(spots[i], spots[j]), r = sub(start[i], start[j]);
                    if (dot(d, d) < thick * thick * 2.5f && dot(r, r) > thick * thick * 2.2f) touch[i * TOUCHES + touches[i]++] = j;
                }
            }
        }
        for (int i = 0; i < count; i++) {
            was[i] = spots[i];
            speed[i].y -= gravity * dt;
            spots[i] = along(spots[i], speed[i], dt);
        }
        for (int i = 0; i < links; i++) {
            Thread t = threads[i];
            float wa = 1 - pins[t.a] * .999f, wb = 1 - pins[t.b] * .999f;
            V d = sub(spots[t.a], spots[t.b]);
            float size = sqrtf(dot(d, d)) + 1e-9f, push = (size - t.length) / (wa + wb + t.give) / size;
            spots[t.a] = along(spots[t.a], d, -push * wa);
            spots[t.b] = along(spots[t.b], d, push * wb);
        }
        for (int i = 0; i < count; i++) for (int k = 0; k < touches[i]; k++) {
            int j = touch[i * TOUCHES + k];
            V d = sub(spots[i], spots[j]);
            float far = dot(d, d);
            if (far < thick * thick && far > 1e-12f) {
                float size = sqrtf(far), push = (thick - size) * .5f / size;
                spots[i] = along(spots[i], d, push);
                spots[j] = along(spots[j], d, -push);
            }
        }
        for (int i = 0; i < count; i++) {
            if (walled[i]) {
                float high = dot(sub(spots[i], wall[i]), wall_out[i]);
                if (high < gap) {
                    float deep = gap - high;
                    spots[i] = along(spots[i], wall_out[i], deep);
                    V slid = sub(spots[i], was[i]);
                    slid = along(slid, wall_out[i], -dot(slid, wall_out[i]));
                    float far = sqrtf(dot(slid, slid)) + 1e-12f;
                    spots[i] = along(spots[i], slid, -fminf(1, grip * deep / far));
                }
            }
            if (pins[i] > 0) {
                float hold = pins[i] >= .999f ? 1 : pins[i] * pins[i] * .02f;
                spots[i] = along(spots[i], sub(aim[i], spots[i]), hold);
            }
            speed[i] = sub(spots[i], was[i]);
            float keep = (1 - drag * dt) / dt, size = sqrtf(dot(speed[i], speed[i])) / dt;
            if (size > 2) keep *= 2 / size;
            speed[i] = (V){speed[i].x * keep, speed[i].y * keep, speed[i].z * keep};
        }
    }
    free(was); free(speed); free(start); free(wall); free(wall_out); free(threads); free(touch); free(touches); free(walled);
    free(body.first); free(body.next); free(own.first); free(own.next);
}

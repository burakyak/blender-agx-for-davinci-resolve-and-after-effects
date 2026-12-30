// SPDX-License-Identifier: GPL-3.0-or-later
// Runs the DCTL on the CPU: dctl_host <in.f32> <out.f32> <cube> <look> <exposure> <output>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
struct float3 { float x, y, z; };
static float3 make_float3(float x, float y, float z) { return {x, y, z}; }
#define __DEVICE__ static
#define __CONSTANT__ static const
#define _powf powf
#define _log2f log2f
#define _floorf floorf
#define _fmaxf fmaxf
#define _fminf fminf
static float _clampf(float x, float a, float b) { return fminf(fmaxf(x, a), b); }
static std::vector<float3> table;
static float3 lookup(float r, float g, float b)
{
    // Only exact table points may be asked for.
    int i[3]; float p[3] = {r * 56, g * 56, b * 56};
    for (int k = 0; k < 3; k++) { i[k] = (int)lroundf(p[k]); if (fabsf(p[k] - i[k]) > 1e-4f || i[k] < 0 || i[k] > 56) { puts("OFF GRID"); exit(2); } }
    return table[i[0] + 57 * i[1] + 3249 * i[2]];
}
#define APPLY_LUT(r, g, b, name) lookup(r, g, b)
#define DEFINE_UI_PARAMS(...)
enum { LOOK_NONE, LOOK_PUNCHY, LOOK_GREYSCALE, LOOK_VERY_HIGH, LOOK_HIGH, LOOK_MEDIUM_HIGH, LOOK_MEDIUM_LOW, LOOK_LOW, LOOK_VERY_LOW };
enum { OUTPUT_SRGB, OUTPUT_GAMMA24 };
static int p_Look, p_Output; static float p_Exposure;
#define DEFINE_ACES_PARAM(...)
#include BODY
int main(int, char** a)
{
    p_Look = atoi(a[4]); p_Exposure = (float)atof(a[5]); p_Output = atoi(a[6]);
    std::ifstream c(a[3]); std::string line;
    while (std::getline(c, line)) { std::istringstream s(line); float3 v; if (s >> v.x >> v.y >> v.z) table.push_back(v); }
    if (table.size() != 57 * 57 * 57) { puts("BAD TABLE"); return 3; }
    FILE* f = fopen(a[1], "rb"); FILE* o = fopen(a[2], "wb"); float v[3];
    while (fread(v, 4, 3, f) == 3) { float3 r = transform(1, 1, 0, 0, v[0], v[1], v[2]); fwrite(&r, 4, 3, o); }
    fclose(f); fclose(o);
}

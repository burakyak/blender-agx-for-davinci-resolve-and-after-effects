    // Linear E-Gamut to the display, through Blender's own table. This has to stand
    // in transform(): Resolve does not know APPLY_LUT in any other function.
    float r = _clampf(log_encode(c.x), 0.0f, 1.0f) * CUBE_LAST;
    float g = _clampf(log_encode(c.y), 0.0f, 1.0f) * CUBE_LAST;
    float b = _clampf(log_encode(c.z), 0.0f, 1.0f) * CUBE_LAST;
    float r0 = _fminf(_floorf(r), CUBE_LAST - 1.0f);
    float g0 = _fminf(_floorf(g), CUBE_LAST - 1.0f);
    float b0 = _fminf(_floorf(b), CUBE_LAST - 1.0f);
    float fr = r - r0;
    float fg = g - g0;
    float fb = b - b0;

    // Tetrahedral interpolation, as in Blender. The table is only read at its
    // exact points, so the LUT interpolation setting of the project is no matter.
    float hi = _fmaxf(fr, _fmaxf(fg, fb));
    float lo = _fminf(fr, _fminf(fg, fb));
    float mid = fr + fg + fb - hi - lo;
    float r1 = 0.0f, g1 = 0.0f, b1 = 0.0f;   // first step: the largest fraction
    float r2 = 1.0f, g2 = 1.0f, b2 = 1.0f;   // second step: all but the smallest
    if (fr >= fg && fr >= fb) r1 = 1.0f; else if (fg >= fb) g1 = 1.0f; else b1 = 1.0f;
    if (fb <= fg && fb <= fr) b2 = 0.0f; else if (fg <= fr) g2 = 0.0f; else r2 = 0.0f;

    float s = 1.0f / CUBE_LAST;
    float3 v0 = APPLY_LUT(r0 * s, g0 * s, b0 * s, AgXBase);
    float3 v1 = APPLY_LUT((r0 + r1) * s, (g0 + g1) * s, (b0 + b1) * s, AgXBase);
    float3 v2 = APPLY_LUT((r0 + r2) * s, (g0 + g2) * s, (b0 + b2) * s, AgXBase);
    float3 v3 = APPLY_LUT((r0 + 1.0f) * s, (g0 + 1.0f) * s, (b0 + 1.0f) * s, AgXBase);
    float w0 = 1.0f - hi;
    float w1 = hi - mid;
    float w2 = mid - lo;

    return make_float3(
        display_encode(v0.x * w0 + v1.x * w1 + v2.x * w2 + v3.x * lo, gamma24),
        display_encode(v0.y * w0 + v1.y * w1 + v2.y * w2 + v3.y * lo, gamma24),
        display_encode(v0.z * w0 + v1.z * w1 + v2.z * w2 + v3.z * lo, gamma24));
}

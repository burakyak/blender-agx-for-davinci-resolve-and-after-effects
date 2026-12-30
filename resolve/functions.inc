__DEVICE__ float log_encode(float x)
{
    return (_log2f(_fmaxf(x, 0.00017575f)) - LOG_MIN) / LOG_RANGE;
}

__DEVICE__ float display_encode(float x, int gamma24)
{
    x = _clampf(x, 0.0f, 1.0f);
    if (gamma24) return x;
    x = _powf(x, 2.4f);
    return x <= 0.0031308f ? 12.92f * x : 1.055f * _powf(x, 1.0f / 2.4f) - 0.055f;
}

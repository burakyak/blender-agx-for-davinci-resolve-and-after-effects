# SPDX-License-Identifier: GPL-3.0-or-later
"""Writes chart.exr (1920x1080, 40x20 patches of AgX Log) and want.csv (Blender's result)."""
import os, sys
import bpy
import numpy as np
import PyOpenColorIO as ocio
out = sys.argv[-1]
rng = np.random.default_rng(9)
rgb = np.vstack([np.repeat(np.linspace(0, 1, 100)[:, None], 3, 1),
                 np.clip(rng.normal(.45, .15, (400, 1)) + rng.normal(0, .06, (400, 3)), 0, 1),
                 rng.random((300, 3))]).astype(np.float32)
def save(name, colors):
    px = np.ones((1080, 1920, 4), np.float32)
    px[..., :3] = colors.reshape(20, 40, 3).repeat(54, 0).repeat(48, 1)
    img = bpy.data.images.new(name, 1920, 1080, alpha=False, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(px[::-1].ravel())
    img.filepath_raw, img.file_format = os.path.join(out, name + ".exr"), 'OPEN_EXR'
    img.save()


save("chart", rgb)
config = ocio.Config.CreateFromFile(os.path.join(bpy.utils.resource_path('LOCAL'), "datafiles", "colormanagement", "config.ocio"))
want = np.ascontiguousarray(rgb.copy())
config.getProcessor(ocio.DisplayViewTransform(src="AgX Log", display="sRGB", view="AgX")).getDefaultCPUProcessor().applyRGB(want)
np.savetxt(os.path.join(out, "want.csv"), np.hstack([rgb, want]), fmt="%.7f", delimiter=",")
cct = np.ascontiguousarray(rgb.copy())
config.getProcessor(ocio.ColorSpaceTransform(src="AgX Log", dst="ACEScct")).getDefaultCPUProcessor().applyRGB(cct)
np.savetxt(os.path.join(out, "acescct.csv"), cct, fmt="%.7f", delimiter=",")
save("chart_acescct", cct)
ap0 = np.ascontiguousarray(rgb.copy())
config.getProcessor(ocio.ColorSpaceTransform(src="AgX Log", dst="ACES2065-1")).getDefaultCPUProcessor().applyRGB(ap0)
np.savetxt(os.path.join(out, "ap0.csv"), ap0, fmt="%.7f", delimiter=",")
save("chart_ap0", ap0)
gamma24 = np.ascontiguousarray(rgb.copy())
config.getProcessor(ocio.DisplayViewTransform(src="AgX Log", display="Rec.1886", view="AgX")).getDefaultCPUProcessor().applyRGB(gamma24)
np.savetxt(os.path.join(out, "gamma24.csv"), gamma24, fmt="%.7f", delimiter=",")
print("PREPARED")

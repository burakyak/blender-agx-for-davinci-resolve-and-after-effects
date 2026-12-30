# SPDX-License-Identifier: GPL-3.0-or-later
"""Writes ae_in.exr, ae_in.png (AgX Log colors) and ae_want.csv (Blender's result) into the folder after --."""
import os, sys
import bpy
import numpy as np
import PyOpenColorIO as ocio

out = sys.argv[sys.argv.index("--") + 1]
W, H = 40, 20
rng = np.random.default_rng(9)
rgb = np.vstack([np.repeat(np.linspace(0, 1, 100)[:, None], 3, 1),
                 np.clip(rng.normal(.45, .15, (400, 1)) + rng.normal(0, .06, (400, 3)), 0, 1),
                 rng.random((300, 3))]).astype(np.float32)
img = bpy.data.images.new("in", W, H, alpha=False, float_buffer=True)
img.colorspace_settings.name = 'Non-Color'
px = np.ones((H, W, 4), np.float32)
px[..., :3] = rgb.reshape(H, W, 3)
img.pixels.foreach_set(px[::-1].ravel())
s = bpy.context.scene.render.image_settings
s.file_format, s.color_depth, s.color_mode, s.exr_codec = 'OPEN_EXR', '32', 'RGB', 'ZIP'
s.color_management = 'OVERRIDE'
s.linear_colorspace_settings.name = 'Non-Color'
img.filepath_raw, img.file_format = os.path.join(out, "ae_in.exr"), 'OPEN_EXR'
img.save()
# The same colors as a 16 bit PNG, which After Effects leaves as they are.
s.file_format, s.color_depth = 'PNG', '16'
img.filepath_raw, img.file_format = os.path.join(out, "ae_in.png"), 'PNG'
img.save()
img.filepath_raw = os.path.join(out, "ae_in.exr")
back = bpy.data.images.load(img.filepath_raw)
back.colorspace_settings.name = 'Non-Color'
got = np.array(back.pixels[:], np.float32).reshape(H, W, 4)[::-1, :, :3].reshape(-1, 3)
print("ROUNDTRIP", np.abs(got - rgb).max())
config = ocio.Config.CreateFromFile(os.path.join(bpy.utils.resource_path('LOCAL'), "datafiles", "colormanagement", "config.ocio"))
want = np.ascontiguousarray(got.copy())
config.getProcessor(ocio.DisplayViewTransform(src="AgX Log", display="sRGB", view="AgX")).getDefaultCPUProcessor().applyRGB(want)
np.savetxt(os.path.join(out, "ae_want.csv"), np.hstack([got, want]), fmt="%.7f", delimiter=",")

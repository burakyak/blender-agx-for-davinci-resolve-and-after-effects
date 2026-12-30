# SPDX-License-Identifier: GPL-3.0-or-later
"""After Effects against Blender: blender.exe -b --factory-startup -P tests/ae_compare.py -- <folder>"""
import sys
import bpy
import numpy as np
folder = sys.argv[-1]
want = np.loadtxt(folder + "/ae_want.csv", delimiter=",")[:, 3:].clip(0, 1)
def read(name):
    img = bpy.data.images.load(f"{folder}/{name}.png")
    img.colorspace_settings.name, img.alpha_mode = 'Non-Color', 'STRAIGHT'
    return np.array(img.pixels[:], np.float64).reshape(20, 40, 4)[::-1].reshape(-1, 4)
for kind in ("exr", "png"):
    for bits in (8, 16, 32):
        got = read(kind + str(bits))[:, :3] * (10 if bits == 32 else 1)   # 32 bit projects save PNGs at a tenth
        d = np.abs(got.clip(0, 1) - want) * 255
        print(f"RESULT {kind} {bits:2} bit: avg {d.mean():.4f} max {d.max():.4f} /255")
print("RESULT opaque", read("opaque")[0].round(4), "half", read("half")[0].round(4))

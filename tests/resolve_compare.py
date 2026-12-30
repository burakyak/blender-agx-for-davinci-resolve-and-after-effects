# SPDX-License-Identifier: GPL-3.0-or-later
"""Resolve against Blender: blender.exe -b --factory-startup -P tests/resolve_compare.py -- <folder>"""
import sys
import bpy
import numpy as np
folder = sys.argv[-1]
table = np.loadtxt(folder + "/want.csv", delimiter=",")
cct = np.loadtxt(folder + "/acescct.csv", delimiter=",").clip(0, 1)
ap0 = np.loadtxt(folder + "/ap0.csv", delimiter=",").clip(0, 1)
gamma24 = np.loadtxt(folder + "/gamma24.csv", delimiter=",").clip(0, 1)
for name in ("raw", "dctl", "cube", "acescct", "from_acescct", "aces_srgb", "aces_gamma24", "aces_input"):
    for ext in ("tif", "png"):
        img = bpy.data.images.load(f"{folder}/{name}.{ext}")
        img.colorspace_settings.name = 'Non-Color'
        px = np.array(img.pixels[:], np.float64).reshape(1080, 1920, -1)[::-1]
        got = px[27::54, 24::48, :3].reshape(-1, 3)
        want = table[:, :3] if name == "raw" else cct if name == "acescct" else ap0 if name == "aces_input" else gamma24 if name == "aces_gamma24" else table[:, 3:].clip(0, 1)
        d = np.abs(got - want) * 255
        print(f"RESULT {name} {ext} depth {img.depth} avg {d.mean():.4f} max {d.max():.4f} /255 at {d.max(1).argmax()} got {got[d.max(1).argmax()].round(4)} want {want[d.max(1).argmax()].round(4)}")

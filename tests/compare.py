# SPDX-License-Identifier: GPL-3.0-or-later
"""Compares the DCTL and the After Effects maths with Blender's own colors.

    blender.exe -b --factory-startup -P tests/compare.py -- <folder with the two test programs>
"""
import os
import subprocess
import sys
import tempfile

import bpy
import numpy as np
import PyOpenColorIO as ocio

tools = sys.argv[sys.argv.index("--") + 1]
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
color = os.path.join(bpy.utils.resource_path('LOCAL'), "datafiles", "colormanagement")
config = ocio.Config.CreateFromFile(os.path.join(color, "config.ocio"))
LOOKS = ["", "AgX - Punchy", "AgX - Greyscale", "AgX - Very High Contrast", "AgX - High Contrast",
         "AgX - Medium High Contrast", "AgX - Medium Low Contrast", "AgX - Low Contrast", "AgX - Very Low Contrast"]
print("LOOKS IN BLENDER", [n for n in config.getLookNames() if n.startswith("AgX")])

rng = np.random.default_rng(5)
grey = np.repeat(np.linspace(-.05, 1.05, 2000)[:, None], 3, 1)
near = np.clip(rng.normal(.45, .15, (60000, 1)) + rng.normal(0, .05, (60000, 3)), 0, 1)
data = np.vstack([grey, near, rng.random((60000, 3))]).astype(np.float32)

group = ocio.GroupTransform
worst = {}
with tempfile.TemporaryDirectory() as tmp:
    src = os.path.join(tmp, "in.f32")
    data.tofile(src)
    for look, name in enumerate(LOOKS):
        for output, display in enumerate(["sRGB", "Rec.1886"]):
            for ev in ([0.0, 1.5] if look == 0 else [0.0]):
                want = np.ascontiguousarray(data + np.float32(ev / (12.5260688117 + 12.47393)))
                view = ocio.LegacyViewingPipeline()
                view.setDisplayViewTransform(ocio.DisplayViewTransform(src="AgX Log", display=display, view="AgX"))
                if name:
                    view.setLooksOverrideEnabled(True)
                    view.setLooksOverride(name)
                view.getProcessor(config).getDefaultCPUProcessor().applyRGB(want)
                for tool, extra in (("AgX_Log_to_Display", [os.path.join(color, "luts", "AgX_Base_sRGB.cube")]), ("convert", [])):
                    dst = os.path.join(tmp, tool)
                    subprocess.run([os.path.join(tools, tool + ".exe"), src, dst, *extra, str(look), str(ev), str(output)], check=True)
                    got = np.fromfile(dst, np.float32).reshape(-1, 3)
                    diff = np.abs(got - np.clip(want, 0, 1)) * 255
                    print(f"RESULT {tool:10} {name or 'None':28} {display:9} ev {ev:3} avg {diff.mean():.5f} max {diff.max():.5f} /255")
                    worst[tool] = max(worst.get(tool, 0), diff.max())

    def tool(name, colors, ev=0.0, output=0):
        colors.astype(np.float32).tofile(src)
        dst = os.path.join(tmp, name)
        subprocess.run([os.path.join(tools, name + ".exe"), src, dst, os.path.join(color, "luts", "AgX_Base_sRGB.cube"), "0", str(ev), str(output)], check=True)
        return np.fromfile(dst, np.float32).reshape(-1, 3)

    def blender(transform, colors):
        out = np.ascontiguousarray(colors.astype(np.float32).copy())
        config.getProcessor(transform).getDefaultCPUProcessor().applyRGB(out)
        return out

    def report(name, got, want):
        diff = np.abs(got - want) * 255
        print(f"RESULT {name:45} avg {diff.mean():.5f} max {diff.max():.5f} /255")
        worst[name] = diff.max()

    inside = np.clip(data, 0, 1)
    cct = tool("AgX_Log_to_ACEScct", inside)
    # Up to a brightness of 16. Above it single precision has too few digits for
    # the difference of two huge numbers, in Blender too; "both" below covers all.
    sane = inside.max(1) < .66
    report("AgX Log -> ACEScct", cct[sane], blender(ocio.ColorSpaceTransform(src="AgX Log", dst="ACEScct"), inside)[sane])
    for output, display in enumerate(["sRGB", "Rec.1886"]):
        view = ocio.DisplayViewTransform(src="ACEScct", display=display, view="AgX")
        graded = (data * 1.3 - .1).astype(np.float32)   # also colors that no render has
        report(f"ACEScct -> {display}", tool("ACEScct_to_AgX_Display", graded, output=output), np.clip(blender(view, graded), 0, 1))
        direct = blender(ocio.DisplayViewTransform(src="AgX Log", display=display, view="AgX"), inside)
        report(f"both, against AgX Log -> {display}", tool("ACEScct_to_AgX_Display", cct, output=output), np.clip(direct, 0, 1))
    ap0 = tool("Blender_AgX_Log", inside)
    for name, display in (("Blender_AgX_sRGB", "sRGB"), ("Blender_AgX_Gamma_2.4", "Rec.1886")):
        direct = blender(ocio.DisplayViewTransform(src="AgX Log", display=display, view="AgX"), inside)
        report(f"ACES transforms -> {display}", tool(name, ap0), np.clip(direct, 0, 1))
    report("ACEScct, exposure +1", tool("ACEScct_to_AgX_Display", cct, ev=1.0), tool("AgX_Log_to_Display", inside, ev=1.0))
print("WORST", {k: round(float(v), 5) for k, v in worst.items()}, "OK" if max(worst.values()) < .1 else "TOO FAR")

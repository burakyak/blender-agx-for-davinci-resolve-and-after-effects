# SPDX-License-Identifier: GPL-3.0-or-later
"""
Builds the DaVinci Resolve files and the After Effects tables from the color
config of the Blender that runs this script:

    blender.exe -b --factory-startup -P generate.py

AgX Log -> decode the log -> one matrix to linear E-Gamut -> encode the log ->
Blender's own AgX_Base_sRGB.cube (57, tetrahedral) -> gamma 2.4 or sRGB.
Looks and exposure are applied to the AgX Log values first, as Blender does.
"""
import os

import bpy
import numpy as np
import PyOpenColorIO as ocio

VERSION = "1.1.1"
HERE = os.path.dirname(os.path.abspath(__file__))
COLOR = os.path.join(bpy.utils.resource_path('LOCAL'), "datafiles", "colormanagement")
LOG_MIN, LOG_MAX = -12.47393, 12.5260688117

config = ocio.Config.CreateFromFile(os.path.join(COLOR, "config.ocio"))


def run(transform, rgb):
    out = np.ascontiguousarray(np.array(rgb, dtype=np.float32))
    config.getProcessor(transform).getDefaultCPUProcessor().applyRGB(out)
    return out


def encode(x):
    return (np.log2(np.maximum(x, 2.0 ** LOG_MIN)) - LOG_MIN) / (LOG_MAX - LOG_MIN)


def matrix(src, dst, is_log):
    """The matrix between two spaces with linear light, read back from Blender."""
    lin = np.vstack([np.eye(3) * 8 + 1, np.eye(3) * .1 + .01, np.ones((1, 3))])
    out = run(ocio.ColorSpaceTransform(src=src, dst=dst), encode(lin) if is_log else lin)
    m = np.linalg.lstsq(lin, out.astype(np.float64), rcond=None)[0].T
    assert np.abs(lin @ m.T - out).max() < 1e-5
    return m


M = matrix("AgX Log", "Linear FilmLight E-Gamut", True)
AGX_TO_AP1 = matrix("AgX Log", "ACEScg", True)
AGX_TO_AP0 = matrix("AgX Log", "ACES2065-1", True)
AP0_TO_EGAMUT = matrix("ACES2065-1", "Linear FilmLight E-Gamut", False)
AP1_TO_EGAMUT = matrix("ACEScg", "Linear FilmLight E-Gamut", False)

cube_lines = [line.strip() for line in open(os.path.join(COLOR, "luts", "AgX_Base_sRGB.cube"))]
cube_lines = [line for line in cube_lines if line and (line[0].isdigit() or line[0] == '-')]
cube = np.array([line.split() for line in cube_lines], dtype=np.float32)
SIZE = round(len(cube) ** (1 / 3))
assert SIZE ** 3 == len(cube) == 57 ** 3

# Punchy is a smooth tone curve, kept as a table, and a power, kept as a formula.
tone, power = config.getLook("AgX - Punchy").getTransform()
PUNCHY_POWER = power.getPower()[0]
punchy = run(tone, np.repeat(np.linspace(0, 1, 1025)[:, None], 3, 1))[:, 0]

# --- After Effects tables ---
assets = os.path.join(HERE, "after_effects", "assets")
os.makedirs(assets, exist_ok=True)
cube.astype('<f4').tofile(os.path.join(assets, "agx_base_srgb.f32"))
punchy.astype('<f4').tofile(os.path.join(assets, "punchy.f32"))
with open(os.path.join(assets, "matrix.rs"), "w", newline="\n") as f:
    f.write("[" + ", ".join("[" + ", ".join(f"{v:.9}" for v in row) + "]" for row in M) + "]\n")
with open(os.path.join(assets, "punchy_power.rs"), "w", newline="\n") as f:
    f.write(f"{PUNCHY_POWER}\n")

# --- DaVinci Resolve DCTLs ---
def rows(m):
    r = [" + ".join(f"{v:.9f}f * v.{axis}" for v, axis in zip(row, "xyz")).replace("+ -", "- ") for row in m]
    return f"    return make_float3({r[0]},\n                       {r[1]},\n                       {r[2]});"


def read(name):
    return open(os.path.join(HERE, "resolve", name), encoding="utf-8").read()


FILES = [(name, name + ".template.dctl", "", 0) for name in ("AgX Log to Display", "AgX Log to ACEScct", "ACEScct to AgX Display")]
FILES += [("ACES Transforms/IDT/Blender AgX Log", "aces_idt.template.dctl", "", 0),
          ("ACES Transforms/ODT/Blender AgX sRGB", "aces_odt.template.dctl", "sRGB", 0),
          ("ACES Transforms/ODT/Blender AgX Gamma 2.4", "aces_odt.template.dctl", "Rec.709 gamma 2.4", 1)]
for name, template, output, gamma24 in FILES:
    text = read(template)
    for key, value in (("CUBE_LUT", read("cube.inc").strip()), ("FUNCTIONS", read("functions.inc")), ("DISPLAY", read("display.inc")),
                       ("VERSION", VERSION), ("BLENDER", bpy.app.version_string),
                       ("AGX_TO_EGAMUT", rows(M)), ("AGX_TO_AP1", rows(AGX_TO_AP1)), ("AP1_TO_EGAMUT", rows(AP1_TO_EGAMUT)),
                       ("AGX_TO_AP0", rows(AGX_TO_AP0)), ("AP0_TO_EGAMUT", rows(AP0_TO_EGAMUT)),
                       ("OUTPUT", output), ("GAMMA24", str(gamma24)),
                       ("POWER", str(PUNCHY_POWER)), ("PUNCHY", ", ".join(f"{v:.7f}f" for v in punchy)),
                       ("CUBE", "\n".join(cube_lines))):
        text = text.replace(f"@{key}@", value)
    path = os.path.join(HERE, "resolve", name + ".dctl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="\n") as f:
        f.write(text)

# --- Plain LUT, for programs that cannot run a DCTL ---
n = 65
axis = np.linspace(0, 1, n)
b, g, r = np.meshgrid(axis, axis, axis, indexing='ij')
table = run(ocio.DisplayViewTransform(src="AgX Log", display="sRGB", view="AgX"),
            np.stack([r, g, b], -1).reshape(-1, 3))
with open(os.path.join(HERE, "resolve", "AgX Log to sRGB.cube"), "w", newline="\n") as f:
    f.write(f'TITLE "AgX Log to sRGB {VERSION}"\nLUT_3D_SIZE {n}\n')
    np.savetxt(f, np.clip(table, 0, 1), fmt="%.7f")
print("GENERATED", VERSION)

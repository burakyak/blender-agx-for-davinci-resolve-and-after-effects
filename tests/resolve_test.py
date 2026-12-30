# SPDX-License-Identifier: GPL-3.0-or-later
"""Puts the DCTL and the cube on chart.exr in a throw-away Resolve project and saves stills.

    Resolve.exe -nogui                      (Studio, external scripting on "Local")
    ResolvePython.exe tests/resolve_test.py <folder made by resolve_prepare.py>
"""
import os, sys, time
api = os.path.join(os.environ["PROGRAMDATA"], r"Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting")
os.environ.setdefault("RESOLVE_SCRIPT_API", api)
os.environ.setdefault("RESOLVE_SCRIPT_LIB", r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll")
sys.path.append(os.path.join(api, "Modules"))
import DaVinciResolveScript as dvr

folder, NAME = os.path.abspath(sys.argv[1]), "claude_agx_dctl_test"
resolve = None
for _ in range(60):
    resolve = dvr.scriptapp("Resolve")
    if resolve and resolve.GetProjectManager() and resolve.GetProjectManager().GetCurrentProject():
        break
    time.sleep(2)
if not resolve:
    sys.exit("NO RESOLVE")
print("RESOLVE", resolve.GetProductName(), resolve.GetVersionString(), flush=True)
pm = resolve.GetProjectManager()
project = pm.CreateProject(NAME)
if not project:
    sys.exit("NO PROJECT")
lut_folder = os.path.join(os.environ["PROGRAMDATA"], r"Blackmagic Design\DaVinci Resolve\Support\LUT\Blender AgX")
odts = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "resolve", "ACES Transforms", "ODT")
tests = {"test_odt_srgb.dctl": "Blender AgX sRGB.dctl", "test_odt_gamma24.dctl": "Blender AgX Gamma 2.4.dctl"}
for test, odt in tests.items():
    with open(os.path.join(odts, odt)) as f, open(os.path.join(lut_folder, test), "w") as g:
        g.write(f.read().replace("DEFINE_ACES_PARAM(IS_PARAMETRIC_ACES_TRANSFORM: 0)", ""))
try:
    for key, value in (("timelineResolutionWidth", "1920"), ("timelineResolutionHeight", "1080")):
        print(key, project.SetSetting(key, value))
    for key in ("colorScienceMode", "rcmPresetMode", "colorSpaceInput", "colorSpaceTimeline", "colorSpaceOutput", "separateColorSpaceAndGamma", "videoDataLevels"):
        print("SETTING", key, "=", project.GetSetting(key))
    pool = project.GetMediaPool()
    AGX, CCT, AP0 = (os.path.join(folder, n + ".exr") for n in ("chart", "chart_acescct", "chart_ap0"))
    for chart, luts in (
            (AGX, (("raw", None), ("dctl", "AgX Log to Display.dctl"), ("cube", "AgX Log to sRGB.cube"), ("acescct", "AgX Log to ACEScct.dctl"))),
            (CCT, (("from_acescct", "ACEScct to AgX Display.dctl"),)),
            (AP0, (("aces_srgb", "test_odt_srgb.dctl"), ("aces_gamma24", "test_odt_gamma24.dctl")))):
        clips = pool.ImportMedia([{"FilePath": chart}]) or pool.ImportMedia([chart])
        timeline = pool.CreateTimelineFromClips(os.path.basename(chart), [{"mediaPoolItem": clips[0]}])
        project.SetCurrentTimeline(timeline)
        project.RefreshLUTList()
        resolve.OpenPage("color")
        time.sleep(2)
        graph = timeline.GetItemListInTrack("video", 1)[0].GetNodeGraph()
        for name, lut in luts:
            if lut:
                print("SETLUT", name, graph.SetLUT(1, "Blender AgX\\" + lut), graph.GetLUT(1))
            time.sleep(4)
            for ext in ("tif", "png"):
                print("STILL", name, ext, project.ExportCurrentFrameAsStill(os.path.join(folder, f"{name}.{ext}")), flush=True)
    # An ACES project. The scripting interface knows our input transform, but no
    # output transform of one's own (Blackmagic's samples neither). So the output
    # transforms run as plain DCTLs on ACES values above, and here only the input.
    print("ACES", project.SetSetting("colorScienceMode", "acescct"), "IDT", project.SetSetting("colorAcesIDT", "Blender AgX Log"))
    clips = pool.ImportMedia([{"FilePath": AGX}]) or pool.ImportMedia([AGX])
    project.SetCurrentTimeline(pool.CreateTimelineFromClips("aces", [{"mediaPoolItem": clips[0]}]))
    time.sleep(4)
    for ext in ("tif", "png"):
        print("STILL aces_input", ext, project.ExportCurrentFrameAsStill(os.path.join(folder, f"aces_input.{ext}")), flush=True)
finally:
    for test in tests:
        os.remove(os.path.join(lut_folder, test))
    pm.CloseProject(project)
    print("DELETED", pm.DeleteProject(NAME))
    resolve.Quit()

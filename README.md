# Blender AgX for DaVinci Resolve and After Effects

Render your animation as **AgX Log** EXR files in Blender, and get Blender's own AgX picture back in DaVinci Resolve or After Effects.

Ready-made AgX LUTs are often close, but not the same. These files are built directly from the color config that ships with Blender, and checked against it: in both programs the result stays within about 0.4 of 255 of what Blender shows.

- **DaVinci Resolve:** DCTL files, with or without ACEScct, and ACES input and output transforms
- **After Effects:** an effect for 8, 16 and 32 bit projects that warns when a project setting would change the colors
- Blender's looks (Punchy, High Contrast and so on), exposure, and sRGB or Rec.709 Gamma 2.4 output

## Install (Windows)

1. Download the zip from [Releases](https://github.com/burakyak/blender-agx-for-davinci-resolve-and-after-effects/releases/latest) and extract it.
2. Double-click `install.cmd`.

The installer finds After Effects and Resolve by itself, and asks for the folder when it cannot. Windows may ask for administrator rights, because After Effects keeps its plugins in the program folder. Run it again after installing a new version of either program. The files are not signed, so Windows may show a warning first.

<details>
<summary>Install by hand</summary>

| Files | Folder |
|---|---|
| `files/after_effects/` | `C:\Program Files\Adobe\Adobe After Effects <version>\Support Files\Plug-ins\Blender AgX` |
| `files/resolve/*.dctl` and `*.cube` | `C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\LUT\Blender AgX` |
| `files/resolve/ACES Transforms/` | `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\ACES Transforms` |

</details>

## Render from Blender

In **Output Properties > Output**, choose OpenEXR. Under **Color Management**, choose **Override** and set the color space to **AgX Log**.

## DaVinci Resolve

| Color science of the project | What to use |
|---|---|
| DaVinci YRGB, one step | `AgX Log to Display` on a node |
| DaVinci YRGB, grading in ACEScct | `AgX Log to ACEScct` on the first node, `ACEScct to AgX Display` on the last, the grade in between |
| ACEScct | Project Settings > Color Management: ACES Input Transform **Blender AgX Log**, ACES Output Transform **Blender AgX sRGB** or **Blender AgX Gamma 2.4** |

Do not use the node files in an ACES project: Resolve converts around the nodes there, and the colors come out wrong.

The controls for look, exposure and output show up when a file is used through the ResolveFX effect **DCTL**. Applied as a LUT, a file uses its defaults: no look, sRGB.

`AgX Log to sRGB.cube` is a plain LUT for places where a DCTL does not run. It is less exact: very saturated colors can be off by up to 16 of 255.

## After Effects

**Effect > Color Correction > AgX Log to Display**

After Effects treats every EXR as linear light and changes its values on import. The default setting of **Input** undoes that. If the project uses color management, tick **Preserve RGB** for the footage (Interpret Footage > Color) and set Input to **EXR with Preserve RGB on**. The notes at the bottom of the effect tell you when this is needed.

Use 16 or 32 bit. In an 8 bit project the colors shift by up to 17 of 255.

## How exact is it?

Largest difference from Blender's own result, out of 255, over test charts with grays, natural and extreme colors:

| Where | Largest difference |
|---|---|
| The math of the DCTL files and the effect, all looks | 0.09 |
| Inside Resolve, exported as TIFF | 0.37 |
| Inside After Effects, 16 and 32 bit | 0.14 |

Tested with Blender 5.3.1, DaVinci Resolve 21.2 and After Effects 2025 on Windows. Other versions may well work, but were not tried.

The ACES output transforms were tested as plain DCTL files on ACES values, because Resolve's scripting cannot select custom output transforms.

## Build it yourself

See [docs/building.md](docs/building.md).

## Credits

- [AgX](https://github.com/sobotka/AgX) was created by **Troy Sobotka**.
- [Blender's version](https://github.com/EaryChow/AgX) was developed by **Eary Chow** (Zijun Eary Zhou), **Mark Faderbauer** and **Sakari Kapanen**.
- The table and the numbers in this project come from the color config of [Blender](https://www.blender.org).
- The After Effects plugin uses the [Rust bindings](https://github.com/virtualritz/after-effects) by Adrian Eddy and Moritz Moeller.

Eary Chow also has a [Resolve version of Blender's AgX](https://github.com/EaryChow/Blender-AgX-Resolve) with controls for the picture formation itself. This project is separate and shares no code with it.

## Support

This project is free. If it saved your day, you can [buy me a coffee](https://buymeacoffee.com/burakyak). ☕

## License

[GPL-3.0-or-later](LICENSE), as the color data comes from Blender, which is distributed under the GNU GPL. Maintained by Recep Burak Yak.

This is an independent project. It is not affiliated with or endorsed by the Blender Foundation, Adobe or Blackmagic Design. Blender, After Effects and DaVinci Resolve are trademarks of their owners.

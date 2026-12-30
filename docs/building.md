# Building

Everything is generated from the color config of the installed Blender, so the repository holds no ready-made tables. The finished files are in the Releases.

**Needed:** Windows, Git Bash, Blender, Rust (MSVC) and the Visual Studio 2022 Build Tools with C++.

```bash
bash test.sh       # generates and builds everything, then compares it with Blender
bash package.sh    # puts the installer and the files into dist/ and makes a zip
```

If Blender is not in `C:\Program Files\Blender Foundation\Blender 5.3`, name it: `BLENDER="/c/.../blender.exe" bash test.sh`

## What is where

| Path | What it is |
|---|---|
| `generate.py` | Run in Blender, writes the DCTL files, the LUT and the plugin's tables. Holds the version number |
| `resolve/` | The templates of the DCTL files |
| `after_effects/` | The plugin, in Rust. Its version is in `Cargo.toml` and `build.rs` |
| `installer/` | The installer for both programs |
| `third_party.sh` | Collects the licenses of the libraries inside the plugin |
| `test.sh`, `tests/compare.py` | Compare the math with Blender |
| `tests/ae_*`, `tests/resolve_*` | The same check inside After Effects and Resolve |

After a Blender update that changes AgX, run `test.sh` again and make a new version.

## Good to know

- Resolve only knows `APPLY_LUT` inside `transform()`. In a helper function it compiles as C++ in `test.sh`, but Resolve silently shows the picture unchanged. Always run `tests/resolve_*` too.
- In a project with the color science ACEScct, Resolve converts around the nodes even when no input and output transform is set. That is why there are files in `ACES Transforms`.
- The scripting interface of Resolve can select a custom ACES input transform, but no custom output transform. `tests/resolve_test.py` runs the output transforms as plain DCTL files on ACES values.
- The notes in the After Effects effect ask for the working space with a script. The plugin interface answers "sRGB" even when color management is off.
- The match name of the effect must not change, saved projects depend on it.
- `test.sh` removes the paths of your computer from the plugin.

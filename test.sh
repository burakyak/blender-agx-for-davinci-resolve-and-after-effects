#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Builds everything and compares it with Blender. Run in Git Bash.
set -e
cd "$(dirname "$0")"
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
export CARGO_TARGET_DIR="$(cygpath -m "$LOCALAPPDATA")/Temp/agx_target"
OUT="$CARGO_TARGET_DIR/test"
# The finished plugin must not carry the paths of the computer that built it.
SEP=$'\x1f'
export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=$(cygpath -w "${CARGO_HOME:-$USERPROFILE/.cargo}")=cargo${SEP}--remap-path-prefix=$(cygpath -w "$CARGO_TARGET_DIR")=target${SEP}-Clink-arg=/PDBALTPATH:%_PDB%"
mkdir -p "$OUT"
"$BLENDER" -b --factory-startup --python-exit-code 1 -P generate.py | grep GENERATED
(cd after_effects && cargo build --release --examples && cargo build --release)
cp "$CARGO_TARGET_DIR/release/agx_log_to_display.dll" "after_effects/AgX Log to Display.aex"
cp "$CARGO_TARGET_DIR/release/examples/convert.exe" "$OUT/"
echo '@call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul' > "$OUT/build.bat"
for name in "AgX Log to Display" "AgX Log to ACEScct" "ACEScct to AgX Display" "ACES Transforms/"{"IDT/Blender AgX Log","ODT/Blender AgX sRGB","ODT/Blender AgX Gamma 2.4"}; do
    short="$(basename "${name// /_}")"
    sed '/^DEFINE_CUBE_LUT/,$d' "resolve/$name.dctl" > "$OUT/$short.inc"
    echo "@cl /nologo /O2 /EHsc /D_CRT_SECURE_NO_WARNINGS /I. /DBODY=\\\"$short.inc\\\" \"$(cygpath -w "$PWD/tests/dctl_host.cpp")\" /Fe:$short.exe" >> "$OUT/build.bat"
done
(cd "$OUT" && cmd //c ".\\build.bat")
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/compare.py -- "$OUT" | grep -E 'RESULT|WORST'

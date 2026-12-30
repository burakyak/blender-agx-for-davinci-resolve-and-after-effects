#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Puts the installer and the built files into dist/ and makes a zip. Run test.sh first.
set -e
cd "$(dirname "$0")"
VERSION=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' generate.py)
for file in after_effects/Cargo.toml "resolve/AgX Log to Display.dctl"; do
    grep -q "$VERSION" "$file" || { echo "$file is not version $VERSION"; exit 1; }
done
NAME="blender_agx_$VERSION"
OUT="dist/$NAME"
[ ! -e "$OUT" ] || { echo "$OUT is already there, delete it first"; exit 1; }
mkdir -p "$OUT/files/after_effects" "$OUT/files/resolve"
sed -b "s/@VERSION@/$VERSION/" installer/install.ps1 > "$OUT/install.ps1"
cp installer/install.cmd LICENSE "$OUT/"
# The part about building belongs to the repository.
sed '/^## Build it yourself/,/^## Credits/{/^## Credits/!d}' README.md > "$OUT/README.md"
bash third_party.sh > "$OUT/THIRD_PARTY_LICENSES.txt"
cp "after_effects/AgX Log to Display.aex" "$OUT/files/after_effects/"
cp resolve/"AgX Log to Display.dctl" resolve/"AgX Log to ACEScct.dctl" resolve/"ACEScct to AgX Display.dctl" resolve/"AgX Log to sRGB.cube" "$OUT/files/resolve/"
cp -r "resolve/ACES Transforms" "$OUT/files/resolve/"
(cd dist && /c/Windows/System32/tar.exe -a -cf "$NAME.zip" "$NAME")
echo "dist/$NAME.zip"

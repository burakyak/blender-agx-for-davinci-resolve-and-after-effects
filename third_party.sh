#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Writes the licences of the libraries inside the After Effects plugin: bash third_party.sh > file
set -e
cd "$(dirname "$0")/after_effects"
SRC=$(cygpath "${CARGO_HOME:-$USERPROFILE/.cargo}")/registry/src
echo "The After Effects plugin contains the following open source libraries."
cargo tree -e normal,no-proc-macro --offline --target x86_64-pc-windows-msvc --prefix none -f '{p}|{l}|{r}' |
    tr -d '\r' | sed 's/ (\*)$//' | sort -u | grep -v '^agx_log_to_display' | while IFS='|' read -r package license url; do
    name=${package%% *}; version=${package#* v}; version=${version%% *}
    printf '\n================================================================\n%s %s\nLicense: %s\n%s\n' "$name" "$version" "$license" "$url"
    found=
    for file in "$SRC"/*/"$name-$version"/{LICENSE,LICENCE,COPYING,UNLICENSE,license,NOTICE}*; do
        [ -f "$file" ] || continue
        case "$file" in *APACHE*|*apache*) continue ;; esac
        printf '\n'; tr -d '\r' < "$file"; found=1
    done
    [ -n "$found" ] || echo "(The package comes without a license text, see the address above.)"
done

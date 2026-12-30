// SPDX-License-Identifier: GPL-3.0-or-later
//! convert <in.f32> <out.f32> <look> <exposure> <output>: for tests/compare.py
#[path = "../src/agx.rs"]
#[allow(dead_code)]
mod agx;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let s = agx::Settings::new(1, a[3].parse().unwrap(), a[4].parse().unwrap(), a[5].parse().unwrap());
    let input = std::fs::read(&a[1]).unwrap();
    let out: Vec<u8> = input
        .chunks_exact(12)
        .flat_map(|c| {
            let v = |i: usize| f32::from_le_bytes([c[i], c[i + 1], c[i + 2], c[i + 3]]);
            s.apply([v(0), v(4), v(8)])
        })
        .flat_map(f32::to_le_bytes)
        .collect();
    std::fs::write(&a[2], out).unwrap();
}

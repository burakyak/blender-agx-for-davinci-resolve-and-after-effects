// SPDX-License-Identifier: GPL-3.0-or-later
//! Blender's AgX for pixels that were saved as "AgX Log".
//! All numbers come from Blender's color config, see ../../generate.py.

use std::sync::OnceLock;

const LOG_MIN: f32 = -12.47393;
const LOG_RANGE: f32 = 24.999_998;
const SIZE: usize = 57;
const LAST: f32 = (SIZE - 1) as f32;
const TO_EGAMUT: [[f32; 3]; 3] = include!("../assets/matrix.rs");
const PUNCHY_POWER: f32 = include!("../assets/punchy_power.rs");

/// After Effects takes every EXR for linear light and gives it the sRGB curve
/// on import, unless "Preserve RGB" is on. The first choice undoes that.
pub const INPUTS: [&str; 2] = ["EXR as After Effects opens it", "EXR with Preserve RGB on"];
pub const LOOKS: [&str; 9] = [
    "None",
    "Punchy",
    "Greyscale",
    "Very High Contrast",
    "High Contrast",
    "Medium High Contrast",
    "Medium Low Contrast",
    "Low Contrast",
    "Very Low Contrast",
];
pub const OUTPUTS: [&str; 2] = ["sRGB (same as Blender)", "Rec.709 Gamma 2.4"];

struct Tables {
    cube: Vec<[f32; 3]>,
    punchy: Vec<f32>,
}

fn floats(bytes: &[u8]) -> impl Iterator<Item = f32> + '_ {
    bytes.chunks_exact(4).map(|b| f32::from_le_bytes([b[0], b[1], b[2], b[3]]))
}

fn tables() -> &'static Tables {
    static TABLES: OnceLock<Tables> = OnceLock::new();
    TABLES.get_or_init(|| {
        let flat: Vec<f32> = floats(include_bytes!("../assets/agx_base_srgb.f32")).collect();
        assert_eq!(flat.len(), SIZE * SIZE * SIZE * 3);
        Tables {
            cube: flat.chunks_exact(3).map(|c| [c[0], c[1], c[2]]).collect(),
            punchy: floats(include_bytes!("../assets/punchy.f32")).collect(),
        }
    })
}

fn decode(x: f32) -> f32 {
    (x * LOG_RANGE + LOG_MIN).exp2()
}

fn encode(x: f32) -> f32 {
    (x.max(0.000_175_75).log2() - LOG_MIN) / LOG_RANGE
}

fn srgb_to_linear(x: f32) -> f32 {
    if x <= 0.040_45 { x / 12.92 } else { ((x + 0.055) / 1.055).powf(2.4) }
}

#[derive(Clone, Copy)]
pub struct Settings {
    undo_srgb: bool,
    look: usize,
    exposure: f32,
    srgb: bool,
    tables: &'static Tables,
}

impl Settings {
    /// `input`, `look` and `output` are indices into `INPUTS`, `LOOKS` and `OUTPUTS`.
    pub fn new(input: usize, look: usize, exposure: f32, output: usize) -> Self {
        Self { undo_srgb: input == 0, look, exposure: exposure / LOG_RANGE, srgb: output == 0, tables: tables() }
    }

    fn look(&self, c: [f32; 3]) -> [f32; 3] {
        let (contrast, saturation) = match self.look {
            1 => {
                return c.map(|x| {
                    let p = x * 1024.0; // goes on in a straight line outside 0..1
                    let i = (p as usize).min(1023);
                    let t = &self.tables.punchy;
                    (t[i] + (t[i + 1] - t[i]) * (p - i as f32)).max(0.0).powf(PUNCHY_POWER)
                });
            }
            2 => {
                let [r, g, b] = c.map(decode);
                return [encode(0.258_923_54 * r + 0.610_498_5 * g + 0.130_577_93 * b); 3];
            }
            3 => (1.57, 0.90),
            4 => (1.40, 0.95),
            5 => (1.20, 1.00),
            6 => (0.90, 1.05),
            7 => (0.80, 1.10),
            8 => (0.70, 1.15),
            _ => return c,
        };
        let c = c.map(|x| (x - 0.4) * contrast + 0.4);
        let y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
        c.map(|x| y + (x - y) * saturation)
    }

    fn cube(&self, c: [f32; 3]) -> [f32; 3] {
        let p = c.map(|x| x.clamp(0.0, 1.0) * LAST);
        let i = p.map(|x| (x as usize).min(SIZE - 2));
        let f = [p[0] - i[0] as f32, p[1] - i[1] as f32, p[2] - i[2] as f32];
        const STEP: [usize; 3] = [1, SIZE, SIZE * SIZE];

        // Tetrahedral interpolation, as in Blender.
        let order = if f[0] >= f[1] {
            if f[1] >= f[2] { [0, 1, 2] } else if f[0] >= f[2] { [0, 2, 1] } else { [2, 0, 1] }
        } else if f[0] >= f[2] {
            [1, 0, 2]
        } else if f[1] >= f[2] {
            [1, 2, 0]
        } else {
            [2, 1, 0]
        };
        let mut at = i[0] + i[1] * STEP[1] + i[2] * STEP[2];
        let mut out = self.tables.cube[at].map(|v| v * (1.0 - f[order[0]]));
        for k in 0..3 {
            at += STEP[order[k]];
            let weight = f[order[k]] - if k < 2 { f[order[k + 1]] } else { 0.0 };
            for (o, v) in out.iter_mut().zip(self.tables.cube[at]) {
                *o += v * weight;
            }
        }
        out
    }

    pub fn apply(&self, rgb: [f32; 3]) -> [f32; 3] {
        let rgb = if self.undo_srgb { rgb.map(srgb_to_linear) } else { rgb };
        let v = self.look(rgb.map(|x| x + self.exposure)).map(decode);
        let egamut = TO_EGAMUT.map(|m| encode(m[0] * v[0] + m[1] * v[1] + m[2] * v[2]));
        self.cube(egamut).map(|x| {
            let x = x.clamp(0.0, 1.0);
            if !self.srgb {
                return x;
            }
            let x = x.powf(2.4);
            if x <= 0.003_130_8 { 12.92 * x } else { 1.055 * x.powf(1.0 / 2.4) - 0.055 }
        })
    }
}

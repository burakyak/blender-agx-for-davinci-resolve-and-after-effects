// SPDX-License-Identifier: GPL-3.0-or-later
//! The notes at the bottom of the effect: they look at the project and say what
//! would make the colors differ from Blender.

use std::sync::Mutex;
use std::time::Instant;

use after_effects as ae;
use ae::aegp::{suites, PluginId, ProjectBitDepth};

pub const WIDTH: u16 = 300;
pub const HEIGHT: u16 = 124;

pub struct Note {
    pub warning: bool,
    pub text: String,
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Project {
    pub eight_bit: bool,
    /// None: After Effects gave no answer.
    pub managed: Option<bool>,
}

static PROJECT: Mutex<Option<(Instant, Project)>> = Mutex::new(None);

/// What `refresh` saw last.
pub fn project() -> Project {
    PROJECT.lock().ok().and_then(|p| *p).map(|p| p.1).unwrap_or_default()
}

/// Asks After Effects about the project, at most twice a second. Not to be
/// called while drawing, because it runs a script. The plugin interface has no
/// other way: without a working space it answers "sRGB", as if there was one.
pub fn refresh(plugin: Option<PluginId>) {
    if let Ok(last) = PROJECT.lock() {
        if last.is_some_and(|(time, _)| time.elapsed().as_millis() < 500) {
            return;
        }
    }
    let mut project = Project::default();
    // Noted before asking, so that an event from the script does not ask again.
    if let Ok(mut last) = PROJECT.lock() {
        *last = Some((Instant::now(), last.map(|p| p.1).unwrap_or_default()));
    }
    if let Ok(depth) = suites::Project::new().and_then(|s| s.project_bit_depth(s.project_by_index(0)?)) {
        project.eight_bit = matches!(depth, ProjectBitDepth::BitDepthU8);
    }
    if let Some(plugin) = plugin {
        let ocio = suites::ColorSettings::new().and_then(|s| s.is_ocio_color_management_used(plugin)).unwrap_or(false);
        project.managed = if ocio { Some(true) } else { working_space(plugin).ok().map(|name| !matches!(name.trim(), "" | "None")) };
    }
    if let Ok(mut last) = PROJECT.lock() {
        *last = Some((Instant::now(), project));
    }
}

fn working_space(plugin: PluginId) -> Result<String, ae::Error> {
    let script = "var s = \"\"; try { s = app.project.workingSpace; } catch (e) {} s";
    Ok(suites::Utility::new()?.execute_script(plugin, script, false)?.0)
}

pub fn write(project: &Project, preserve_rgb: bool) -> Vec<Note> {
    let mut notes = Vec::new();
    let mut add = |warning, text: &str| notes.push(Note { warning, text: text.into() });
    if project.eight_bit {
        add(true, "8 bit project: the colors shift. Choose 16 or 32 bit in File > Project Settings > Color.");
    }
    match project.managed {
        Some(true) if !preserve_rgb => add(true, "Color management is on: tick Preserve RGB for the footage (Interpret Footage > Color) and set Input to \"EXR with Preserve RGB on\"."),
        Some(true) => add(false, "Color management is on: Preserve RGB has to be ticked for the footage (Interpret Footage > Color)."),
        None => add(false, "If color management is on: tick Preserve RGB for the footage (Interpret Footage > Color) and set Input to \"EXR with Preserve RGB on\"."),
        Some(false) => {}
    }
    if notes.is_empty() {
        notes.push(Note { warning: false, text: "Project settings are fine, the colors match Blender.".into() });
    }
    notes
}

/// Breaks a text into lines of at most `max` letters.
pub fn wrap(text: &str, max: usize) -> Vec<String> {
    let mut lines: Vec<String> = Vec::new();
    for word in text.split(' ') {
        match lines.last_mut() {
            Some(line) if line.chars().count() + 1 + word.chars().count() <= max => {
                line.push(' ');
                line.push_str(word);
            }
            _ => lines.push(word.into()),
        }
    }
    lines
}

pub fn draw(event: &mut ae::EventExtra, notes: &[Note]) -> Result<(), ae::Error> {
    use ae::drawbot::{ColorRgba, FillType, PointF32, RectF32, TextAlignment, TextTruncation};

    if event.effect_area() != ae::EffectArea::Control {
        return Ok(());
    }
    let drawbot = event.context_handle().drawing_reference()?;
    let supplier = drawbot.supplier()?;
    let surface = drawbot.surface()?;
    let frame = event.current_frame();
    let (left, top) = (frame.left as f32, frame.top as f32);
    let (width, height) = ((frame.right - frame.left) as f32, (frame.bottom - frame.top) as f32);

    let back = ae::pf::suites::App::new()?.bg_color()?;
    let part = |v: u16| v as f32 / 65535.0;
    let back = ColorRgba { red: part(back.red), green: part(back.green), blue: part(back.blue), alpha: 1.0 };
    let dark = back.red + back.green + back.blue < 1.5;
    let mut path = supplier.new_path()?;
    path.add_rect(&RectF32 { left, top, width, height })?;
    surface.fill_path(&supplier.new_brush(&back)?, &path, FillType::Winding)?;

    let size = supplier.default_font_size()?;
    let font = supplier.new_default_font(size)?;
    let step = (size * 1.35).round();
    let letters = ((width - 8.0) / (size * 0.54)).max(12.0) as usize;
    let mut y = top + step;
    for note in notes {
        let color = match (note.warning, dark) {
            (true, true) => ColorRgba { red: 1.0, green: 0.72, blue: 0.25, alpha: 1.0 },
            (true, false) => ColorRgba { red: 0.65, green: 0.3, blue: 0.0, alpha: 1.0 },
            (false, true) => ColorRgba { red: 0.7, green: 0.7, blue: 0.7, alpha: 1.0 },
            (false, false) => ColorRgba { red: 0.25, green: 0.25, blue: 0.25, alpha: 1.0 },
        };
        let brush = supplier.new_brush(&color)?;
        for line in wrap(&note.text, letters) {
            let at = PointF32 { x: left + 4.0, y };
            surface.draw_string(&brush, &font, &line, &at, TextAlignment::Left, TextTruncation::None, 0.0)?;
            y += step;
        }
        y += (step * 0.4).round();
    }
    event.set_event_out_flags(ae::EventOutFlags::HANDLED_EVENT);
    Ok(())
}

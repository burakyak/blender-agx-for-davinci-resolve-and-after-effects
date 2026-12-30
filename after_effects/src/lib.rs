// SPDX-License-Identifier: GPL-3.0-or-later
//! AgX Log to Display: turns EXR files that Blender saved as "AgX Log" into
//! Blender's AgX picture. Works in 8, 16 and 32 bit projects.

mod agx;
mod notes;

use after_effects as ae;

#[derive(Eq, PartialEq, Hash, Clone, Copy, Debug)]
enum Params {
    Input,
    Look,
    Exposure,
    Output,
    Notes,
}

#[derive(Default)]
struct Plugin {
    id: Option<ae::aegp::PluginId>,
}

ae::define_effect!(Plugin, (), Params);

fn settings(params: &ae::Parameters<Params>) -> Result<agx::Settings, Error> {
    let input = params.get(Params::Input)?.as_popup()?.value();
    let look = params.get(Params::Look)?.as_popup()?.value();
    let exposure = params.get(Params::Exposure)?.as_float_slider()?.value();
    let output = params.get(Params::Output)?.as_popup()?.value();
    Ok(agx::Settings::new(
        (input - 1).max(0) as usize,
        (look - 1).max(0) as usize,
        exposure as f32,
        (output - 1).max(0) as usize,
    ))
}

fn convert(input: &Layer, output: &mut Layer, settings: agx::Settings) -> Result<(), Error> {
    let lines = output.height() as i32;
    input.iterate_with(output, 0, lines, None, |_x: i32, _y: i32, pixel: ae::GenericPixel, out: ae::GenericPixelMut| -> Result<(), Error> {
        match (pixel, out) {
            (ae::GenericPixel::Pixel8(p), ae::GenericPixelMut::Pixel8(o)) => {
                let max = ae::MAX_CHANNEL8 as f32;
                let c = settings.apply([p.red as f32 / max, p.green as f32 / max, p.blue as f32 / max]);
                let [red, green, blue] = c.map(|x| (x * max).round() as u8);
                *o = ae::Pixel8 { alpha: p.alpha, red, green, blue };
            }
            (ae::GenericPixel::Pixel16(p), ae::GenericPixelMut::Pixel16(o)) => {
                let max = ae::MAX_CHANNEL16 as f32;
                let c = settings.apply([p.red as f32 / max, p.green as f32 / max, p.blue as f32 / max]);
                let [red, green, blue] = c.map(|x| (x * max).round() as u16);
                *o = ae::Pixel16 { alpha: p.alpha, red, green, blue };
            }
            (ae::GenericPixel::PixelF32(p), ae::GenericPixelMut::PixelF32(o)) => {
                let [red, green, blue] = settings.apply([p.red, p.green, p.blue]);
                *o = ae::PixelF32 { alpha: p.alpha, red, green, blue };
            }
            _ => return Err(Error::BadCallbackParameter),
        }
        Ok(())
    })
}

impl AdobePluginGlobal for Plugin {
    fn params_setup(&self, params: &mut ae::Parameters<Params>, in_data: InData, _: OutData) -> Result<(), Error> {
        // Supervised, because the notes depend on it.
        params.add_customized(Params::Input, "Input", ae::PopupDef::setup(|f| {
            f.set_options(&agx::INPUTS);
            f.set_default(1);
        }), |param| {
            param.set_flags(ae::ParamFlag::SUPERVISE);
            -1
        })?;
        params.add(Params::Look, "Look", ae::PopupDef::setup(|f| {
            f.set_options(&agx::LOOKS);
            f.set_default(1);
        }))?;
        params.add(Params::Exposure, "Exposure", ae::FloatSliderDef::setup(|f| {
            f.set_slider_min(-5.0);
            f.set_slider_max(5.0);
            f.set_valid_min(-10.0);
            f.set_valid_max(10.0);
            f.set_default(0.0);
            f.set_precision(2);
        }))?;
        params.add(Params::Output, "Output", ae::PopupDef::setup(|f| {
            f.set_options(&agx::OUTPUTS);
            f.set_default(1);
        }))?;
        params.add_customized(Params::Notes, "Notes", ae::NullDef::new(), |param| {
            param.set_ui_flags(ae::ParamUIFlags::CONTROL);
            param.set_ui_width(notes::WIDTH);
            param.set_ui_height(notes::HEIGHT);
            -1
        })?;
        in_data.interact().register_ui(ae::CustomUIInfo::new().events(ae::CustomEventFlags::EFFECT))?;
        Ok(())
    }

    fn handle_command(&mut self, cmd: ae::Command, in_data: InData, mut out_data: OutData, params: &mut ae::Parameters<Params>) -> Result<(), ae::Error> {
        match cmd {
            ae::Command::GlobalSetup => {
                self.id = ae::aegp::suites::Utility::new()
                    .and_then(|s| s.register_with_aegp("BurakYak AgX Log to Display"))
                    .ok();
            }
            ae::Command::SequenceSetup => {
                // Lets tests/ae_test.jsx see the notes without a window.
                if let Ok(file) = std::env::var("AGX_NOTES_LOG") {
                    use std::io::Write;
                    std::thread::sleep(std::time::Duration::from_millis(600));
                    notes::refresh(self.id);
                    let project = notes::project();
                    if let Ok(mut f) = std::fs::OpenOptions::new().append(true).create(true).open(file) {
                        let _ = writeln!(f, "{project:?}");
                        for note in notes::write(&project, false) {
                            let _ = writeln!(f, "    warning={} {}", note.warning, note.text);
                        }
                    }
                }
            }
            ae::Command::UpdateParamsUi => {
                notes::refresh(self.id);
            }
            ae::Command::UserChangedParam { .. } => {
                notes::refresh(self.id);
                out_data.set_out_flag(ae::OutFlags::RefreshUi, true);
            }
            ae::Command::Event { mut extra } => {
                if let ae::Event::Draw(_) = extra.event() {
                    let preserve_rgb = params.get(Params::Input)?.as_popup()?.value() == 2;
                    let project = notes::project();
                    // Notes that cannot be drawn are no reason for an error message.
                    let _ = notes::draw(&mut extra, &notes::write(&project, preserve_rgb));
                }
            }
            ae::Command::About => {
                out_data.set_return_msg(concat!(
                    "AgX Log to Display ", env!("CARGO_PKG_VERSION"),
                    "\rBlender's AgX view for EXR files saved as AgX Log.\rRecep Burak Yak"
                ));
            }
            ae::Command::Render { in_layer, mut out_layer } => {
                convert(&in_layer, &mut out_layer, settings(params)?)?;
            }
            ae::Command::SmartPreRender { mut extra } => {
                let req = extra.output_request();
                let layer = extra.callbacks().checkout_layer(
                    0, 0, &req, in_data.current_time(), in_data.time_step(), in_data.time_scale(),
                )?;
                let _ = extra.union_result_rect(layer.result_rect.into());
                let _ = extra.union_max_result_rect(layer.max_result_rect.into());
            }
            ae::Command::SmartRender { extra } => {
                let cb = extra.callbacks();
                let Some(input) = cb.checkout_layer_pixels(0)? else {
                    return Ok(());
                };
                if let Some(mut output) = cb.checkout_output()? {
                    convert(&input, &mut output, settings(params)?)?;
                }
                cb.checkin_layer_pixels(0)?;
            }
            _ => {}
        }
        Ok(())
    }
}

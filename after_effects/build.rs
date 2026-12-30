// SPDX-License-Identifier: GPL-3.0-or-later
use pipl::*;

#[rustfmt::skip]
fn main() {
    // An unexpected error must not take After Effects down with it.
    println!("cargo:rustc-cfg=catch_panics");
    for name in ["catch_panics", "does_dialog", "threaded_rendering", "with_premiere"] {
        println!("cargo:rustc-check-cfg=cfg({name})");
    }
    pipl::plugin_build(vec![
        Property::Kind(PIPLType::AEEffect),
        Property::Name("AgX Log to Display"),
        Property::Category("Color Correction"),
        Property::CodeWin64X86("EffectMain"),
        Property::AE_PiPL_Version { major: 2, minor: 0 },
        Property::AE_Effect_Spec_Version { major: 13, minor: 28 },
        Property::AE_Effect_Version { version: 1, subversion: 1, bugversion: 1, stage: Stage::Release, build: 0 },
        Property::AE_Effect_Info_Flags(0),
        Property::AE_Effect_Global_OutFlags(
            OutFlags::CustomUI |
            OutFlags::SendUpdateParamsUI |
            OutFlags::PixIndependent |
            OutFlags::UseOutputExtent |
            OutFlags::DeepColorAware
        ),
        Property::AE_Effect_Global_OutFlags_2(
            OutFlags2::FloatColorAware |
            OutFlags2::SupportsSmartRender |
            OutFlags2::SupportsThreadedRendering |
            OutFlags2::SupportsGetFlattenedSequenceData
        ),
        Property::AE_Effect_Match_Name("BurakYak AgX Log to Display"),
        Property::AE_Reserved_Info(0),
        Property::AE_Effect_Support_URL(""),
    ])
}

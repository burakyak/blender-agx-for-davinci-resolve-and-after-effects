// SPDX-License-Identifier: GPL-3.0-or-later
// Runs the installed effect inside After Effects and saves frames for ae_compare.py.
//   AfterFX.com -m -noui -r tests\ae_test.jsx     (AGX_TEST = folder made by ae_prepare.py)
// Not app.newProject(): with -noui it never returns.
(function () {
    var dir = $.getenv("AGX_TEST"), log = new File(dir + "/log.txt");
    log.open("w"); log.close();
    function say(t) { log.open("a"); log.writeln(t); log.close(); }
    try {
        var p = app.project;
        function comp(name) { return p.items.addComp(name, 40, 20, 1, 1, 25); }
        function effect(layer) { return layer.property("ADBE Effect Parade").addProperty("BurakYak AgX Log to Display"); }
        function shot(c, name) {
            var f = new File(dir + "/" + name + ".png");
            c.saveFrameToPng(0, f);
            for (var i = 0; i < 60 && !(new File(f.fsName).length > 0); i++) $.sleep(250);
            say("saved " + name);
        }
        var depths = [8, 16, 32], kinds = ["exr", "png"];
        for (var k = 0; k < 2; k++) {
            var c = comp(kinds[k]), layer = c.layers.add(p.importFile(new ImportOptions(new File(dir + "/ae_in." + kinds[k]))));
            var fx = effect(layer);
            if (k == 1) fx.property("Input").setValue(2);
            else for (var i = 1; i <= 4; i++) say(fx.property(i).name + " = " + fx.property(i).value);
            for (var d = 0; d < 3; d++) { p.bitsPerChannel = depths[d]; shot(c, kinds[k] + depths[d]); }
        }
        p.bitsPerChannel = 16;
        // A half transparent layer must keep the color of the opaque one.
        var inner = comp("inner"), solid = inner.layers.addSolid([.5, .4, .3], "s", 40, 20, 1);
        var outer = comp("outer");
        effect(outer.layers.add(inner)).property("Input").setValue(2);
        shot(outer, "opaque");
        solid.property("ADBE Transform Group").property("ADBE Opacity").setValue(50);
        shot(outer, "half");
        // The notes of the effect land in the file that AGX_NOTES_LOG names.
        var spaces = ["", "sRGB IEC61966-2.1"];
        for (var w = 0; w < 2; w++) for (var b = 8; b <= 16; b += 8) {
            p.bitsPerChannel = b; p.workingSpace = spaces[w];
            say("notes for " + b + " bit, working space '" + p.workingSpace + "'");
            effect(comp("notes" + b + w).layers.addSolid([.5, .4, .3], "n", 40, 20, 1));
        }
        say("DONE");
    } catch (e) { say("ERROR " + e.toString() + " line " + e.line); }
    app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES);
    app.quit();
})();

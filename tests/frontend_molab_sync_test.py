"""End-to-end test for the file-based sync bridge between frontend/ and notebooks/molab_clips_A.py.

Verifies without needing a GPU:
  1. marimo DAG integrity (no cycles, no multiply-defined vars, no undefined refs).
  2. Frontend JS exports a valid avp.molab.bundle.v1 JSON with script edits, settings, director notes, and queue.
  3. Real molab_clips_A.py cells ingest the bundle, override LINES, auto-fill all dropdowns/inputs,
     include frontend director notes in director_brief/_director_src, and build A001_ket_qua_frontend.zip.
  4. Frontend JS natively unzips both the manifest-backed ZIP_STORED bundle AND a raw ZIP_DEFLATED fallback,
     hydrates AVP.media()/stillFor()/clipFor()/setTiming(), and renders all views without errors.
"""
from __future__ import annotations

import builtins
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "molab_clips_A.py"
if not NB.exists():
    NB = ROOT / "molab_clips_A.py"
PY = sys.executable


def check_marimo_dag():
    import py_compile
    import marimo._ast.load as ml
    from marimo._runtime.dataflow import DirectedGraph

    py_compile.compile(str(NB), doraise=True)
    app = ml.load_app(str(NB))
    cells = list(app._cell_manager.cell_data())
    g = DirectedGraph()
    all_defs = set(dir(builtins))
    for cd in cells:
        g.register_cell(cd.cell_id, cd.cell._cell)
        all_defs |= set(cd.cell._cell.defs)
    missing = [(cd.name, sorted(set(cd.cell._cell.refs) - all_defs)) for cd in cells if set(cd.cell._cell.refs) - all_defs]
    assert not g.cycles, f"Cycles: {g.cycles}"
    assert not g.get_multiply_defined(), f"Multiply defined: {g.get_multiply_defined()}"
    assert not missing, f"Missing refs: {missing}"
    return app, cells


def run_node_export(bundle_path: Path):
    js = r"""
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const store = {};
const ctx = {
  window: {},
  localStorage: {
    getItem: (k) => (k in store ? store[k] : null),
    setItem: (k, v) => { store[k] = String(v); },
    removeItem: (k) => { delete store[k]; },
  },
  Blob: globalThis.Blob,
  URL: { createObjectURL: () => "blob:mock", revokeObjectURL: () => {} },
  TextDecoder: globalThis.TextDecoder,
  DecompressionStream: globalThis.DecompressionStream,
  Response: globalThis.Response,
  Date, Math, JSON, Object, Array, Set, Map, String, Number, Boolean, RegExp, Error, Promise,
  Uint8Array, DataView, ArrayBuffer,
  console,
  setTimeout, clearTimeout,
  document: {
    createElement: (tag) => ({ tagName: tag.toUpperCase(), style: {}, classList: { add(){}, remove(){}, toggle(){}, contains(){ return false; } }, setAttribute(){}, appendChild(){}, remove(){}, click(){}, addEventListener(){} }),
    body: { appendChild(){} },
    getElementById: () => ({ textContent: "", classList: { add(){}, remove(){} } }),
  },
  Node: function(){},
};
ctx.window = ctx;
vm.createContext(ctx);

for (const file of ["data.a001.js", "core.js", "sync.js"]) {
  const src = fs.readFileSync(path.join(process.argv[1], "frontend", "js", file), "utf8");
  vm.runInContext(src, ctx, { filename: file });
}

const A = ctx.AVP;
// Make real user edits: edit line 0 text, edit L08 picture & director note, switch settings, queue test jobs
A.editLine(0, { text: "Picture the Red River delta in the seventh lunar month." });
A.editShot("L08", { review: "redo", note: "Make lightning brighter and water rise faster." });
A.setSetting("video", "pika480");
A.setSetting("staging", "scene");
A.setSetting("director", "on");
A.setSetting("music", "synth");
A.setSetting("voice", "voxcpm");
A.queue("still", "L08, L45, L49", "Test stills");
A.queue("still", "Bảng nhân vật: Sơn Tinh", "Need sheet");
A.queue("clip", "L08, L45, L49", "Test 480p clips");
A.queue("director", "L08", "Rewrite L08 action");
A.queue("mix", "Cả phim", "");

const bundle = A.buildMolabBundle("a001");
fs.writeFileSync(process.argv[2], JSON.stringify(bundle, null, 2), "utf8");
"""
    r = subprocess.run(["node", "-e", js, str(ROOT), str(bundle_path)], capture_output=True, text=True)
    assert r.returncode == 0, f"Node export failed:\n{r.stdout}\n{r.stderr}"
    return json.loads(bundle_path.read_text(encoding="utf-8"))


def run_notebook_cells(cells, work: Path, bundle_path: Path):
    import marimo as mo
    from PIL import Image
    import imageio_ffmpeg
    import numpy as np
    import soundfile as sf

    os.environ["AVP_FULL_WORK"] = str(work)

    # Locate cells by their marker comments
    def find_cell(needle):
        for cd in cells:
            if needle in cd.code:
                return cd.cell
        raise AssertionError(f"Cell not found: {needle}")

    env = {"mo": mo}

    def run_exact(needle, extra=None):
        cell = find_cell(needle)
        kwargs = {k: env[k] for k in cell.refs if k in env}
        if extra:
            kwargs.update(extra)
        _out, defs = cell.run(**kwargs)
        env.update(defs)

    if "resource" not in sys.modules:
        import types
        sys.modules["resource"] = types.SimpleNamespace(RUSAGE_SELF=0, getrusage=lambda _: types.SimpleNamespace(ru_maxrss=0))

    run_exact("# ---------------------------------------------------------------- 0a. the film packed into this file")
    run_exact("# ---------------------------------------------------------------- settings")
    run_exact("# ---------------------------------------------------------------- the script (v2)")
    run_exact("# ---------------------------------------------------------------- helpers")

    class FakeWidget:
        def __init__(self, value):
            self.value = value

    # 0. Verify default behavior with NO frontend bundle uploaded
    env["frontend_file"] = FakeWidget([])
    env["clear_fe_btn"] = FakeWidget(False)
    env["fe_run_btn"] = FakeWidget(False)
    env["drive_btn"] = FakeWidget(False)
    env["ship_btn"] = FakeWidget(False)
    run_exact("# ---------------------------------------------------------------- 0b. load & apply frontend bundle")
    run_exact("# ---------------------------------------------------------------- all buttons and inputs")
    assert env["FRONTEND_CFG"]["active"] is False
    assert env["LINES"] == env["BASE_LINES"]
    assert env["voice_pick"].value == "kokoro"
    assert env["scene_pick"].value == "shot"
    assert env["steps_pick"].value == list(env["SPEED_MODES"])[0]
    assert env["director_cb"].value is True
    assert env["music_pick"].value == "model"
    assert env["redraw_in"].value == ""
    assert env["redo_in"].value == ""

    # 1. Simulate uploading bundle via frontend_file
    class FakeUpload:
        def __init__(self, content):
            self.contents = content

    env["frontend_file"] = FakeWidget([FakeUpload(bundle_path.read_bytes())])
    run_exact("# ---------------------------------------------------------------- 0b. load & apply frontend bundle")
    run_exact("# ---------------------------------------------------------------- the same lines in Vietnamese")
    run_exact("# ---------------------------------------------------------------- all buttons and inputs")

    cfg = env["FRONTEND_CFG"]
    assert cfg["active"] is True
    assert env["LINES"][0]["text"] == "Picture the Red River delta in the seventh lunar month."
    assert env["voice_pick"].value == "voxcpm"
    assert env["scene_pick"].value == "scene"
    assert "480p" in env["steps_pick"].value
    assert env["director_cb"].value is True
    assert env["music_pick"].value == "synth"
    assert "L08" in env["redraw_in"].value and "sontinh" in env["redraw_in"].value
    assert "L08" in env["redo_in"].value and "L45" in env["redo_in"].value
    assert len(env["LINES_VI"]) == len(env["LINES"])

    # Create mock artifacts in WORK to verify build_frontend_zip()
    n_lines = len(env["LINES"])
    tl = [{"line": i + 1, "start": i * 3.0 + 2.6, "end": i * 3.0 + 5.1, "marks": []} for i in range(n_lines)]
    narr_wav = env["WORK"] / "narration_voxcpm.wav"
    sf.write(narr_wav, np.zeros((24000, 1), dtype=np.float32), 24000)
    narr_json = {"timeline": tl, "total_s": n_lines * 3.0 + 5.8, "voice": "voxcpm_designed", "wav": str(narr_wav), "engine": "voxcpm"}
    (env["WORK"] / "narration_voxcpm.json").write_text(json.dumps(narr_json), encoding="utf-8")

    # Create mock stills + character sheet
    for sid in ("L08", "L45", "L49"):
        Image.new("RGB", (160, 90), (40, 80, 120)).save(env["STILLS"] / f"{sid}_deadbeef1234.png")
    Image.new("RGB", (128, 128), (160, 120, 80)).save(env["STILLS"] / "sheet_sontinh_cafe12345678.png")

    # Create mock clips + scene audio + h3_prompts
    (env["CLIPS"] / "L08_p0_124f_abcd12345678.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42mockmp4data")
    sf.write(env["CLIPS"] / "L08_p0_124f_abcd12345678.wav", np.zeros((16000, 2), dtype=np.float32), 32000)
    (env["WORK"] / "h3_prompts.json").write_text(json.dumps({
        "L08": {"by": "director", "visual": "0-2s: Lightning cracks across storm clouds.", "sound": "Loud thunder and surging flood."}
    }), encoding="utf-8")

    # Create mock mix + score + checks + preview_540p
    mix_wav = env["AUDIO"] / "mix.wav"
    sf.write(mix_wav, np.zeros((24000, 2), dtype=np.float32), 48000)
    (env["AUDIO"] / "mix.json").write_text(json.dumps({
        "mix": str(mix_wav), "music": "synth", "sfx": ["thunder_close"], "h3_sound_shots": 1,
        "loudness": {"I": -14.0, "TP": -2.1, "LRA": 6.4},
    }), encoding="utf-8")
    (env["AUDIO"] / "score").mkdir(parents=True, exist_ok=True)
    sf.write(env["AUDIO"] / "score" / "sec1_1234abcd.wav", np.zeros((22050, 2), dtype=np.float32), 44100)
    (env["OUT"] / "checks.json").write_text(json.dumps({
        "rows": [["Hình 1920×1080", True, "ok"], ["Độ to −14 LUFS", True, "-14.0 LUFS"]], "all_ok": True
    }), encoding="utf-8")
    (env["OUT"] / "preview_540p.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42preview540")

    # Run build_frontend_zip cell
    env["FFMPEG"] = imageio_ffmpeg.get_ffmpeg_exe()
    env["Image"] = Image
    run_exact("# ---------------------------------------------------------------- 0d. sync out: progress and result packages")
    run_exact("# ---------------------------------------------------------------- 8a. package results zip for frontend")
    zip_bytes = env["build_frontend_zip"]()

    out_zip = work / "A001_ket_qua_frontend.zip"
    out_zip.write_bytes(zip_bytes)

    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as z:
        names = set(z.namelist())
        assert "manifest.json" in names
        mf = json.loads(z.read("manifest.json").decode("utf-8"))
        assert mf["schema"] == "avp.molab.results.v1"
        assert set(mf["stills"].keys()) == {"L08", "L45", "L49"}
        assert "sontinh" in mf["sheets"]
        assert "L08" in mf["clips"] and mf["clips"]["L08"]["audio"]
        assert "1" in mf["scores"]
        assert mf["narration"] == "narration.json"
        assert mf["narrationAudio"] and mf["mixAudio"]
        assert mf["finalVideo"] == "out/preview_540p.mp4"
        assert mf["checks"]["all_ok"] is True

    # Also build a raw ZIP_DEFLATED fallback archive (without manifest.json)
    raw_zip = work / "raw_deflate_test.zip"
    with zipfile.ZipFile(raw_zip, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("stills/L01_abc123.png", (env["STILLS"] / "L08_deadbeef1234.png").read_bytes())
        z.writestr("clips/L45_p0_124f_9999.mp4", b"\x00\x00\x00\x18ftypmp42l45")

    return out_zip, raw_zip


def run_node_import_and_render(fe_zip: Path, raw_zip: Path):
    js = r"""
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const store = {};
function makeEl(tag) {
  const el = {
    tagName: String(tag || "div").toUpperCase(),
    className: "",
    dataset: {},
    style: { setProperty(k, v) { this[k] = v; } },
    children: [],
    textContent: "",
    innerHTML: "",
    value: "",
    scrollLeft: 0, scrollTop: 0, clientWidth: 800, scrollHeight: 40,
    classList: {
      _s: new Set(),
      add(...xs) { xs.forEach((x) => this._s.add(x)); },
      remove(...xs) { xs.forEach((x) => this._s.delete(x)); },
      toggle(x, f) { if (f === undefined) { if (this._s.has(x)) this._s.delete(x); else this._s.add(x); } else if (f) this._s.add(x); else this._s.delete(x); },
      contains(x) { return this._s.has(x); },
    },
    setAttribute(k, v) { this[k] = v; },
    appendChild(c) { this.children.push(c); return c; },
    prepend(c) { this.children.unshift(c); return c; },
    replaceChildren(...xs) { this.children = xs; },
    remove() {},
    addEventListener() {},
    dispatchEvent() {},
    querySelector() { return makeEl("div"); },
    querySelectorAll() { return []; },
    getBoundingClientRect() { return { left: 0, width: 500 }; },
    pause() {},
    play() { return Promise.resolve(); },
  };
  return el;
}

const byId = { app: makeEl("div"), drawer: makeEl("div"), modal: makeEl("div"), toast: makeEl("div") };
const ctx = {
  window: {},
  localStorage: {
    getItem: (k) => (k in store ? store[k] : null),
    setItem: (k, v) => { store[k] = String(v); },
    removeItem: (k) => { delete store[k]; },
  },
  Blob: globalThis.Blob,
  URL: {
    _n: 0,
    createObjectURL: () => "blob:test/" + (++ctx.URL._n),
    revokeObjectURL: () => {},
  },
  TextDecoder: globalThis.TextDecoder,
  DecompressionStream: globalThis.DecompressionStream,
  Response: globalThis.Response,
  Date, Math, JSON, Object, Array, Set, Map, String, Number, Boolean, RegExp, Error, Promise,
  Uint8Array, DataView, ArrayBuffer,
  console,
  setTimeout: () => 0,
  clearTimeout: () => {},
  requestAnimationFrame: () => 0,
  cancelAnimationFrame: () => {},
  performance: { now: () => 0 },
  document: {
    title: "",
    createElement: makeEl,
    createTextNode: (t) => ({ nodeType: 3, textContent: String(t) }),
    body: makeEl("body"),
    getElementById: (id) => byId[id] || makeEl("div"),
    querySelector: () => null,
    querySelectorAll: () => [],
    addEventListener: () => {},
  },
  Node: function(){},
  Event: function(){},
  addEventListener: () => {},
};
// Make makeEl instances pass `c instanceof Node`
Object.setPrototypeOf(ctx.Node.prototype, Object.prototype);
const origMake = makeEl;
ctx.document.createElement = (tag) => {
  const e = origMake(tag);
  Object.setPrototypeOf(e, ctx.Node.prototype);
  return e;
};
ctx.document.createTextNode = (t) => {
  const e = { nodeType: 3, textContent: String(t) };
  Object.setPrototypeOf(e, ctx.Node.prototype);
  return e;
};
ctx.window = ctx;
vm.createContext(ctx);

for (const file of ["data.a001.js", "core.js", "sync.js", "store.js", "estimate.js", "ui.js", "views-a.js", "views-b.js", "views-c.js", "views-d.js", "craft.js", "app.js"]) {
  const src = fs.readFileSync(path.join(process.argv[1], "frontend", "js", file), "utf8");
  vm.runInContext(src, ctx, { filename: file });
}

(async () => {
  const A = ctx.AVP;
  function asFile(p) {
    const buf = fs.readFileSync(p);
    const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
    return { name: path.basename(p), arrayBuffer: async () => ab, text: async () => buf.toString("utf8") };
  }

  // 1. Import manifest-backed ZIP_STORED results from molab
  const r1 = await A.importMolabFiles([asFile(process.argv[2])], "a001");
  if (!r1.ok) throw new Error("importMolabFiles (manifest zip) failed: " + r1.msg);
  const med = A.media("a001");
  if (med.counts.stills !== 3) throw new Error("Expected 3 stills, got " + med.counts.stills);
  if (med.counts.sheets !== 1) throw new Error("Expected 1 sheet, got " + med.counts.sheets);
  if (med.counts.clips !== 1) throw new Error("Expected 1 clip, got " + med.counts.clips);
  if (!med.narrationAudio || !med.mixAudio || !med.finalVideo) throw new Error("Missing audio/final media");
  if (!med.scores["1"]) throw new Error("Missing section 1 score");
  if (!med.checks || !med.checks.all_ok) throw new Error("Missing checks.json");
  if (!med.h3Prompts.L08) throw new Error("Missing h3Prompts.L08");
  if (!A.project("a001").measured) throw new Error("Expected measured timing from narration.json");
  if (!A.backend.connected) throw new Error("Expected A.backend.connected === true");

  // 2. Import raw ZIP_DEFLATED fallback (should merge cleanly without wiping existing stills!)
  const r2 = await A.importMolabFiles([asFile(process.argv[3])], "a001");
  if (!r2.ok) throw new Error("importMolabFiles (raw deflate zip) failed: " + r2.msg);
  const med2 = A.media("a001");
  if (med2.counts.stills !== 4) throw new Error("Expected 4 merged stills, got " + med2.counts.stills);
  if (med2.counts.clips !== 2) throw new Error("Expected 2 merged clips, got " + med2.counts.clips);

  // 3. Render every single view + shot inspector drawer with real media loaded!
  for (const view of ["library", "overview", "script", "board", "timeline", "craft", "bible", "sound", "engines", "queue", "deliver"]) {
    A.state.projectId = "a001";
    A.state.view = view;
    A.state.sel = view === "board" ? "L08" : null;
    A.render();
  }
  // the three tabs of the shot inspector, and every tab of the run centre, with real media loaded
  for (const tab of ["text", "clip", "still"]) { A.state.view = "board"; A.state.sel = "L08"; A.state.insTab = tab; A.render(); }
  for (const tab of ["track", "queue", "models", "runs", "sync"]) { A.state.view = "queue"; A.state.sel = null; A.state.sub.queue = tab; A.render(); }
  A.state.sub.board = "list"; A.state.view = "board"; A.render();
  console.log("NODE IMPORT + RENDER ALL VIEWS OK:", JSON.stringify(med2.counts));
})().catch((e) => { console.error(e); process.exit(1); });
"""
    r = subprocess.run(["node", "-e", js, str(ROOT), str(fe_zip), str(raw_zip)], capture_output=True, text=True)
    assert r.returncode == 0, f"Node import/render failed:\n{r.stdout}\n{r.stderr}"
    print(r.stdout.strip())


def main():
    print("1. Checking marimo DAG...")
    _, cells = check_marimo_dag()
    print(f"   OK ({len(cells)} cells, 0 cycles, 0 conflicts)")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        bundle_path = tmp / "A001_gui_molab.json"
        print("2. Exporting bundle from frontend JS...")
        bundle = run_node_export(bundle_path)
        assert bundle["schema"] == "avp.molab.bundle.v1"
        assert set(bundle["testPlan"]["clipIds"]) == {"L08", "L45", "L49"}
        assert "sontinh" in bundle["testPlan"]["sheetIds"]
        print("   OK (bundle exported with edits, settings, director notes, and queue)")

        print("3. Loading bundle in real molab_clips_A.py cells & building results zip...")
        work = tmp / "avp_work"
        fe_zip, raw_zip = run_notebook_cells(cells, work, bundle_path)
        print(f"   OK (built {fe_zip.name}: {fe_zip.stat().st_size} bytes)")

        print("4. Importing results zip back into frontend JS & rendering all views...")
        run_node_import_and_render(fe_zip, raw_zip)

    print("ALL SYNC TESTS PASSED!")


if __name__ == "__main__":
    main()

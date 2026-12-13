"""A new molab session gets back what earlier sessions made (step 0e of molab_clips_A.py).

No GPU, no network, no model. Two "sessions" are played on this machine with tiny synthetic files:
  session A  makes a narration, pictures, a clip with sound, a music cue, and ships a result package to a folder
             that stands for the sync target;
  session B  starts with an empty disk, presses the restore button, and must then find the narration (same
             timing), the start frames, the clip, the music cue and the director's prompt, so that the plan,
             the mix and the render work on the whole film without making anything again.
Also checked: frames queued to be drawn again are not brought back, a package of another film is refused, a
clip made in the new session wins over the copy brought back, and brought-back frames are not shipped again.
  session D  the studio on this machine takes in session A's package, the operator "edits" the clip, the studio
             writes its library pack into the sync folder, and a new session restores from THAT pack: the edited
             clip (its sound taken from inside the video file), the model it was made with, the lossless narration.

Run:  .venv/Scripts/python.exe tests/library_restore_test.py
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import time
import types
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "molab_clips_A.py"
if not NB.exists():
    NB = ROOT / "molab_clips_A.py"
M = "# ---------------------------------------------------------------- "


class Widget:
    def __init__(self, value):
        self.value = value


class Upload:
    def __init__(self, contents):
        self.contents = contents


def load_cells(nb: Path = NB):
    import marimo._ast.load as ml
    return list(ml.load_app(str(nb))._cell_manager.cell_data())


def session(cells, work: Path, sync: Path, *, restore=False, bundle=None):
    """Run the cells a session needs up to step 0e, the way marimo would. Returns (env, run)."""
    import imageio_ffmpeg
    import marimo as mo
    import numpy as np
    import soundfile as sf
    import torch
    from PIL import Image, ImageOps

    os.environ["AVP_FULL_WORK"] = str(work)
    os.environ["AVP_SYNC"] = f"dir:{sync}"
    if "resource" not in sys.modules:
        sys.modules["resource"] = types.SimpleNamespace(RUSAGE_SELF=0, getrusage=lambda _: types.SimpleNamespace(ru_maxrss=0))
    env = {"mo": mo, "np": np, "sf": sf, "torch": torch, "Image": Image, "ImageOps": ImageOps,
           "FFMPEG": imageio_ffmpeg.get_ffmpeg_exe(), "STORE": {},
           "frontend_file": Widget([Upload(json.dumps(bundle).encode("utf-8"))] if bundle else []),
           "clear_fe_btn": Widget(False), "fe_run_btn": Widget(False), "drive_btn": Widget(False),
           "ship_btn": Widget(False), "restore_btn": Widget(restore),
           # stand-ins for functions of cells that load models
           "loudness": lambda _p: {"I": -16.0, "TP": -3.0, "LRA": 5.0, "thresh": -26.0, "offset": 0.0},
           "run_ffmpeg": lambda _a: "", "free_gpu": lambda *a: None, "snap": lambda k: "", "local_snap": lambda k: None,
           "sheet_path": lambda cid: work / "none.png"}
    try:
        import cv2
        env["cv2"] = cv2
    except Exception:
        pass

    def run(needle):
        cell = next(cd.cell for cd in cells if needle in cd.code)
        _out, defs = cell.run(**{k: env[k] for k in cell.refs if k in env})
        env.update(defs)

    for needle in (M + "0a. the film packed into this file", M + "settings", M + "the script (v2)", M + "helpers",
                   M + "0b. load & apply frontend bundle", M + "the same lines in Vietnamese", M + "all buttons and inputs",
                   M + "0d. sync out", M + "0e. bring earlier results", M + "narration functions"):
        run(needle)
    return env, run


def tiny_media(ff: str, tmp: Path):
    mp4, wav = tmp / "clip.mp4", tmp / "tone.wav"
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=160x96:r=24:d=1", "-pix_fmt",
                    "yuv420p", str(mp4)], check=True)
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=330:d=2:r=48000", "-ac", "2",
                    str(wav)], check=True)
    return mp4, wav


def main():
    import numpy as np
    import soundfile as sf
    from PIL import Image

    cells = load_cells()
    with tempfile.TemporaryDirectory(prefix="avp_restore_") as td:
        tmp = Path(td)
        sync = tmp / "sync"
        sync.mkdir()

        # ------------------------------------------------------------ session A: make things, ship a package
        a, run_a = session(cells, tmp / "work_a", sync)
        clip, tone = tiny_media(a["FFMPEG"], tmp)
        work, lines = a["WORK"], a["LINES"]
        (work / "audio").mkdir(parents=True, exist_ok=True)
        narr_wav = work / "audio" / "narration.wav"
        total = len(lines) * 3.0 + 5.8
        t = np.arange(int(total * 48000)) / 48000
        sf.write(narr_wav, (0.2 * np.sin(2 * np.pi * 220 * t)).astype(np.float32), 48000, subtype="PCM_16")
        timeline = [{"line": i + 1, "start": 2.6 + i * 3.0, "end": 5.1 + i * 3.0, "marks": []} for i in range(len(lines))]
        key = a["narration_key"]("kokoro")
        (work / "narration.json").write_text(json.dumps({
            "wav": str(narr_wav), "total_s": total, "timeline": timeline, "engine": "kokoro", "voice": a["VOICE"],
            "lines_key": key, "take": 0}), encoding="utf-8")
        for sid, col in (("L08", (200, 60, 40)), ("L45", (40, 120, 200))):
            Image.new("RGB", (320, 180), col).save(a["STILLS"] / f"{sid}_deadbeef1234.png")
        Image.new("RGB", (128, 128), (160, 120, 80)).save(a["STILLS"] / "sheet_sontinh_cafe12345678.png")
        made = a["CLIPS"] / "L08_p0_124f_abcd12345678.mp4"
        made.write_bytes(clip.read_bytes())
        made.with_suffix(".wav").write_bytes(tone.read_bytes())
        (a["AUDIO"] / "score").mkdir(parents=True, exist_ok=True)
        (a["AUDIO"] / "score" / "sec1_1234abcd.wav").write_bytes(tone.read_bytes())
        prompt = {"by": "director", "src": "x", "visual": "0-2 s: clouds turn.", "sound": "Thunder."}
        (work / "h3_prompts.json").write_text(json.dumps({"L08": prompt}), encoding="utf-8")
        run_a(M + "8a. package results zip for frontend")
        pkg, _note = a["ship_results"]("new")
        shipped = sorted((sync / "A001" / "results").glob("*.zip"))
        assert pkg is not None and len(shipped) == 1, shipped
        with zipfile.ZipFile(shipped[0]) as z:
            mf = json.loads(z.read("manifest.json"))
            assert mf["lossless"]["narration"] in z.namelist() and mf["lossless"]["scores"]["1"] in z.namelist(), mf["lossless"]
        print(f"A. session {a['SESSION']['id']}: package {shipped[0].name} ({shipped[0].stat().st_size // 1024} KB) "
              "with lossless narration and music")

        # ------------------------------------------------------------ session B: empty disk, press restore
        b, run_b = session(cells, tmp / "work_b", sync, restore=True)
        assert b["SESSION"]["id"] != a["SESSION"]["id"] and b["lib_version"] == 1
        wb = b["WORK"]
        info = json.loads((wb / "narration.json").read_text(encoding="utf-8"))
        assert info["restored"] == shipped[0].name and info["lines_key"] == key and Path(info["wav"]).is_file()
        got = sf.info(info["wav"])
        assert got.samplerate == 48000 and got.channels == 1 and abs(got.duration - total) < 0.05, got
        up = b["UPLOAD"]
        assert Image.open(up / "L08.png").size == (320, 180) and (up / "L08.restored").exists() and (up / "L45.png").exists()
        assert (up / "sheet_sontinh.png").exists() and (up / "sheet_sontinh.restored").exists()
        hit = b["lib_clip"]("L08")
        assert hit and hit[0].stat().st_size == clip.stat().st_size and hit[1] is not None and hit[1].suffix == ".wav"
        assert b["lib_score"](1) is not None and sf.info(str(b["lib_score"](1))).duration > 1.5
        assert json.loads((wb / "h3_prompts.json").read_text(encoding="utf-8"))["L08"] == prompt
        # the pipeline itself now sees them: narration cached, plan built, the clip in use, the music cue
        b["voice_pick"], b["narr_btn"], b["vox_install_btn"] = Widget("kokoro"), Widget(False), Widget(False)
        b["vox_install"] = lambda: ""
        for needle in ("1. narration", "shot plan functions", "2. shot plan", "units: what one video-model call makes",
                       "video functions", "score functions (MiniMax Music 3)"):
            run_b(M + needle)
        assert b["narration"] and b["narration"]["restored"] == shipped[0].name, "the narration cell did not take it"
        unit = next(u for u in b["units"] if u["id"] == "L08")
        still = up / "L08.png"
        use = b["clip_in_use"](unit, still)
        assert use and use[0] == [hit[0]] and use[2] == hit[1], use
        assert b["clip_audio_files"](unit, still) == hit[1]
        sc = b["score_files"](b["narration"])
        assert sc[1][0] == b["lib_score"](1), sc.get(1)
        print(f"B. session {b['SESSION']['id']}: narration ({got.duration:.0f} s, same timing), 2 start frames, "
              f"1 sheet, clip L08 with sound, music of section 1, the director's prompt; {len(b['units'])} units planned")

        # a clip made in this session is newer than the copy brought back: it wins; an older one does not
        mode = next(iter(b["SPEED_MODES"]))
        fresh = b["shot_parts_on_disk"](unit, still, mode)[0]
        fresh.write_bytes(clip.read_bytes())
        os.utime(fresh, (time.time() + 5, time.time() + 5))
        assert b["clip_in_use"](unit, still)[0] == [fresh]
        os.utime(fresh, (time.time() - 3600, time.time() - 3600))
        assert b["clip_in_use"](unit, still)[0] == [hit[0]]
        fresh.unlink()
        # what was brought back is not shipped again as if it were new
        run_b(M + "8a. package results zip for frontend")
        with zipfile.ZipFile(io.BytesIO(b["build_frontend_zip"]("all"))) as z:
            mf2 = json.loads(z.read("manifest.json"))
        assert not mf2["stills"] and not mf2["sheets"] and not mf2["clips"], (mf2["stills"], mf2["sheets"], mf2["clips"])
        # pressing again changes nothing; a pack of another film put in by hand is refused
        other = b["LIB_IN"] / "ZZ99_thu_vien_x.zip"
        with zipfile.ZipFile(other, "w") as z:
            z.writestr("manifest.json", json.dumps({"projectCode": "ZZ99", "clips": {"L08": {"video": "clips/L08.mp4"}}}))
            z.writestr("clips/L08.mp4", b"not this film")
        run_b(M + "0e. bring earlier results")
        st = json.loads((wb / "library" / "library.json").read_text(encoding="utf-8"))
        assert b["lib_version"] == 2 and len(st["packs"]) == 2 and st["packs"][1]["got"]["clips"] == 0
        assert b["lib_clip"]("L08")[0].stat().st_size == clip.stat().st_size
        print("   a clip made in the new session wins over the copy; restored files are not shipped again; "
              "a pack of another film is refused")

        # ------------------------------------------------------------ session C: L08 is queued to be drawn again
        bundle = {"schema": "avp.molab.bundle.v1", "exportedAt": "2026-12-13T10:00:00Z", "project": {"code": "A001"},
                  "settings": {"video": "pika768"}, "lines": [],
                  "testPlan": {"stillIds": ["L08"], "redo": {"stills": {"L08": 1}}}}
        c, _run_c = session(cells, tmp / "work_c", sync, restore=True, bundle=bundle)
        assert not (c["UPLOAD"] / "L08.png").exists() and (c["UPLOAD"] / "L45.png").exists()
        assert c["lib_clip"]("L08")[2]["model"] == "", "the package was made without a studio setting"
        print("C. a frame queued to be drawn again is not brought back; the others are")

        # ------------------------------------------------------------ session D: the studio's library pack
        import importlib
        os.environ["AVP_FILMS"] = str(tmp / "films")
        os.environ["AVP_STUDIO_CONFIG"] = str(tmp / "cfg.json")
        (tmp / "cfg.json").write_text(json.dumps({"watch_downloads": False, "sync_dir": str(sync)}), encoding="utf-8")
        sys.path.insert(0, str(NB.parent.parent if NB.parent.name == "notebooks" else NB.parent))
        studio = importlib.import_module("studio")
        took = studio.ingest(shipped[0], "test", "A001")
        fd = studio.film_dirs()["A001"]
        ix = studio.build_index(fd)
        assert took["run"] == "r001" and "L08" in ix["clips"] and ix["clips"]["L08"][-1]["audio"], ix["clips"]
        # an edit made on this machine: a clip with its sound inside the video file, and its side file
        edited = fd / "local/clips/L08_edit1234.mp4"
        subprocess.run([a["FFMPEG"], "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=160x96:r=24:d=1", "-f", "lavfi",
                        "-i", "sine=f=880:d=1:r=48000", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(edited)], check=True)
        studio.write_json(fd / "local/clips/L08.json", {"id": "L08", "out": "local/clips/L08_edit1234.mp4", "at": time.time(),
                                                         "from": ix["clips"]["L08"][-1]["src"], "recipe": {"sat": 1.1}})
        ix = studio.build_index(fd)
        use = ix["clips"]["L08"][-1]
        assert use["run"] == "local", use
        items = {"stills": {k: v[-1]["src"] for k, v in ix["stills"].items()}, "sheets": {k: v[-1]["src"] for k, v in ix["sheets"].items()},
                 "scores": {k: v[-1]["src"] for k, v in ix["scores"].items()},
                 "clips": {"L08": {"src": use["src"], "audio": None, "from": use.get("from")}}}
        lib = studio.make_library(fd, {"items": items, "settings": {}}, {})
        assert lib["synced"] and lib["counts"] == {"stills": 2, "sheets": 1, "clips": 1, "scores": 1, "narration": True}, lib
        d, _run_d = session(cells, tmp / "work_d", sync, restore=True)
        st = json.loads((d["WORK"] / "library" / "library.json").read_text(encoding="utf-8"))
        assert [x["name"] for x in st["packs"]] == [lib["name"]], "the library pack must be used instead of the result packages"
        hit = d["lib_clip"]("L08")
        assert hit[0].stat().st_size == edited.stat().st_size and hit[2]["edited"] and hit[1] is not None, hit
        assert abs(sf.info(str(hit[1])).duration - 1.0) < 0.15, "the sound of an edited clip comes from inside its video"
        assert hit[2]["model"] == "", "session A was made without a studio setting, so no model is claimed"
        nd = json.loads((d["WORK"] / "narration.json").read_text(encoding="utf-8"))
        assert nd["restored"] == lib["name"] and st["narration"]["lossless"] and abs(sf.info(nd["wav"]).duration - total) < 0.05
        assert (d["UPLOAD"] / "L08.png").exists() and (d["UPLOAD"] / "sheet_sontinh.png").exists() and d["lib_score"](1) is not None
        print(f"D. studio library pack {lib['name']} ({lib['size'] // 1024} KB) -> new session: the edited clip with its own sound, "
              "lossless narration, frames, sheet and music")
    print("LIBRARY RESTORE TEST PASSED")


if __name__ == "__main__":
    main()

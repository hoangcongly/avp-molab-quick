"""The sound of a film that is NOT the built-in one, through the notebook's own mixer, on this machine.

No GPU and no model: the mixer is numpy and ffmpeg. A two-line film is exported by the studio as a single source
file with its own background sound, its own effect file and its own clip look; the notebook's cells read that
file; then the real mixing cell runs on a synthetic voice track.
Checked: the film's fields arrive (look, background sound per section, effect file, music/upscale/narration
requests), its own effect is placed where its line starts, an effect name nobody can make is reported and not
fatal, the sound of a clip lands in its own stem, and a film with no background sound and no effects still mixes
to the target loudness (this used to give a silent file).

Run:  .venv/Scripts/python.exe tests/mix_film_test.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))
M = "# ---------------------------------------------------------------- "


def main():
    import numpy as np
    import soundfile as sf
    import library_restore_test as L

    with tempfile.TemporaryDirectory(prefix="avp_mix_") as td:
        tmp = Path(td)
        os.environ["AVP_FILMS"] = str(tmp / "films")
        os.environ["AVP_STUDIO_CONFIG"] = str(tmp / "cfg.json")
        import studio

        ff = studio.ffmpeg_exe()
        gong = tmp / "gong.wav"
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=140:d=1.5:r=48000", "-af",
                        "afade=t=out:st=0.1:d=1.4", str(gong)], check=True)
        fd = studio.ensure_film("P002", "Thánh Gióng")
        up = studio.upload_sfx(fd, "gong", gong.read_bytes(), "gong.wav")
        b = {"schema": "avp.molab.bundle.v1", "exportedAt": "2026-12-13T10:00:00Z", "project": {}, "settings": {"video": "pika480"}}
        b["project"].update(id="p002", code="P002", title="Thánh Gióng", titleEn="Saint Giong", subtitle="", titleAfterLine=0,
                             dissolveInto=None, sections=[{"id": 1, "name": "Mở đầu", "en": "Opening"}], characters=[],
                             production={"title": "Saint Giong", "style": "Woodblock print, red and black.",
                                         "clipLook": "woodblock print", "ambience": {"1": "wind"},
                                         "ambienceWords": {"1": "Wind moves over dry rice fields."},
                                         "sfx": [{"id": "gong", "name": "Chiêng", "words": "A bronze gong rings out.", "gain": -6, "offset": 0.2}]})
        b["lines"] = [{"sec": 1, "text": "A child who never spoke asked for an iron horse.", "voice": "even", "pause": 0.6, "int": 3,
                       "sfx": [], "shots": [{"phrase": None, "picture": "a small boy beside a huge iron horse", "motion": "he looks up"}]},
                      {"sec": 1, "text": "Then he grew.", "voice": "punch", "pause": 0.8, "int": 5, "sfx": ["gong", "nope"],
                       "shots": [{"phrase": None, "picture": "a giant young man in iron armour", "motion": "he stands"}]}]
        b["shotNotes"], b["jobs"] = {}, []
        b["testPlan"] = {"wantNarration": True, "wantAllStills": False, "stillIds": [], "sheetIds": [], "wantAllClips": False,
                         "clipIds": [], "directorIds": [], "scoreIds": [1], "wantMix": True, "wantRender": True,
                         "wantUpscale": True, "redo": {"narration": 2, "scores": {"1": 3}}}
        res = studio.make_source("P002", {"bundle": b, "attach": [{"kind": "sfx", "id": "gong", "src": up["src"]}]})
        assert res["attached"] == ["gong"], res

        env, run = L.session(L.load_cells(Path(res["path"])), tmp / "work", tmp / "sync")
        film, plan = env["FILM"], env["FRONTEND_CFG"]["plan"]
        assert film["code"] == "P002" and film["clip_look"] == "woodblock print" and film["ambience"] == {1: "wind"}, film
        assert film["ambience_words"] == {1: "Wind moves over dry rice fields."}
        fx = film["sfx"]["gong"]
        assert Path(fx["file"]).read_bytes() == gong.read_bytes() and fx["gain"] == -6.0 and fx["offset"] == 0.2, fx
        assert plan["score_ids"] == [1] and plan["want_upscale"] and plan["redo"]["narration"] == 2, plan
        print("1. P002 source: clip look, wind under section 1, its own gong file, music/upscale/narration requests arrive")

        # a voice track with sound where the two lines are spoken
        sr, total = 48000, 15.0
        tl = [{"line": 1, "start": 2.6, "end": 6.0, "marks": []}, {"line": 2, "start": 6.8, "end": 9.0, "marks": []}]
        t = np.arange(int(total * sr)) / sr
        voice = np.zeros_like(t, dtype=np.float32)
        rng = np.random.default_rng(3)
        for seg in tl:
            m = (t >= seg["start"]) & (t < seg["end"])
            voice[m] = (0.25 * np.sin(2 * np.pi * 180 * t[m]) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t[m]))
                        + 0.02 * rng.standard_normal(int(m.sum()))).astype(np.float32)
        wav = tmp / "voice.wav"
        sf.write(wav, voice, sr, subtype="PCM_16")
        narr = {"wav": str(wav), "total_s": total, "timeline": tl, "engine": "kokoro"}
        env["narration"] = narr
        for needle in ("model store, downloads, ffmpeg", "shot plan functions", "2. shot plan",
                       "sound synthesis (numpy only, own work)", "score functions (MiniMax Music 3)", "mixing functions"):
            run(M + needle)
        assert len(env["shots"]) == 2, [s["id"] for s in env["shots"]]
        clip_wav = tmp / "clip.wav"
        sf.write(clip_wav, (0.1 * rng.standard_normal((3 * sr, 2))).astype(np.float32), sr)
        info = env["build_mix"](narr, amb_mode="both", clip_audio=[(2.6, 3.0, clip_wav, 4)])
        stems = {p.stem: sf.read(str(p), dtype="float32")[0] for p in (env["AUDIO"] / "stems").glob("*.wav")}
        assert set(stems) == {"voice", "music", "effects", "scene", "mix_no_music"}, sorted(stems)
        at = [a for a, name in info["sfx"] if name == "gong"]
        assert at and abs(at[0] - 7.0) < 0.01 and info["sfx_unknown"] == ["nope"] and info["ambience"] == {"1": "wind"}, info["sfx"]
        rms = lambda x, a, c: float(np.sqrt(np.mean(x[int(a * sr):int(c * sr)] ** 2)))
        assert rms(stems["scene"], 3.0, 5.0) > 1e-4 and rms(stems["scene"], 7.0, 14.0) < 1e-6, "clip sound must sit in its slot"
        assert rms(stems["effects"], 7.05, 7.6) > 4 * rms(stems["effects"], 11.0, 14.0) > 0, "the gong must stand over the wind"
        assert info["h3_sound_shots"] == 1 and abs(info["loudness"]["I"] + 14.0) <= 1.0, info["loudness"]
        print(f"2. mix: gong at {at[0]:.2f} s (line 2 starts 6.80 + 0.2), 'nope' reported, wind bed, clip sound in its own stem, "
              f"{info['loudness']['I']:.1f} LUFS / {info['loudness']['TP']:.1f} dBTP")

        # the same film with no background sound and no effects at all
        film["ambience"][1] = "none"
        for ln in env["LINES"]:
            ln["sfx"] = ()
        info2 = env["build_mix"](narr, amb_mode="synth")
        mix, _ = sf.read(info2["mix"], dtype="float32")
        fx2, _ = sf.read(str(env["AUDIO"] / "stems" / "effects.wav"), dtype="float32")
        assert np.isfinite(mix).all() and float(np.abs(mix).max()) > 0.05 and float(np.abs(fx2).max()) == 0.0
        assert abs(info2["loudness"]["I"] + 14.0) <= 1.0 and not info2["sfx"], info2["loudness"]
        print(f"3. no background sound, no effects: still a real mix ({info2['loudness']['I']:.1f} LUFS), effects stem silent")
    print("MIX FILM TEST PASSED")


if __name__ == "__main__":
    main()

"""Integration test of studio.py with tiny synthetic media (320x180, 2 seconds). No model, no network.

Starts the server on a spare local port with its own empty films folder, then checks: a result package dropped into
the sync folder is taken in by itself; the molab status file is read; the asset index and measured timings are right;
the light edits (picture, clip, remix, rough cut) produce files; the single source file is valid Python and carries
the film; nothing is overwritten by a second package; the server refuses requests that do not come from this machine.

Run:  .venv/Scripts/python.exe tests/studio_test.py
"""
import base64
import io
import json
import os
import py_compile
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = 8791
BASE = f"http://127.0.0.1:{PORT}"


def call(path, body=None, raw=None, headers=None, method=None):
    data = raw if raw is not None else (json.dumps(body).encode("utf-8") if body is not None else None)
    req = urllib.request.Request(BASE + path, data=data, method=method or ("POST" if data is not None else "GET"),
                                 headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


def api(path, body=None, raw=None):
    code, data, _ = call(path, body, raw)
    out = json.loads(data.decode("utf-8"))
    assert code == 200 and not out.get("error"), (path, code, out)
    return out


def wait(cond, what, seconds=40):
    t0 = time.time()
    while time.time() - t0 < seconds:
        v = cond()
        if v:
            return v
        time.sleep(0.4)
    raise AssertionError("timeout: " + what)


def make_package(tmp: Path, ff: str, name: str, session: str, clip_id: str, stills: list[str], with_audio=True,
                 code="T001") -> Path:
    import numpy as np
    import soundfile as sf
    from PIL import Image

    src = tmp / ("pkg_" + name)
    (src / "stills").mkdir(parents=True)
    (src / "clips").mkdir()
    for k, sid in enumerate(stills):
        arr = np.zeros((180, 320, 3), dtype=np.uint8)
        arr[..., 0] = np.linspace(40, 220, 320, dtype=np.uint8)[None, :]
        arr[..., 1] = (60 + 40 * k) % 256
        arr[..., 2] = np.linspace(200, 30, 180, dtype=np.uint8)[:, None]
        Image.fromarray(arr).save(src / "stills" / f"{sid}_abc123.png")
    subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=2",
                    "-f", "lavfi", "-i", "sine=f=330:d=2", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(src / "clips" / f"{clip_id}_p0_test.mp4")], check=True)
    if with_audio:
        (src / "stems").mkdir()
        t = np.arange(48000 * 3) / 48000
        for stem, f in (("voice", 220), ("music", 440), ("effects", 880)):
            sf.write(src / "stems" / f"{stem}.wav", (0.2 * np.sin(2 * np.pi * f * t)).astype("float32"), 48000)
        sf.write(src / "mix_preview.wav", (0.2 * np.sin(2 * np.pi * 300 * t)).astype("float32"), 48000)
        (src / "mix.json").write_text(json.dumps({"loudness": {"I": -14.1, "TP": -1.6, "LRA": 6.2}, "music": "test"}))
    log = [{"stage": "still", "shot": s, "wall_s": 3.5 + i} for i, s in enumerate(stills)]
    log.append({"stage": "clip", "shot": clip_id, "frames": 121, "wall_s": 72.0, "peak_vram_gib": 41.5,
                "mode": [6, 0.0, 0.0, "pika_h3", [1344, 768]]})
    (src / "run_log.jsonl").write_text("\n".join(json.dumps(x) for x in log), encoding="utf-8")
    (src / "manifest.json").write_text(json.dumps({"schema": "avp.molab.results.v1", "projectCode": code,
                                                    "session": session, "scope": "new", "source": "s001",
                                                    "machine": "test"}), encoding="utf-8")
    out = tmp / name
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for p in sorted(src.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(src).as_posix())
    return out


def main():
    import imageio_ffmpeg

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix="avp_studio_test_") as td:
        tmp = Path(td)
        films, sync = tmp / "films", tmp / "sync"
        (sync / "T001" / "results").mkdir(parents=True)
        cfg = tmp / "cfg.json"
        cfg.write_text(json.dumps({"watch_downloads": False, "sync_dir": str(sync), "poll_seconds": 0.5}), encoding="utf-8")
        env = dict(os.environ, AVP_FILMS=str(films), AVP_STUDIO_CONFIG=str(cfg), AVP_STUDIO_PORT=str(PORT),
                   PYTHONIOENCODING="utf-8")
        srv = subprocess.Popen([sys.executable, str(ROOT / "studio.py")], env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT)
        try:
            wait(lambda: _up(), "server start", 20)
            ping = api("/api/ping")
            assert ping["ffmpeg"] and ping["pil"] and ping["notebook"], ping
            print("1. server up:", ping["version"], "| films", Path(ping["films"]).name)

            # a film gets its folder the moment it is saved
            state = {"id": "t001", "def": {"id": "t001", "code": "T001", "title": "Phim thử", "lines": []}, "overrides": {},
                     "settings": {}, "jobs": [], "edits": {}, "picks": {}, "stamp": 1}
            res = api("/api/film/T001/save", {"title": "Phim thử: Thánh Gióng", "state": state})
            fd = films / res["dirName"]
            assert res["dirName"].startswith("T001_") and all((fd / d).is_dir() for d in
                                                               ("source", "inbox", "runs", "local/stills", "local/clips",
                                                                "local/audio", "exports", "history")), res
            print("2. film folder:", res["dirName"], sorted(p.name for p in fd.iterdir()))

            # the notebook's status file and a result package arrive in the sync folder
            status = {"schema": "avp.molab.status.v1", "film": "T001", "session": "sess-1", "updatedAt": time.time(),
                      "job": {"stage": "clip", "label": "Tạo clip", "total": 4, "done": 1, "finished": False, "avgS": 72.0,
                              "etaS": 216}, "stages": {}, "events": [], "errors": [], "packages": []}
            (sync / "T001" / "status.json").write_text(json.dumps(status), encoding="utf-8")
            pk1 = make_package(tmp, ff, "T001_ket_qua_sess-1_p01.zip", "sess-1", "L08", ["L08", "L45"])
            (sync / "T001" / "results" / pk1.name).write_bytes(pk1.read_bytes())
            film = wait(lambda: (lambda f: f if f["runs"] else None)(api("/api/film/T001")), "package taken in")
            run, ix = film["runs"][0], film["index"]
            assert run["id"] == "r001" and run["session"] == "sess-1" and len(run["parts"]) == 1, run
            assert set(ix["stills"]) == {"L08", "L45"} and set(ix["clips"]) == {"L08"}, ix
            assert ix["stems"] and set(ix["stems"]["files"]) == {"voice", "music", "effects"}, ix["stems"]
            assert ix["mix"] and ix["mix"][0]["info"]["loudness"]["I"] == -14.1
            assert run["timings"]["still||"]["n"] == 2 and run["timings"]["clip|pika_h3|768"]["median_s"] == 72.0, run["timings"]
            assert (sync / "T001" / "results" / pk1.name).exists(), "the original in the sync folder must stay"
            poll = wait(lambda: (lambda r: r if r["status"].get("T001") else None)(api("/api/poll")), "status read")
            assert poll["status"]["T001"]["job"]["done"] == 1
            print("3. package taken in by itself:", run["id"], run["counts"], "| timings", sorted(run["timings"]))

            # media with a byte range (video seeking needs it)
            code, data, hdr = call("/media/T001/" + ix["clips"]["L08"][0]["src"], headers={"Range": "bytes=0-99"})
            assert code == 206 and len(data) == 100 and hdr["Content-Range"].startswith("bytes 0-99/"), (code, hdr)

            def job(kind, body):
                j = api("/api/film/T001/job", dict(body, kind=kind))
                done = wait(lambda: next((x for x in api("/api/poll")["jobs"] if x["id"] == j["id"] and
                                          x["status"] in ("done", "error")), None), kind + " job", 90)
                assert done["status"] == "done", done
                return done

            # light edits on this machine
            j = job("still", {"id": "L08", "src": ix["stills"]["L08"][0]["src"],
                              "recipe": {"bright": 0.1, "contrast": 1.2, "zoom": 1.3, "x": 0.4, "rotate": 3, "warm": 0.3,
                                         "vignette": 0.4, "sharpen": 0.3, "flip": True}})
            assert (fd / j["result"]["src"]).stat().st_size > 1000
            j = job("clip", {"id": "L08", "src": ix["clips"]["L08"][0]["src"], "slot": 3.0,
                             "recipe": {"trimStart": 0.25, "speed": 1.25, "zoom": 1.2, "sat": 1.2, "fadeIn": 0.2,
                                        "fadeOut": 0.3, "vol": -3, "sharpen": 0.2}})
            assert j["result"]["dur"] == 3.0 and (fd / j["result"]["src"]).stat().st_size > 1000, j
            j = job("remix", {"recipe": {"voice": 2, "music": -6, "musicFade": 1, "target": -14},
                              "stems": ix["stems"]["files"]})
            assert (fd / j["result"]["src"]).stat().st_size > 1000
            film = api("/api/film/T001")
            ix = film["index"]
            assert [v["run"] for v in ix["stills"]["L08"]] == ["r001", "local"], ix["stills"]["L08"]
            assert [v["run"] for v in ix["clips"]["L08"]] == ["r001", "local"] and ix["mix"][-1]["run"] == "local"
            segs = [{"id": "L08", "frames": 72, "video": ix["clips"]["L08"][-1]["src"], "offset": 0},
                    {"id": "L45", "frames": 48, "still": ix["stills"]["L45"][-1]["src"]}, {"id": "L46", "frames": 24}]
            j = job("assemble", {"segments": segs, "audio": ix["mix"][-1]["src"], "height": 540})
            out = fd / j["result"]["src"]
            assert out.stat().st_size > 2000 and j["result"]["withClip"] == 1, j
            print("4. light edits: picture, clip (3,0 s), remix, rough cut ->", out.name, out.stat().st_size, "bytes")

            # the single source for molab
            bundle = {"schema": "avp.molab.bundle.v1", "project": {"code": "T001", "title": "Thánh Gióng"},
                      "testPlan": {"clipIds": ["L08"], "redo": {"clips": {"L08": 1}}}}
            src = api("/api/film/T001/source", {"bundle": bundle, "attach": [
                {"kind": "still", "id": "L08", "src": ix["stills"]["L08"][-1]["src"]},
                {"kind": "still", "id": "X", "src": "../../etc/passwd"}]})
            path = fd / src["src"]
            text = path.read_text(encoding="utf-8")
            py_compile.compile(str(path), doraise=True)
            assert src["attached"] == ["L08"] and src["skipped"] == ["X"], src
            assert 'FILM_PACKAGE_B64 = ""' not in text and 'app_title="T001 Thánh Gióng"' in text
            blob = "".join(re.findall(r'^\s+"([A-Za-z0-9+/=]+)"$', text.split("# AVP:FILM_PACKAGE", 1)[1].split("\n    )", 1)[0], re.M))
            with zipfile.ZipFile(io.BytesIO(base64.b64decode(blob))) as z:
                names = z.namelist()
                inside = json.loads(z.read("bundle.json").decode("utf-8"))
            assert names == ["bundle.json", "stills/L08.jpg"] and inside["source"]["id"] == "s001", names
            assert inside["testPlan"]["redo"]["clips"]["L08"] == 1
            print("5. source:", src["name"], f"{src['size'] / 1024:.0f} KB, valid Python, carries", names)

            # a second package of the same session joins the same run; a repeated one is skipped; nothing is overwritten
            pk2 = make_package(tmp, ff, "T001_ket_qua_sess-1_p02.zip", "sess-1", "L08", ["L08"], with_audio=False)
            r2 = api("/api/film/T001/ingest?name=" + pk2.name, raw=pk2.read_bytes())
            r3 = api("/api/film/T001/ingest?name=again.zip", raw=pk2.read_bytes())
            assert r2["run"] == "r001" and r2["part"] == "p02" and r3["skipped"], (r2, r3)
            pk3 = make_package(tmp, ff, "T001_ket_qua_sess-2_p01.zip", "sess-2", "L45", ["L45"], with_audio=False)
            (films / "_inbox" / pk3.name).write_bytes(pk3.read_bytes())
            film = wait(lambda: (lambda f: f if len(f["runs"]) == 2 else None)(api("/api/film/T001")), "second run")
            ix = film["index"]
            assert [v["run"] for v in ix["clips"]["L08"]] == ["r001", "local", "r001"], ix["clips"]["L08"]
            assert [v["run"] for v in ix["stills"]["L45"]] == ["r001", "r002"] and set(ix["clips"]) == {"L08", "L45"}
            assert all((fd / v["src"]).is_file() for k in ("stills", "clips") for vs in ix[k].values() for v in vs)
            print("6. takes kept:", {k: [v["run"] for v in vs] for k, vs in ix["clips"].items()}, "| runs",
                  [(r["id"], len(r["parts"])) for r in film["runs"]])

            # undo of an edit, removal of a film from the list (its folder stays), and the guard on the Host header
            api("/api/film/T001/drop-local", {"kind": "clip", "id": "L08"})
            api("/api/film/T001/drop-local", {"kind": "mix", "id": "mix"})
            ix = api("/api/film/T001")["index"]
            assert [v["run"] for v in ix["clips"]["L08"]] == ["r001", "r001"] and ix["mix"][-1]["run"] == "r001"
            api("/api/film/T001/save", {"title": "Phim thử", "state": None})
            assert any(p.name.startswith("film_truoc-khi-go_") for p in (fd / "history").iterdir()) and (fd / "runs").is_dir()
            # a package that arrives before its film has a name makes a folder named by the code; the first save renames it
            pk4 = make_package(tmp, ff, "T002_ket_qua_s9_p01.zip", "s9", "L01", ["L01"], with_audio=False, code="T002")
            (films / "_inbox" / pk4.name).write_bytes(pk4.read_bytes())
            wait(lambda: (films / "T002_t002" / "runs").is_dir() and any((films / "T002_t002" / "runs").iterdir()), "T002 package")
            r5 = api("/api/film/T002/save", {"title": "Lạc Long Quân", "state": dict(state, id="t002")})
            f2 = api("/api/film/T002")
            assert r5["dirName"] == "T002_lac-long-quan" and len(f2["runs"]) == 1 and "L01" in f2["index"]["clips"], (r5, f2["runs"])
            assert all((films / r5["dirName"] / v["src"]).is_file() for vs in f2["index"]["clips"].values() for v in vs)
            bad = call("/api/film/T002/reveal", body={"where": "../.."})[0]
            assert bad == 400, bad
            code, _, _ = call("/api/ping", headers={"Host": "evil.example"})
            code2, _, _ = call("/api/film/T001/save", body={"state": None}, headers={"Origin": "https://evil.example",
                                                                                     "Content-Type": "application/json"})
            code3, _, _ = call("/media/T001/../../studio.py")
            assert code == 403 and code2 == 403 and code3 in (403, 404), (code, code2, code3)
            print("7. undo, removal with snapshot, and refusal of foreign requests: OK")
            print("ALL STUDIO TESTS PASSED")
        finally:
            srv.terminate()
            try:
                srv.wait(timeout=5)
            except Exception:
                srv.kill()
            out = srv.stdout.read().decode("utf-8", "replace") if srv.stdout else ""
            if "Traceback" in out or "watcher:" in out:
                print("--- server output ---\n" + out[-3000:])


def _up():
    try:
        return call("/api/ping")[0] == 200
    except Exception:
        return False


if __name__ == "__main__":
    main()

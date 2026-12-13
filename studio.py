#!/usr/bin/env python
"""studio.py - the local half of the film studio.

Run it with the project's Python (see mo_xuong_phim.bat). It listens on 127.0.0.1 only and does four things:

  1. serves frontend/ in the browser;
  2. keeps one folder per film under films/ (film.json, source/, inbox/, runs/, local/, exports/);
  3. takes in result packages from molab by itself: from films/_inbox, from the Downloads folder, or from a
     private Hugging Face dataset the notebook pushes to (optional, uses the login already on this machine);
  4. runs the LIGHT edits here with ffmpeg and Pillow (trim, speed, reframe, colour, fades, levels, a rough cut).

Heavy work (drawing, video models, music, the 1080p master) never runs here: the studio writes ONE notebook file
per film into films/<film>/source/ and the operator opens that file on molab by hand.

Standard library only; ffmpeg comes from the imageio-ffmpeg package of the project venv, Pillow from the same venv.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import mimetypes
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
FILMS = Path(os.environ.get("AVP_FILMS", ROOT / "films")).resolve()
NOTEBOOK = ROOT / "notebooks" / "molab_clips_A.py"
if not NOTEBOOK.exists():                  # the public repo keeps the notebook beside this file
    NOTEBOOK = ROOT / "molab_clips_A.py"
CONFIG = Path(os.environ.get("AVP_STUDIO_CONFIG", ROOT / "studio_config.json"))
VERSION = "3.1"
FPS = 24
PACKAGE_MARK = 'FILM_PACKAGE_B64 = ""   # AVP:FILM_PACKAGE'
RESULT_ZIP = re.compile(r"^([A-Za-z0-9]{1,12})_ket_qua[^/\\]*\.zip$")
SUBDIRS = ("source", "inbox", "runs", "local/stills", "local/clips", "local/audio", "local/cuts", "exports", "history")

DEFAULT_CONFIG = {
    "port": 8765,
    "watch_downloads": True,      # copy <CODE>_ket_qua*.zip out of the Downloads folder (the original stays there)
    "downloads_dir": "",          # empty = the user's Downloads folder
    "sync_dir": "",               # a folder a sync app keeps current, e.g. "G:/My Drive/AVP_sync" (Google Drive for desktop)
    "hf_results_repo": "",        # e.g. "your-name/avp-results" (private dataset); empty = off
    "poll_seconds": 4,
    "hf_poll_seconds": 45,
}


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    try:
        cfg.update(json.loads(CONFIG.read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg


CFG = load_config()
LOCK = threading.RLock()
VERSIONS: dict[str, int] = {}          # film code -> counter, bumped whenever its files change
EVENTS: list[dict] = []                # short log shown in the status bar
JOBS: dict[str, dict] = {}
STATUS: dict[str, dict] = {}           # film code -> the last status.json its molab notebook wrote out
JOB_Q: "queue.Queue[tuple[dict, object]]" = queue.Queue()


def note(code: str, text: str, kind: str = "info") -> None:
    with LOCK:
        VERSIONS[code] = VERSIONS.get(code, 0) + 1
        EVENTS.append({"t": time.time(), "film": code, "text": text, "kind": kind})
        del EVENTS[:-60]
    print(time.strftime("%H:%M:%S"), f"[{code}]", text, flush=True)


# ------------------------------------------------------------------------------------------------ names and folders
def fold(text: str) -> str:
    text = unicodedata.normalize("NFD", str(text)).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fold(text).lower()).strip("-")[:48] or "phim"


def clean_code(code: str) -> str:
    code = str(code or "").strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{1,12}", code):
        raise ValueError("Mã phim chỉ gồm chữ và số, tối đa 12 ký tự.")
    return code


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: Path, data) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def film_dirs() -> dict[str, Path]:
    out = {}
    if FILMS.exists():
        for d in sorted(FILMS.iterdir()):
            if d.is_dir() and not d.name.startswith("_") and (d / "film.json").exists():
                out[d.name.split("_", 1)[0].upper()] = d
    return out


TREE_NOTE = """Thư mục của một phim. Mỗi lần sửa chỉ thêm file mới, không ghi đè kết quả cũ.

film.json     Kịch bản, nhân vật, cấu hình model, hàng đợi, các chỉnh sửa và lựa chọn bản dùng. Nguồn gốc của mọi thứ.
source/       File notebook duy nhất để đưa lên molab, mỗi lần xuất một file đánh số (sNNN) và một bản *_molab.py mới nhất.
inbox/        Gói .zip kết quả nhận về từ molab, giữ nguyên bản gốc.
runs/         Mỗi phiên chạy trên molab là một thư mục rNNN_ngày-giờ; mỗi gói nhận về nằm trong p01, p02... Không sửa tay trong này.
local/        Kết quả chỉnh sửa nhẹ làm trên máy này: stills/ (tranh), clips/ (clip), audio/ (bản trộn, audio/sfx/ là
              hiệu ứng âm thanh riêng của phim), cuts/ (đoạn tạm).
exports/      Bản xem thử dựng trên máy này, các file đem đi đăng, và gói thư viện (MÃ_thu_vien_*.zip) để phiên molab
              sau lấy lại những gì đã làm.
history/      Bản sao film.json theo ngày.
"""


def ensure_film(code: str, title: str = "") -> Path:
    code = clean_code(code)
    dirs = film_dirs()
    fd = dirs.get(code)
    if fd is not None and title and fd.name == f"{code}_{slugify(code)}":
        # the folder was made by a result package before the film had a name: give it the film's name now
        want = FILMS / f"{code}_{slugify(title)}"
        busy = any(j["film"] == code and j["status"] in ("waiting", "running") for j in JOBS.values())
        if want != fd and not want.exists() and not busy:
            try:
                fd.rename(want)
                fd = want
            except OSError:
                pass
    if fd is None:
        fd = FILMS / f"{code}_{slugify(title or code)}"
        fd.mkdir(parents=True, exist_ok=True)
        write_json(fd / "film.json", {"schema": "avp.film.v1", "code": code, "title": title or f"Phim {code}",
                                      "createdAt": time.time(), "state": None})
    for sub in SUBDIRS:
        (fd / sub).mkdir(parents=True, exist_ok=True)
    if not (fd / "DOC_TOI_TRUOC.txt").exists():
        (fd / "DOC_TOI_TRUOC.txt").write_text(TREE_NOTE, encoding="utf-8")
    return fd


def rel(fd: Path, p: Path) -> str:
    return p.resolve().relative_to(fd.resolve()).as_posix()


# ------------------------------------------------------------------------------------------------ reading a run
PAT_STILL = re.compile(r"^(L\d+[a-f]?)(?:_[a-f0-9]+)?\.(png|jpe?g|webp)$", re.I)
PAT_SHEET = re.compile(r"^sheet_([a-z0-9]+)(?:_[a-f0-9]+)?\.(png|jpe?g|webp)$", re.I)
PAT_CLIP = re.compile(r"^((?:L|S)\d+[a-f]?(?:-\d+[a-f]?)?)(?:_p0_.*)?\.(mp4|webm)$", re.I)
PAT_CLIP_AUDIO = re.compile(r"^((?:L|S)\d+[a-f]?(?:-\d+[a-f]?)?)(?:_p0_.*)?\.(wav|m4a|mp3|ogg)$", re.I)
PAT_SCORE = re.compile(r"^sec(\d+)(?:_[a-f0-9]+)?\.(wav|m4a|mp3|ogg)$", re.I)
PAT_AUDIO = re.compile(r"\.(wav|m4a|mp3|ogg|flac)$", re.I)
PAT_IMAGE = re.compile(r"\.(png|jpe?g|webp)$", re.I)


def shot_id(raw: str) -> str:
    return raw[0].upper() + raw[1:].lower()


def scan_run(run_dir: Path) -> dict:
    """Index every file of an unpacked result package by what it is. Works with or without manifest.json."""
    out = {"stills": {}, "sheets": {}, "clips": {}, "scores": {}, "stems": {}, "srt": {}, "thumbs": [],
           "lossless": {"narration": None, "scores": {}},
           "narration": None, "narrationAudio": None, "mixAudio": None, "mixInfo": None, "final": None,
           "preview": None, "checks": None, "h3Prompts": {}, "notes": None, "log": None, "other": []}
    files = sorted(p for p in run_dir.rglob("*") if p.is_file() and p.name != "run.json")
    for p in files:
        r, name, low = p.relative_to(run_dir).as_posix(), p.name, p.name.lower()
        parent = p.parent.name.lower()
        if low == "manifest.json":
            continue
        if low in ("narration.json", "narration_voxcpm.json"):
            j = read_json(p)
            if isinstance(j, dict) and isinstance(j.get("timeline"), list):
                out["narration"] = r
        elif low == "checks.json":
            out["checks"] = read_json(p)
        elif low == "h3_prompts.json":
            out["h3Prompts"].update(read_json(p, {}) or {})
        elif low == "mix.json":
            out["mixInfo"] = read_json(p)
        elif low == "run_log.jsonl":
            out["log"] = r
        elif low.endswith(".srt"):
            m = re.search(r"\.([a-z]{2})\.srt$", low)
            out["srt"][m.group(1) if m else "xx"] = r
        elif low.endswith(".md"):
            out["notes"] = r
        elif parent == "stems" and PAT_AUDIO.search(low):
            out["stems"][p.stem.lower()] = r
        elif parent == "lossless":
            # full-quality copies for the next molab session (the players use the small copies)
            m = re.match(r"^sec(\d+)\.", low)
            if m:
                out["lossless"]["scores"][m.group(1)] = r
            elif low.startswith("narration"):
                out["lossless"]["narration"] = r
        elif parent == "sheets" and PAT_IMAGE.search(low):
            out["sheets"][p.stem.lower()] = r
        elif PAT_SHEET.match(name):
            out["sheets"][PAT_SHEET.match(name).group(1).lower()] = r
        elif low.startswith("thumbnail") and PAT_IMAGE.search(low):
            out["thumbs"].append(r)
        elif PAT_STILL.match(name):
            out["stills"][shot_id(PAT_STILL.match(name).group(1))] = r
        elif low.endswith(".part.mp4"):
            continue
        elif re.match(r"^preview.*\.mp4$", low):
            out["preview"] = r
        elif re.match(r"^final.*\.mp4$", low) or (parent in ("out", "exports") and low.endswith(".mp4")):
            out["final"] = r
        elif PAT_CLIP.match(name):
            out["clips"].setdefault(shot_id(PAT_CLIP.match(name).group(1)), {"video": None, "audio": None})["video"] = r
        elif PAT_SCORE.match(name) and ".preview." not in low:
            out["scores"][PAT_SCORE.match(name).group(1)] = r
        elif re.match(r"^(narration|narration_voxcpm|voice)(_preview)?\.", low) and PAT_AUDIO.search(low):
            out["narrationAudio"] = r
        elif re.match(r"^mix(_preview)?\.", low) and PAT_AUDIO.search(low):
            out["mixAudio"] = r
        elif PAT_CLIP_AUDIO.match(name):
            out["clips"].setdefault(shot_id(PAT_CLIP_AUDIO.match(name).group(1)), {"video": None, "audio": None})["audio"] = r
        else:
            out["other"].append(r)
    mf = read_json(run_dir / "manifest.json")
    if isinstance(mf, dict):
        for k in ("checks", "mixInfo"):
            if mf.get(k) and not out[k]:
                out[k] = mf[k]
        if isinstance(mf.get("h3Prompts"), dict):
            out["h3Prompts"].update(mf["h3Prompts"])
        for uid, info in (mf.get("clips") or {}).items():
            if isinstance(info, dict) and info.get("prompt") and uid not in out["h3Prompts"]:
                out["h3Prompts"][uid] = info["prompt"]
        out["manifest"] = {k: mf.get(k) for k in ("schema", "exportedAt", "projectCode", "settings", "source", "scope",
                                                   "machine") if mf.get(k) is not None}
    out["clips"] = {k: v for k, v in out["clips"].items() if v["video"] or v["audio"]}
    return out


def summarize_log(path: Path) -> dict:
    """run_log.jsonl of the notebook -> seconds really spent per stage and model (the measured half of the estimate)."""
    groups: dict[str, dict] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except Exception:
        return {}
    for line in lines:
        try:
            ev = json.loads(line)
        except Exception:
            continue
        wall = ev.get("wall_s")
        if not isinstance(wall, (int, float)) or wall <= 0:
            continue
        mode = ev.get("mode")
        model = mode[3] if isinstance(mode, list) and len(mode) > 3 else (ev.get("model") or ev.get("engine") or "")
        size = ""
        if isinstance(mode, list) and len(mode) > 4 and isinstance(mode[4], list) and len(mode[4]) > 1:
            size = str(mode[4][1])
        key = "|".join(str(x) for x in (ev.get("stage", "?"), model, size))
        g = groups.setdefault(key, {"stage": ev.get("stage", "?"), "model": model, "size": size, "n": 0, "wall": [],
                                    "frames": 0, "vram": 0.0})
        g["n"] += 1
        g["wall"].append(float(wall))
        g["frames"] += int(ev.get("frames") or 0)
        g["vram"] = max(g["vram"], float(ev.get("peak_vram_gib") or 0))
    out = {}
    for key, g in groups.items():
        w = sorted(g.pop("wall"))
        g.update(total_s=round(sum(w), 1), median_s=round(w[len(w) // 2], 1), min_s=round(w[0], 1), max_s=round(w[-1], 1))
        if g["frames"]:
            g["s_per_frame"] = round(sum(w) / g["frames"], 3)
        out[key] = g
    return out


def runs_of(fd: Path) -> list[dict]:
    out = []
    for d in sorted((fd / "runs").glob("r*")):
        info = read_json(d / "run.json")
        if isinstance(info, dict) and isinstance(info.get("parts"), list):
            info["dir"] = d.name
            out.append(info)
    return out


def safe_extract(zf: zipfile.ZipFile, dest: Path) -> int:
    n = 0
    dest = dest.resolve()
    for zi in zf.infolist():
        name = zi.filename.replace("\\", "/")
        if zi.is_dir() or name.startswith("/") or ".." in name.split("/") or ":" in name:
            continue
        target = (dest / name).resolve()
        if dest not in target.parents:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(zi) as src, open(target, "wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        n += 1
    return n


def sha_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def zip_code(path: Path) -> str | None:
    """Which film a result package belongs to: manifest.json first, then the file name."""
    try:
        with zipfile.ZipFile(path) as zf:
            if "manifest.json" in zf.namelist():
                mf = json.loads(zf.read("manifest.json").decode("utf-8"))
                if mf.get("projectCode"):
                    return clean_code(mf["projectCode"])
    except Exception:
        return None
    m = RESULT_ZIP.match(path.name)
    return m.group(1).upper() if m else None


def zip_manifest(path: Path) -> dict:
    try:
        with zipfile.ZipFile(path) as zf:
            if "manifest.json" in zf.namelist():
                mf = json.loads(zf.read("manifest.json").decode("utf-8"))
                return mf if isinstance(mf, dict) else {}
    except Exception:
        pass
    return {}


def run_counts(parts: list[dict]) -> dict:
    c = {"stills": set(), "sheets": set(), "clips": set(), "scores": set(), "narration": False, "mix": False,
         "final": False, "checks": False}
    for p in parts:
        i = p["index"]
        c["stills"] |= set(i["stills"])
        c["sheets"] |= set(i["sheets"])
        c["clips"] |= {k for k, v in i["clips"].items() if v.get("video")}
        c["scores"] |= set(i["scores"])
        c["narration"] |= bool(i["narration"] or i["narrationAudio"])
        c["mix"] |= bool(i["mixAudio"])
        c["final"] |= bool(i["final"] or i["preview"])
        c["checks"] |= bool(i["checks"])
    return {k: (len(v) if isinstance(v, set) else v) for k, v in c.items()}


def ingest(zip_path: Path, origin: str, code: str | None = None, keep_original: bool = True) -> dict:
    """Unpack one result package. Packages of one molab session share a run folder (runs/rNNN_...), each in its own
    sub-folder p01, p02, ...; nothing already unpacked is ever overwritten. A package seen before is skipped."""
    zip_path = Path(zip_path)
    code = code or zip_code(zip_path)
    if not code:
        raise ValueError(f"Không nhận ra phim của gói {zip_path.name}.")
    digest, mf = sha_of(zip_path), zip_manifest(zip_path)
    session = str(mf.get("session") or "")
    with LOCK:
        fd = ensure_film(code)
        runs = runs_of(fd)
        for r in runs:
            if any(p.get("sha") == digest for p in r["parts"]):
                return {"skipped": True, "run": r["id"], "film": code}
        run = next((r for r in runs if session and r.get("session") == session), None)
        if run is None:
            n = 1 + max([int(r["id"][1:]) for r in runs if re.fullmatch(r"r\d+", r.get("id", ""))] or [0])
            run = {"id": f"r{n:03d}", "session": session, "at": time.time(), "origin": origin, "parts": [],
                   "source": mf.get("source") or "", "machine": mf.get("machine") or ""}
            run["dir"] = f"{run['id']}_{time.strftime('%Y%m%d-%H%M%S')}"
        run_dir = fd / "runs" / run["dir"]
        pid = f"p{len(run['parts']) + 1:02d}"
        part_dir = run_dir / pid
        part_dir.mkdir(parents=True)
    try:
        with zipfile.ZipFile(zip_path) as zf:
            count = safe_extract(zf, part_dir)
        idx = scan_run(part_dir)
        kept = fd / "inbox" / f"{run['id']}{pid}_{zip_path.name}"
        if zip_path.resolve().parent != (fd / "inbox").resolve():
            (shutil.copy2 if keep_original else shutil.move)(str(zip_path), str(kept))
        else:
            os.replace(zip_path, kept)
        part = {"id": pid, "at": time.time(), "origin": origin, "package": kept.name, "sha": digest, "files": count,
                "size": kept.stat().st_size, "scope": mf.get("scope") or "", "index": idx}
        with LOCK:
            run["parts"].append(part)
            run["updatedAt"] = part["at"]
            if idx.get("log"):
                run["timings"] = summarize_log(part_dir / idx["log"])      # the log grows through a session: last wins
            run["counts"] = run_counts(run["parts"])
            write_json(run_dir / "run.json", {k: v for k, v in run.items() if k != "dir"})
    except Exception:
        shutil.rmtree(part_dir, ignore_errors=True)
        raise
    i = idx
    bits = [f"{len(i['stills'])} tranh" if i["stills"] else "",
            f"{sum(1 for c in i['clips'].values() if c['video'])} clip" if i["clips"] else "",
            "giọng kể" if i["narrationAudio"] else "", "bản trộn" if i["mixAudio"] else "",
            "video" if i["final"] or i["preview"] else ""]
    note(code, f"Đã nhận {run['id']}/{pid} từ {origin}: " + (", ".join(b for b in bits if b) or f"{count} file"), "run")
    return {"skipped": False, "run": run["id"], "part": pid, "film": code, "counts": run["counts"]}


def build_index(fd: Path) -> dict:
    """Every version of every asset of a film, oldest first: results of each run, then the edits made on this machine."""
    idx = {"stills": {}, "sheets": {}, "clips": {}, "scores": {}, "narration": [], "narrationAudio": [], "mix": [],
           "final": [], "checks": None, "h3Prompts": {}, "srt": {}, "thumbs": [], "notes": None, "stems": None}
    parts = [(r, p) for r in runs_of(fd) for p in r["parts"]]
    for r, part in sorted(parts, key=lambda rp: rp[1]["at"]):
        base, i, at, rid = f"runs/{r['dir']}/{part['id']}/", part["index"], part["at"], r["id"]
        for kind in ("stills", "sheets", "scores"):
            for k, v in i[kind].items():
                idx[kind].setdefault(k, []).append({"run": rid, "at": at, "src": base + v})
        for k, v in i["clips"].items():
            if v.get("video"):
                idx["clips"].setdefault(k, []).append({"run": rid, "at": at, "src": base + v["video"],
                                                       "audio": base + v["audio"] if v.get("audio") else None,
                                                       "prompt": i["h3Prompts"].get(k)})
        if i.get("narration"):
            idx["narration"].append({"run": rid, "at": at, "src": base + i["narration"]})
        if i.get("narrationAudio"):
            idx["narrationAudio"].append({"run": rid, "at": at, "src": base + i["narrationAudio"]})
        if i.get("mixAudio"):
            idx["mix"].append({"run": rid, "at": at, "src": base + i["mixAudio"], "info": i.get("mixInfo")})
        for key in ("preview", "final"):
            if i.get(key):
                idx["final"].append({"run": rid, "at": at, "src": base + i[key], "kind": key})
        if i.get("checks"):
            idx["checks"] = dict(i["checks"], run=rid)
        idx["h3Prompts"].update(i.get("h3Prompts") or {})
        for lang, v in (i.get("srt") or {}).items():
            idx["srt"][lang] = base + v
        if i.get("thumbs"):
            idx["thumbs"] = [base + t for t in i["thumbs"]]
        if i.get("notes"):
            idx["notes"] = base + i["notes"]
        if i.get("stems"):
            idx["stems"] = {"run": rid, "files": {k: base + v for k, v in i["stems"].items()}}
    for kind, folder in (("stills", "local/stills"), ("clips", "local/clips")):
        for side in sorted((fd / folder).glob("*.json")):
            meta = read_json(side)
            if not isinstance(meta, dict) or not (fd / meta.get("out", "")).is_file():
                continue
            idx[kind].setdefault(meta["id"], []).append({"run": "local", "at": meta.get("at", 0), "src": meta["out"],
                                                         "audio": None, "from": meta.get("from"),
                                                         "recipe": meta.get("recipe"), "upload": meta.get("upload")})
    side = read_json(fd / "local/audio/mix.json")
    if isinstance(side, dict) and (fd / side.get("out", "")).is_file():
        idx["mix"].append({"run": "local", "at": side.get("at", 0), "src": side["out"], "info": side.get("info"),
                           "recipe": side.get("recipe")})
    for kind in ("stills", "sheets", "scores", "clips"):
        for k in idx[kind]:
            idx[kind][k].sort(key=lambda v: v["at"])
    idx["mix"].sort(key=lambda v: v["at"])
    idx["sfx"] = {f.stem: {"src": rel(fd, f), "size": f.stat().st_size, "at": f.stat().st_mtime}
                  for f in sorted((fd / "local/audio/sfx").glob("*")) if f.is_file() and PAT_AUDIO.search(f.name)}
    lib = read_json(fd / "exports" / "thu_vien.json")
    idx["library"] = lib if isinstance(lib, dict) and (fd / str(lib.get("src", ""))).is_file() else None
    idx["exports"] = [{"src": rel(fd, p), "size": p.stat().st_size, "at": p.stat().st_mtime}
                      for p in sorted((fd / "exports").glob("*.mp4"), key=lambda p: p.stat().st_mtime)]
    idx["sources"] = [{"src": rel(fd, p), "size": p.stat().st_size, "at": p.stat().st_mtime}
                      for p in sorted((fd / "source").glob("*_s[0-9][0-9][0-9].py"))]
    return idx


def film_payload(code: str) -> dict:
    fd = ensure_film(code)
    film = read_json(fd / "film.json", {}) or {}
    runs = [{k: r.get(k) for k in ("id", "dir", "session", "at", "updatedAt", "origin", "source", "machine", "counts",
                                   "timings")}
            | {"parts": [{k: p.get(k) for k in ("id", "at", "origin", "package", "size", "files", "scope")}
                         for p in r["parts"]]} for r in runs_of(fd)]
    return {"code": code, "dir": str(fd), "dirName": fd.name, "film": film, "runs": runs, "index": build_index(fd),
            "version": VERSIONS.get(code, 0), "status": STATUS.get(code)}


def save_film(code: str, body: dict) -> dict:
    fd = ensure_film(code, body.get("title", ""))
    film = read_json(fd / "film.json", {}) or {}
    had = bool(film.get("state"))
    film.update({"schema": "avp.film.v1", "code": code, "title": body.get("title") or film.get("title", ""),
                 "state": body.get("state"), "savedAt": time.time()})
    # one snapshot a day of the state as it was, and always one before a film is taken off the list
    gone = had and not film.get("state")
    snap = fd / "history" / (f"film_truoc-khi-go_{time.strftime('%Y%m%d-%H%M%S')}.json" if gone
                             else f"film_{time.strftime('%Y%m%d')}.json")
    if (fd / "film.json").exists() and not snap.exists() and had:
        shutil.copy2(fd / "film.json", snap)
    write_json(fd / "film.json", film)
    return {"ok": True, "savedAt": film["savedAt"], "dirName": fd.name}


# ------------------------------------------------------------------------------------------------ the single source
def make_source(code: str, body: dict) -> dict:
    """Write ONE notebook file for molab: the pipeline notebook with this film packed inside it."""
    fd = ensure_film(code)
    bundle = body.get("bundle") or {}
    text = NOTEBOOK.read_text(encoding="utf-8")
    if PACKAGE_MARK not in text:
        raise RuntimeError("Notebook gốc thiếu dòng đánh dấu gói phim (AVP:FILM_PACKAGE).")
    n = 1 + max([int(m.group(1)) for p in (fd / "source").glob("*.py")
                 for m in [re.search(r"_s(\d{3})\.py$", p.name)] if m] or [0])
    sid = f"s{n:03d}"
    bundle["source"] = {"id": sid, "film": code, "madeAt": time.strftime("%Y-%m-%dT%H:%M:%S")}
    buf = io.BytesIO()
    attached, skipped = [], []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr("bundle.json", json.dumps(bundle, ensure_ascii=False))
        for item in body.get("attach") or []:
            src = (fd / str(item.get("src", ""))).resolve()
            if fd.resolve() not in src.parents or not src.is_file():
                skipped.append(item.get("id"))
                continue
            data = src.read_bytes()
            if item.get("kind") == "still":
                data = to_jpeg(src, 93) or data
                zf.writestr(f"stills/{item['id']}.jpg", data, compress_type=zipfile.ZIP_STORED)
            elif item.get("kind") == "narration":
                zf.writestr("narration.json", data)
            elif item.get("kind") == "sfx" and re.fullmatch(r"[a-z0-9_]{1,24}", str(item.get("id") or "")):
                zf.writestr(f"sfx/{item['id']}{src.suffix.lower()}", data, compress_type=zipfile.ZIP_STORED)
            else:
                continue
            attached.append(item.get("id"))
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    lines = ["FILM_PACKAGE_B64 = (   # AVP:FILM_PACKAGE (written by studio.py, do not edit by hand)"]
    lines += [f'        "{b64[i:i + 110]}"' for i in range(0, len(b64), 110)]
    lines.append("    )")
    text = text.replace(PACKAGE_MARK, "\n".join(lines), 1)
    title = str((bundle.get("project") or {}).get("title") or code).replace('"', "'")
    text = re.sub(r'app_title="[^"]*"', f'app_title="{code} {title}"', text, count=1)
    name = f"{code}_molab_{sid}.py"
    (fd / "source" / name).write_text(text, encoding="utf-8", newline="\n")
    latest = fd / "source" / f"{code}_molab.py"
    latest.write_text(text, encoding="utf-8", newline="\n")
    write_json(fd / "source" / f"{code}_molab_{sid}.json", bundle)
    size = (fd / "source" / name).stat().st_size
    note(code, f"Đã xuất nguồn {name} ({size / 1024:.0f} KB, kèm {len(attached)} file)")
    return {"ok": True, "id": sid, "name": name, "src": f"source/{name}", "latest": f"source/{latest.name}",
            "size": size, "attached": attached, "skipped": skipped, "path": str(fd / "source" / name)}


# ------------------------------------------------------------------------------------------------ light edits
def ffmpeg_exe() -> str | None:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


def have_pil() -> bool:
    try:
        import PIL  # noqa: F401
        return True
    except Exception:
        return False


def run_ff(args: list[str], timeout: int = 1800) -> None:
    ff = ffmpeg_exe()
    if not ff:
        raise RuntimeError("Máy này chưa có ffmpeg (gói imageio-ffmpeg trong .venv).")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-y", "-loglevel", "error", *args], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=timeout, creationflags=flags)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg: " + (r.stderr or "").strip()[-600:])


def ff_text(args: list[str], timeout: int = 1800) -> str:
    """Run ffmpeg and return what it printed: the filters that measure (loudnorm, volumedetect) report there."""
    ff = ffmpeg_exe()
    if not ff:
        raise RuntimeError("Máy này chưa có ffmpeg (gói imageio-ffmpeg trong .venv).")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-nostats", "-y", *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, creationflags=flags)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg: " + (r.stderr or "").strip()[-600:])
    return r.stderr or ""


LOUDNORM = "loudnorm=I={i:.1f}:TP=-1.5:LRA=11"


def loud_json(text: str) -> dict | None:
    """The figures loudnorm printed with print_format=json, as numbers. None when the sound was silent or too short."""
    a, b = text.rfind("{"), text.rfind("}")
    try:
        j = json.loads(text[a:b + 1])
        out = {"I": float(j["input_i"]), "TP": float(j["input_tp"]), "LRA": float(j["input_lra"]),
               "thresh": float(j["input_thresh"]), "offset": float(j["target_offset"]),
               "out_I": float(j["output_i"]), "out_TP": float(j["output_tp"]), "out_LRA": float(j["output_lra"])}
    except Exception:
        return None
    return out if all(v == v and abs(v) != float("inf") for v in out.values()) else None


def loud_of(path: Path) -> dict | None:
    return loud_json(ff_text(["-i", str(path), "-vn", "-af", LOUDNORM.format(i=-14) + ":print_format=json", "-f", "null", "-"]))


def probe(path: Path) -> dict:
    ff = ffmpeg_exe()
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-i", str(path)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60, creationflags=flags)
    err = r.stderr or ""
    out = {"dur": 0.0, "w": 0, "h": 0, "fps": 0.0, "audio": "Audio:" in err, "video": "Video:" in err}
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    if m:
        out["dur"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", err)
    if m:
        out["w"], out["h"] = int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d+(?:\.\d+)?)\s*fps", err)
    if m:
        out["fps"] = float(m.group(1))
    return out


def num(r: dict, key: str, default: float, lo: float, hi: float) -> float:
    try:
        v = float(r.get(key, default))
    except Exception:
        v = default
    return max(lo, min(hi, v))


def colour_filters(r: dict) -> list[str]:
    vf = []
    b, c, s = num(r, "bright", 0, -0.5, 0.5), num(r, "contrast", 1, 0.5, 1.6), num(r, "sat", 1, 0, 2)
    if abs(b) > 1e-3 or abs(c - 1) > 1e-3 or abs(s - 1) > 1e-3:
        vf.append(f"eq=brightness={b * 0.5:.3f}:contrast={c:.3f}:saturation={s:.3f}")
    w = num(r, "warm", 0, -1, 1)
    if abs(w) > 1e-3:
        vf.append(f"colorbalance=rm={w * 0.18:.3f}:bm={-w * 0.18:.3f}:rh={w * 0.08:.3f}:bh={-w * 0.08:.3f}")
    d = num(r, "denoise", 0, 0, 1)
    if d > 1e-3:
        vf.append(f"hqdn3d={1 + 5 * d:.1f}:{1 + 4 * d:.1f}:{2 + 6 * d:.1f}:{2 + 5 * d:.1f}")
    sh = num(r, "sharpen", 0, 0, 1)
    if sh > 1e-3:
        vf.append(f"unsharp=5:5:{sh * 1.4:.2f}:5:5:0")
    return vf


def video_plan(r: dict, info: dict, slot: float | None) -> tuple[list[str], list[str], float]:
    """An edit recipe -> the ffmpeg video chain, the audio chain, and the length of the result in seconds."""
    vf, af = ["fps=%d" % FPS], []
    src = info["dur"] or 0.1
    a = num(r, "trimStart", 0, 0, max(0, src - 0.1))
    end = max(a + 0.1, src - num(r, "trimEnd", 0, 0, src))
    if a > 1e-3 or end < src - 1e-3:
        vf += [f"trim=start={a:.3f}:end={end:.3f}", "setpts=PTS-STARTPTS"]
        af += [f"atrim=start={a:.3f}:end={end:.3f}", "asetpts=PTS-STARTPTS"]
    d = end - a
    if r.get("reverse"):
        vf.append("reverse")
        af.append("areverse")
    speed = num(r, "speed", 1, 0.25, 4)
    fit = r.get("fit") if r.get("fit") in ("hold", "speed", "none") else "hold"
    if slot and fit == "speed":
        speed = max(0.25, min(4, d / slot))
    if abs(speed - 1) > 1e-3:
        vf.append(f"setpts=PTS/{speed:.5f}")
        k = speed
        while k < 0.5:
            af.append("atempo=0.5")
            k /= 0.5
        while k > 2:
            af.append("atempo=2.0")
            k /= 2
        af.append(f"atempo={k:.5f}")
        d /= speed
    z, px, py = num(r, "zoom", 1, 1, 4), num(r, "x", 0, -1, 1), num(r, "y", 0, -1, 1)
    w, h = info["w"] or 1344, info["h"] or 768
    if z > 1.001:
        vf.append(f"crop=iw/{z:.4f}:ih/{z:.4f}:(iw-iw/{z:.4f})*{0.5 + px / 2:.4f}:(ih-ih/{z:.4f})*{0.5 + py / 2:.4f}")
        vf.append(f"scale={w}:{h}:flags=lanczos")
    if r.get("flip"):
        vf.append("hflip")
    vf += colour_filters(r)
    if slot and fit != "none":
        if d < slot - 1 / FPS:
            vf.append(f"tpad=stop_mode=clone:stop_duration={slot - d:.3f}")
        af.append(f"apad=whole_dur={slot:.3f}")
        d = slot
    fi, fo = num(r, "fadeIn", 0, 0, d / 2), num(r, "fadeOut", 0, 0, d / 2)
    if fi > 1e-3:
        vf.append(f"fade=t=in:st=0:d={fi:.3f}")
        af.append(f"afade=t=in:st=0:d={fi:.3f}")
    if fo > 1e-3:
        vf.append(f"fade=t=out:st={d - fo:.3f}:d={fo:.3f}")
        af.append(f"afade=t=out:st={d - fo:.3f}:d={fo:.3f}")
    vol = num(r, "vol", 0, -40, 12)
    if abs(vol) > 1e-3:
        af.append(f"volume={vol:.1f}dB")
    vf.append("format=yuv420p")
    return vf, af, d


def recipe_key(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:10]


def edit_clip(fd: Path, body: dict, job: dict) -> dict:
    cid, recipe = shot_id(str(body["id"])), dict(body.get("recipe") or {})
    src = (fd / str(body["src"])).resolve()
    if fd.resolve() not in src.parents or not src.is_file():
        raise ValueError("Không tìm thấy clip gốc.")
    info = probe(src)
    slot = float(body["slot"]) if body.get("slot") else None
    vf, af, d = video_plan(recipe, info, slot)
    side_audio = (fd / str(body["audio"])).resolve() if body.get("audio") else None
    has_audio = not recipe.get("mute") and (info["audio"] or (side_audio and side_audio.is_file()))
    out = fd / "local/clips" / f"{cid}_{recipe_key(str(body['src']), recipe, slot)}.mp4"
    args = ["-i", str(src)]
    if has_audio and side_audio and side_audio.is_file():
        args += ["-i", str(side_audio)]
    args += ["-filter:v", ",".join(vf), "-map", "0:v:0"]
    if has_audio:
        args += ["-map", "1:a:0" if side_audio and side_audio.is_file() else "0:a:0"]
        if af:
            args += ["-filter:a", ",".join(af)]
        args += ["-c:a", "aac", "-b:a", "160k"]
    else:
        args += ["-an"]
    args += ["-t", f"{d:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-movflags", "+faststart", str(out)]
    job["msg"] = f"Đang chỉnh clip {cid} ({d:.1f} giây)"
    run_ff(args)
    for old in (fd / "local/clips").glob(f"{cid}_*.mp4"):
        if old != out:
            old.unlink(missing_ok=True)
    write_json(fd / "local/clips" / f"{cid}.json", {"id": cid, "out": rel(fd, out), "from": body["src"], "recipe": recipe,
                                                    "slot": slot, "dur": round(d, 3), "at": time.time()})
    return {"id": cid, "src": rel(fd, out), "dur": round(d, 3)}


def to_jpeg(path: Path, quality: int = 92) -> bytes | None:
    try:
        from PIL import Image
        buf = io.BytesIO()
        Image.open(path).convert("RGB").save(buf, "JPEG", quality=quality, optimize=True)
        return buf.getvalue()
    except Exception:
        return None


def edit_still(fd: Path, body: dict, job: dict) -> dict:
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    import math

    sid, r = shot_id(str(body["id"])), dict(body.get("recipe") or {})
    src = (fd / str(body["src"])).resolve()
    if fd.resolve() not in src.parents or not src.is_file():
        raise ValueError("Không tìm thấy tranh gốc.")
    job["msg"] = f"Đang chỉnh tranh {sid}"
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if r.get("flip"):
        im = ImageOps.mirror(im)
    rot = num(r, "rotate", 0, -15, 15)
    z = num(r, "zoom", 1, 1, 4)
    if abs(rot) > 1e-3:
        im = im.rotate(-rot, resample=Image.BICUBIC, expand=False)
        a = math.radians(abs(rot))
        z *= math.cos(a) + max(w / h, h / w) * math.sin(a)       # zoom in just enough to hide the empty corners
    if z > 1.001:
        cw, ch = w / z, h / z
        x0 = (w - cw) * (0.5 + num(r, "x", 0, -1, 1) / 2)
        y0 = (h - ch) * (0.5 + num(r, "y", 0, -1, 1) / 2)
        im = im.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((w, h), Image.LANCZOS)
    b, c, s = num(r, "bright", 0, -0.5, 0.5), num(r, "contrast", 1, 0.5, 1.6), num(r, "sat", 1, 0, 2)
    if abs(b) > 1e-3:
        im = ImageEnhance.Brightness(im).enhance(1 + b)
    if abs(c - 1) > 1e-3:
        im = ImageEnhance.Contrast(im).enhance(c)
    if abs(s - 1) > 1e-3:
        im = ImageEnhance.Color(im).enhance(s)
    warm = num(r, "warm", 0, -1, 1)
    if abs(warm) > 1e-3:
        rr, gg, bb = im.split()
        rr = rr.point(lambda v: min(255, round(v * (1 + 0.12 * warm))))
        bb = bb.point(lambda v: min(255, round(v * (1 - 0.12 * warm))))
        im = Image.merge("RGB", (rr, gg, bb))
    blur = num(r, "blur", 0, 0, 1)
    if blur > 1e-3:
        im = im.filter(ImageFilter.GaussianBlur(blur * 6))
    sh = num(r, "sharpen", 0, 0, 1)
    if sh > 1e-3:
        im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=round(40 + 180 * sh), threshold=2))
    vig = num(r, "vignette", 0, 0, 1)
    if vig > 1e-3:
        mask = Image.radial_gradient("L").resize((w, h), Image.BICUBIC).point(lambda v: round(max(0, v - 90) * vig * 1.1))
        im = Image.composite(ImageEnhance.Brightness(im).enhance(0.25), im, mask)
    out = fd / "local/stills" / f"{sid}_{recipe_key(str(body['src']), r)}.png"
    im.save(out, "PNG")
    for old in (fd / "local/stills").glob(f"{sid}_*.png"):
        if old != out:
            old.unlink(missing_ok=True)
    write_json(fd / "local/stills" / f"{sid}.json", {"id": sid, "out": rel(fd, out), "from": body["src"], "recipe": r,
                                                     "at": time.time()})
    return {"id": sid, "src": rel(fd, out)}


def upload_still(fd: Path, sid: str, data: bytes, name: str) -> dict:
    from PIL import Image

    sid = shot_id(sid)
    if not PAT_STILL.match(sid + ".png"):
        raise ValueError("Mã cảnh không hợp lệ.")
    im = Image.open(io.BytesIO(data)).convert("RGB")
    out = fd / "local/stills" / f"{sid}_{hashlib.sha256(data).hexdigest()[:10]}.png"
    im.save(out, "PNG")
    for old in (fd / "local/stills").glob(f"{sid}_*.png"):
        if old != out:
            old.unlink(missing_ok=True)
    write_json(fd / "local/stills" / f"{sid}.json", {"id": sid, "out": rel(fd, out), "from": None, "recipe": None,
                                                     "upload": name, "size": list(im.size), "at": time.time()})
    return {"id": sid, "src": rel(fd, out), "size": list(im.size)}


def upload_sfx(fd: Path, sid: str, data: bytes, name: str) -> dict:
    """A sound effect of the film's own. It is placed by the mixer on molab at the lines that name it."""
    sid = re.sub(r"[^a-z0-9_]+", "_", fold(sid).lower()).strip("_")[:24]
    ext = (Path(name).suffix or ".wav").lower()
    if not sid:
        raise ValueError("Hiệu ứng cần một tên ngắn (chữ thường, số, gạch dưới).")
    if ext not in (".mp3", ".wav", ".m4a", ".ogg", ".flac"):
        raise ValueError("Chỉ nhận file âm thanh .mp3, .wav, .m4a, .ogg, .flac.")
    if len(data) > 4 << 20:
        raise ValueError("File hiệu ứng lớn hơn 4 MB. Nó đi trong file nguồn, nên hãy cắt còn vài giây (bản mixer chỉ dùng 15 giây đầu).")
    folder = fd / "local/audio/sfx"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{sid}.*"):
        old.unlink(missing_ok=True)
    out = folder / f"{sid}{ext}"
    out.write_bytes(data)
    return {"id": sid, "src": rel(fd, out), "name": name, "size": len(data)}


def drop_local(fd: Path, kind: str, aid: str) -> dict:
    if kind == "sfx":
        for q in (fd / "local/audio/sfx").glob(re.sub(r"[^a-z0-9_]+", "", str(aid).lower()) + ".*"):
            q.unlink(missing_ok=True)
        return {"ok": True}
    if kind == "mix":
        for p in list((fd / "local/audio").glob("mix_*.m4a")) + [fd / "local/audio/mix.json"]:
            p.unlink(missing_ok=True)
        return {"ok": True}
    folder = fd / ("local/stills" if kind == "still" else "local/clips")
    aid = shot_id(aid)
    for p in list(folder.glob(f"{aid}_*")) + [folder / f"{aid}.json"]:
        p.unlink(missing_ok=True)
    return {"ok": True}


def inside(fd: Path, src) -> Path | None:
    """A file named by the page, only if it really is inside the film's folder."""
    if not src:
        return None
    q = (fd / str(src)).resolve()
    return q if q.is_file() and fd.resolve() in q.parents else None


def scene_track(fd: Path, segs: list, total_frames: int, job: dict) -> tuple[Path | None, int]:
    """The sound that came with the clips now in use, laid on the film's timeline: one piece per clip, exactly as
    long as its slot (2000 samples per frame at 48 kHz), each brought to a level set by the story intensity of its
    shot (2 dB per step), short fades at both ends, silence where a slot has no clip sound. Returns (file, clips)."""
    cache = fd / "local/audio/scene"
    cache.mkdir(parents=True, exist_ok=True)
    names, cursor, used, keep = [], 0, 0, set()

    def gap(frames: int) -> None:
        f = cache / f"gap_{frames}.wav"
        if not f.exists():
            run_ff(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{frames / FPS:.6f}", "-c:a", "pcm_s16le", str(f)])
        names.append(f.name)

    rows = sorted(segs, key=lambda x: int(x.get("startFrame") or 0))
    for n, x in enumerate(rows):
        start, frames = int(x.get("startFrame") or 0), max(1, int(x.get("frames") or 1))
        if start < cursor:                              # slots never overlap; a late start gives up its head
            frames, start = frames - (cursor - start), cursor
        if frames <= 0:
            continue
        if start > cursor:
            gap(start - cursor)
        cursor = start + frames
        src = inside(fd, x.get("audio"))
        if not src:
            video = inside(fd, x.get("video"))
            src = video if video and probe(video)["audio"] else None
        if not src:
            gap(frames)
            continue
        inten = max(1, min(5, int(x.get("int") or 3)))
        f = cache / f"seg_{recipe_key(str(src), src.stat().st_mtime_ns, frames, inten)}.wav"
        if not f.exists():
            job["msg"], job["progress"] = f"Đang lấy tiếng của clip {x.get('id', n + 1)} ({n + 1}/{len(rows)})", round(0.7 * n / len(rows), 3)
            dur = frames / FPS
            m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", ff_text(["-t", f"{dur:.4f}", "-i", str(src), "-vn", "-af", "volumedetect", "-f", "null", "-"]))
            mean = float(m.group(1)) if m else -91.0
            if mean < -70:                              # a clip whose sound is silence
                gap(frames)
                continue
            gain = max(-30.0, min(30.0, (-30.0 + 2.0 * (inten - 3)) - mean))
            fade = min(0.3, dur / 3)
            run_ff(["-i", str(src), "-vn", "-af",
                    f"aresample=48000,aformat=sample_fmts=s16:channel_layouts=stereo,volume={gain:.2f}dB,"
                    f"afade=t=in:st=0:d=0.04,afade=t=out:st={dur - fade:.4f}:d={fade:.4f},"
                    f"apad=whole_len={frames * 2000},atrim=end_sample={frames * 2000}", "-c:a", "pcm_s16le", str(f)])
        names.append(f.name)
        keep.add(f.name)
        used += 1
    if total_frames > cursor:
        gap(total_frames - cursor)
    if not used:
        return None, 0
    lst = cache / "concat.txt"
    lst.write_text("".join(f"file '{n}'\n" for n in names), encoding="utf-8")
    out = cache / "scene.wav"
    job["msg"], job["progress"] = "Đang nối tiếng cảnh", 0.72
    run_ff(["-f", "concat", "-safe", "0", "-i", str(lst), "-c:a", "pcm_s16le", str(out)])
    for old in cache.glob("seg_*.wav"):
        if old.name not in keep and time.time() - old.stat().st_mtime > 7 * 86400:
            old.unlink(missing_ok=True)
    return out, used


def remix(fd: Path, body: dict, job: dict) -> dict:
    """A new mix on this machine from the separate tracks of the last molab run: voice, music, effects and the sound
    of the scenes, at the levels chosen here, measured and brought to the target loudness in two passes. The scene
    track can be laid again from the clips now in use, so new takes and edited clips are heard without molab."""
    r = dict(body.get("recipe") or {})
    stems = {k: inside(fd, v) for k, v in (body.get("stems") or {}).items()}
    stems = {k: v for k, v in stems.items() if v}
    if "voice" not in stems:
        raise ValueError("Chưa có rãnh giọng kể riêng (stems) từ molab: chạy lại bước âm thanh rồi nhận gói về.")
    music_file = inside(fd, r.get("musicFile"))
    if music_file:
        stems["music"] = music_file
    scene_gain, rebuilt = 0.0, 0
    segs = (body.get("scene") or {}).get("segments") if r.get("rebuildScene") else None
    if segs:
        if "scene" not in stems:
            raise ValueError("Các rãnh này là của gói kiểu cũ: tiếng cảnh nằm chung rãnh với hiệu ứng nên không thay riêng được. "
                             "Chạy bước âm thanh trên molab một lần bằng notebook mới, rồi dựng lại tiếng cảnh ở đây.")
        job["msg"] = "Đang đo giọng kể"
        voice = loud_of(stems["voice"])
        track, rebuilt = scene_track(fd, segs, int((body.get("scene") or {}).get("totalFrames") or 0), job)
        if track:
            now = loud_of(track)
            if voice and now:                       # the mixer on molab keeps the scene sound 17 LU under the voice
                scene_gain = (voice["I"] - 17.0) - now["I"]
            stems["scene"] = track
    order = [k for k in ("voice", "music", "effects", "scene") if k in stems]
    args, parts, label = [], [], {}
    for n, k in enumerate(order):
        args += ["-i", str(stems[k])]
        gain = num(r, k, 0, -40, 12) + (scene_gain if k == "scene" and rebuilt else 0.0)
        chain = f"[{n}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={gain:.2f}dB"
        if k == "music" and num(r, "musicFade", 0, 0, 10) > 0:
            chain += f",afade=t=in:st=0:d={num(r, 'musicFade', 0, 0, 10):.2f}"
        if r.get("mute_" + k):
            chain += ",volume=0"
        parts.append(chain + f"[s{n}]")
        label[k] = f"[s{n}]"
    if r.get("duck") and "music" in label:
        # the music gives way while the voice speaks (for a music file of your own, which nobody has balanced yet)
        parts.append(f"{label['voice']}asplit=2[vmain][vkey]")
        parts.append(f"{label['music']}[vkey]sidechaincompress=threshold=0.04:ratio=5:attack=15:release=400[mduck]")
        label["voice"], label["music"] = "[vmain]", "[mduck]"
    parts.append("".join(label[k] for k in order) + f"amix=inputs={len(order)}:normalize=0:duration=first[m]")
    target = num(r, "target", -14, -24, -9)
    out = fd / "local/audio" / f"mix_{recipe_key(r, sorted(str(v) for v in stems.values()), [v.stat().st_mtime_ns for v in stems.values()])}.m4a"
    ln = LOUDNORM.format(i=target)
    job["msg"], job["progress"] = "Đang đo bản trộn", 0.78
    first = loud_json(ff_text([*args, "-filter_complex", ";".join(parts + [f"[m]{ln}:print_format=json[o]"]), "-map", "[o]", "-f", "null", "-"]))
    if first:
        ln += (f":measured_I={first['I']}:measured_TP={first['TP']}:measured_LRA={first['LRA']}"
               f":measured_thresh={first['thresh']}:offset={first['offset']}:linear=true")
    job["msg"], job["progress"] = "Đang trộn lại âm thanh", 0.88
    done = loud_json(ff_text([*args, "-filter_complex", ";".join(parts + [f"[m]{ln}:print_format=json[o]"]), "-map", "[o]", "-c:a", "aac",
                              "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out)]))
    for old in (fd / "local/audio").glob("mix_*.m4a"):
        if old != out:
            old.unlink(missing_ok=True)
    info = {"loudness_target": target, "tracks": order, "sceneRebuilt": rebuilt, "twoPass": bool(first),
            "loudness": {"I": done["out_I"], "TP": done["out_TP"], "LRA": done["out_LRA"]} if done else None,
            "note": "đo trước rồi chỉnh (hai lượt)" if first else "một lượt: sai số khoảng 1 LU so với đích"}
    write_json(fd / "local/audio/mix.json", {"out": rel(fd, out), "recipe": r, "info": info, "at": time.time()})
    return {"src": rel(fd, out), "loudness": info["loudness"], "sceneRebuilt": rebuilt}


# ------------------------------------------------------------------------------------------------ the library pack
VIDEO_MODEL = {"pika768": "pika_h3", "pika480": "pika_h3", "pikaref480": "pika_ref", "pikaref768": "pika_ref",
               "h3base": "h3", "wan5b": "wan5b"}


def part_dir(fd: Path, src) -> Path | None:
    """runs/<run>/<part>/... -> the folder of that package."""
    bits = Path(str(src or "")).parts
    return fd / bits[0] / bits[1] / bits[2] if len(bits) > 3 and bits[0] == "runs" else None


def make_library(fd: Path, body: dict, job: dict) -> dict:
    """One zip with the versions in use of everything this film has: start frames, character sheets, clips with
    their sound (also the ones edited on this machine), music, the narration. Step 0e of the notebook unpacks it at
    the start of a molab session, so that session makes only what is new. Same layout as a result package."""
    code = fd.name.split("_", 1)[0]
    items = body.get("items") or {}
    mf = {"schema": "avp.studio.library.v1", "projectCode": code, "madeAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
          "settings": body.get("settings") or {}, "stills": {}, "sheets": {}, "clips": {}, "scores": {},
          "lossless": {"scores": {}}, "h3Prompts": {}}
    out = fd / "exports" / f"{code}_thu_vien_{time.strftime('%Y%m%d-%H%M%S')}.zip"
    tmp = out.with_suffix(".part")
    todo = sum(len(items.get(k) or {}) for k in ("stills", "sheets", "clips", "scores")) or 1
    done = 0

    def step(what: str) -> None:
        nonlocal done
        done += 1
        job["msg"], job["progress"] = f"Đang đóng gói {what} ({done}/{todo})", round(0.9 * done / todo, 3)

    prompts = {}
    for r in runs_of(fd):
        for part in r["parts"]:
            prompts.update((part.get("index") or {}).get("h3Prompts") or {})
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as zf:
            for kind, pref in (("stills", "stills/"), ("sheets", "sheets/")):
                for key, src in (items.get(kind) or {}).items():
                    f = inside(fd, src)
                    if not f or not re.fullmatch(r"[A-Za-z0-9]{1,24}", str(key)):
                        continue
                    step("tranh " + key)
                    data = to_jpeg(f, 95)
                    name = f"{pref}{key}.jpg" if data else f"{pref}{key}{f.suffix.lower()}"
                    zf.writestr(name, data or f.read_bytes())
                    mf[kind][key] = name
            for uid, e in (items.get("clips") or {}).items():
                video = inside(fd, (e or {}).get("src"))
                if not video or not re.fullmatch(r"[A-Za-z0-9\-]{1,24}", str(uid)):
                    continue
                step("clip " + uid)
                vname = f"clips/{uid}{video.suffix.lower()}"
                zf.write(video, vname)
                local = str(e.get("src", "")).startswith("local/")
                audio, aname = inside(fd, e.get("audio")), None
                if audio:
                    aname = f"clips/{uid}{audio.suffix.lower()}"
                    zf.write(audio, aname)
                elif local and probe(video)["audio"]:
                    aname = vname                    # a clip edited here carries its sound inside the video file
                pd = part_dir(fd, e.get("from") if local else e.get("src"))
                model = VIDEO_MODEL.get(str(((read_json(pd / "manifest.json", {}) or {}).get("settings") or {}).get("video") or ""), "") if pd else ""
                mf["clips"][uid] = {"video": vname, "audio": aname, "model": model, "edited": local}
                if isinstance(prompts.get(uid), dict):
                    mf["h3Prompts"][uid] = prompts[uid]
            for sec, src in (items.get("scores") or {}).items():
                f = inside(fd, src)
                if not f or not str(sec).isdigit():
                    continue
                step("nhạc phần " + str(sec))
                name = f"score/sec{sec}{f.suffix.lower()}"
                zf.write(f, name)
                mf["scores"][str(sec)] = name
                pd = part_dir(fd, src)
                full = next(iter(sorted((pd / "lossless").glob(f"sec{sec}.*"))), None) if pd else None
                if full:
                    zf.write(full, f"lossless/{full.name}")
                    mf["lossless"]["scores"][str(sec)] = f"lossless/{full.name}"
            # the narration: its timing file and its sound must be of the same package
            for r in reversed(runs_of(fd)):
                for part in reversed(r["parts"]):
                    i, base = part.get("index") or {}, fd / "runs" / r["dir"] / part["id"]
                    full = (i.get("lossless") or {}).get("narration")
                    if i.get("narration") and (i.get("narrationAudio") or full) and "narration" not in mf:
                        zf.write(base / i["narration"], "narration.json")
                        mf["narration"] = "narration.json"
                        if i.get("narrationAudio"):
                            mf["narrationAudio"] = "audio/" + Path(i["narrationAudio"]).name
                            zf.write(base / i["narrationAudio"], mf["narrationAudio"])
                        if full:
                            mf["lossless"]["narration"] = "lossless/" + Path(full).name
                            zf.write(base / full, mf["lossless"]["narration"])
            zf.writestr("manifest.json", json.dumps(mf, ensure_ascii=False, indent=1))
        tmp.replace(out)
    finally:
        tmp.unlink(missing_ok=True)
    counts = {k: len(mf[k]) for k in ("stills", "sheets", "clips", "scores")} | {"narration": "narration" in mf}
    synced, why = "", ""
    sync = Path(CFG["sync_dir"]) if CFG.get("sync_dir") else None
    if sync and sync.is_dir():
        job["msg"], job["progress"] = "Đang chép gói sang thư mục đồng bộ", 0.93
        dest = sync / code / "library"
        try:
            dest.mkdir(parents=True, exist_ok=True)
            part = dest / (out.name + ".part")
            shutil.copyfile(out, part)
            part.replace(dest / out.name)
            synced = str(dest / out.name)
        except OSError as exc:
            why = f"{type(exc).__name__}: {exc}"
    else:
        why = "chưa đặt thư mục đồng bộ" if not sync else "không thấy thư mục đồng bộ trên máy"
    # only the newest pack is of use (the notebook reads the newest one): older ones this studio wrote are removed
    olds = [q for q in (fd / "exports").glob(f"{code}_thu_vien_*.zip") if q != out]
    if synced:
        olds += [q for q in (sync / code / "library").glob(f"{code}_thu_vien_*.zip") if q.name != out.name]
    for q in olds:
        q.unlink(missing_ok=True)
    info = {"src": rel(fd, out), "name": out.name, "size": out.stat().st_size, "at": time.time(), "counts": counts,
            "synced": synced, "notSynced": why}
    write_json(fd / "exports" / "thu_vien.json", info)
    return info


def upload_music(fd: Path, data: bytes, name: str) -> dict:
    ext = (Path(name).suffix or ".mp3").lower()
    if ext not in (".mp3", ".wav", ".m4a", ".ogg", ".flac"):
        raise ValueError("Chỉ nhận file nhạc .mp3, .wav, .m4a, .ogg, .flac.")
    out = fd / "local/audio" / f"music_upload{ext}"
    for old in (fd / "local/audio").glob("music_upload.*"):
        old.unlink(missing_ok=True)
    out.write_bytes(data)
    return {"src": rel(fd, out), "name": name}


def assemble(fd: Path, body: dict, job: dict) -> dict:
    """A rough cut on this machine: every shot conformed to its slot, joined with straight cuts, the mix underneath."""
    segs = body.get("segments") or []
    if not segs:
        raise ValueError("Phim chưa có cảnh nào.")
    h = 720 if int(body.get("height") or 540) >= 720 else 540
    w = h * 16 // 9
    cuts = fd / "local/cuts"
    names = []
    pad = f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags=bicubic,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={FPS},format=yuv420p"
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-g", str(FPS), "-an"]
    for n, s in enumerate(segs):
        frames = max(1, int(s.get("frames") or 1))
        dur = frames / FPS
        video = (fd / s["video"]).resolve() if s.get("video") else None
        still = (fd / s["still"]).resolve() if s.get("still") else None
        if video and not (video.is_file() and fd.resolve() in video.parents):
            video = None
        if still and not (still.is_file() and fd.resolve() in still.parents):
            still = None
        src = video or still
        stamp = [str(src), src.stat().st_mtime_ns if src else 0, frames, round(float(s.get("offset") or 0), 3), h]
        seg = cuts / f"seg_{recipe_key(stamp)}.mp4"
        if not seg.exists():
            job["msg"] = f"Đang chuẩn bị cảnh {s.get('id', n + 1)} ({n + 1}/{len(segs)})"
            job["progress"] = round(0.9 * n / len(segs), 3)
            if video:
                run_ff(["-ss", f"{max(0.0, float(s.get('offset') or 0)):.3f}", "-i", str(video),
                        "-vf", pad + f",tpad=stop_mode=clone:stop_duration={dur:.3f}", "-frames:v", str(frames), *enc, str(seg)])
            elif still:
                run_ff(["-loop", "1", "-framerate", str(FPS), "-i", str(still), "-vf", pad, "-frames:v", str(frames),
                        *enc, str(seg)])
            else:
                run_ff(["-f", "lavfi", "-i", f"color=c=0x202020:s={w}x{h}:r={FPS}", "-frames:v", str(frames),
                        "-pix_fmt", "yuv420p", *enc, str(seg)])
        names.append(seg.name)
    lst = cuts / "concat.txt"
    lst.write_text("".join(f"file '{n}'\n" for n in names), encoding="utf-8")
    audio = (fd / body["audio"]).resolve() if body.get("audio") else None
    out = fd / "exports" / f"{fd.name.split('_', 1)[0]}_xem-thu_{time.strftime('%Y%m%d-%H%M%S')}.mp4"
    job["msg"], job["progress"] = "Đang nối các cảnh", 0.92
    args = ["-f", "concat", "-safe", "0", "-i", str(lst)]
    if audio and audio.is_file() and fd.resolve() in audio.parents:
        args += ["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest"]
    else:
        args += ["-c:v", "copy", "-an"]
    run_ff([*args, "-movflags", "+faststart", str(out)])
    keep = set(names)
    for old in cuts.glob("seg_*.mp4"):
        if old.name not in keep and time.time() - old.stat().st_mtime > 7 * 86400:
            old.unlink(missing_ok=True)
    return {"src": rel(fd, out), "shots": len(segs), "withClip": sum(1 for s in segs if s.get("video")), "height": h}


JOB_KINDS = {"clip": edit_clip, "still": edit_still, "remix": remix, "assemble": assemble, "library": make_library}


def start_job(code: str, kind: str, body: dict) -> dict:
    if kind not in JOB_KINDS:
        raise ValueError("Không có loại việc này.")
    job = {"id": f"k{int(time.time() * 1000):x}", "film": code, "kind": kind, "target": str(body.get("id") or ""),
           "status": "waiting", "msg": "Đang chờ", "progress": 0, "at": time.time()}
    with LOCK:
        JOBS[job["id"]] = job
        for old in sorted(JOBS.values(), key=lambda j: j["at"])[:-40]:
            JOBS.pop(old["id"], None)
    JOB_Q.put((job, body))
    return job


def worker() -> None:
    while True:
        job, body = JOB_Q.get()
        job["status"], t0 = "running", time.time()
        try:
            job["result"] = JOB_KINDS[job["kind"]](ensure_film(job["film"]), body, job)
            job.update(status="done", progress=1, msg="Xong", took=round(time.time() - t0, 1))
            note(job["film"], {"clip": "Đã chỉnh clip ", "still": "Đã chỉnh tranh ", "remix": "Đã trộn lại âm thanh",
                               "assemble": "Đã dựng bản xem thử", "library": "Đã ghi gói thư viện"}[job["kind"]] + job["target"] + f" ({job['took']} giây)")
        except Exception as exc:
            job.update(status="error", msg=str(exc)[-500:], took=round(time.time() - t0, 1))
            note(job["film"], "Lỗi khi chạy trên máy này: " + str(exc)[-200:], "error")


# ------------------------------------------------------------------------------------------------ the inbox
def downloads_dir() -> Path | None:
    if not CFG.get("watch_downloads"):
        return None
    d = Path(CFG.get("downloads_dir") or (Path.home() / "Downloads"))
    return d if d.is_dir() else None


def watcher() -> None:
    """Result packages find their own way in: films/_inbox, each film's inbox/, the Downloads folder, the HF dataset."""
    sizes: dict[str, tuple[int, int]] = {}
    seen_path = FILMS / "_state.json"
    seen = set((read_json(seen_path, {}) or {}).get("seen", []))
    last_hf = 0.0
    while True:
        try:
            FILMS.mkdir(parents=True, exist_ok=True)
            (FILMS / "_inbox").mkdir(exist_ok=True)
            spots = [(FILMS / "_inbox", "thư mục _inbox", False)]
            spots += [(fd / "inbox", "thư mục inbox", False) for fd in film_dirs().values()]
            if downloads_dir():
                spots.append((downloads_dir(), "thư mục Downloads", True))
            sync = Path(CFG["sync_dir"]) if CFG.get("sync_dir") else None
            if sync and sync.is_dir():
                for d in sync.iterdir():
                    if d.is_dir() and re.fullmatch(r"[A-Za-z0-9]{1,12}", d.name):
                        if (d / "results").is_dir():
                            spots.append((d / "results", "thư mục đồng bộ", True))
                        read_status(d.name.upper(), d / "status.json")
            for folder, label, foreign in spots:
                for p in folder.glob("*.zip"):
                    if re.match(r"^r\d{3}_", p.name) or (foreign and not RESULT_ZIP.match(p.name)):
                        continue
                    st = p.stat()
                    key = f"{p}|{st.st_size}|{st.st_mtime_ns}"
                    if key in seen:
                        continue
                    if sizes.get(str(p)) != (st.st_size, st.st_mtime_ns):       # still being written: look again next round
                        sizes[str(p)] = (st.st_size, st.st_mtime_ns)
                        continue
                    try:
                        ingest(p, label, keep_original=foreign)
                    except Exception as exc:
                        note("?", f"Không đọc được gói {p.name}: {exc}", "error")
                    seen.add(key)
                    write_json(seen_path, {"seen": sorted(seen)[-400:]})
            repo = str(CFG.get("hf_results_repo") or "").strip()
            if repo and time.time() - last_hf > float(CFG.get("hf_poll_seconds") or 45):
                last_hf = time.time()
                pull_hf(repo, seen, seen_path)
        except Exception as exc:
            print("watcher:", type(exc).__name__, exc, flush=True)
        time.sleep(float(CFG.get("poll_seconds") or 4))


def read_status(code: str, path: Path) -> None:
    """status.json written by the molab notebook: progress, speed, errors. Kept in memory and beside the film."""
    try:
        st = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return
    if not isinstance(st, dict) or st.get("updatedAt") == (STATUS.get(code) or {}).get("updatedAt"):
        return
    STATUS[code] = st
    fd = film_dirs().get(code)
    if fd:
        write_json(fd / "inbox" / "status.json", st)


def pull_hf(repo: str, seen: set, seen_path: Path) -> None:
    """Fetch new result packages from the operator's own private dataset (uses the Hugging Face login of this machine)."""
    try:
        from huggingface_hub import HfApi, hf_hub_download
    except Exception:
        return
    dest = FILMS / "_inbox" / "_hf"
    dest.mkdir(parents=True, exist_ok=True)
    for name in HfApi().list_repo_files(repo, repo_type="dataset"):
        m = re.fullmatch(r"([A-Za-z0-9]{1,12})/status\.json", name)
        if m:
            read_status(m.group(1).upper(), Path(hf_hub_download(repo, name, repo_type="dataset", local_dir=str(dest),
                                                                 force_download=True)))
            continue
        if not re.fullmatch(r"[A-Za-z0-9]{1,12}/results/[^/]+\.zip", name) or f"hf|{repo}|{name}" in seen:
            continue
        local = Path(hf_hub_download(repo, name, repo_type="dataset", local_dir=str(dest)))
        try:
            ingest(local, "kho riêng trên Hugging Face", keep_original=False)
        finally:
            seen.add(f"hf|{repo}|{name}")
            write_json(seen_path, {"seen": sorted(seen)[-400:]})


# ------------------------------------------------------------------------------------------------ http
class Handler(BaseHTTPRequestHandler):
    server_version = "AVPStudio/" + VERSION
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):   # keep the console for events worth reading
        return

    def _ok_host(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        origin = self.headers.get("Origin")
        if host not in ("127.0.0.1", "localhost", "[::1]"):
            return False
        if origin and urlparse(origin).hostname not in ("127.0.0.1", "localhost", "::1"):
            return False
        return True

    def _send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8", extra: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, data, code: int = 200):
        self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _body(self, limit: int = 1 << 31) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        if n > limit:
            raise ValueError("File quá lớn.")
        return self.rfile.read(n) if n else b""

    def _file(self, path: Path, download: str | None = None):
        if not path.is_file():
            return self._json({"error": "Không có file này."}, 404)
        size = path.stat().st_size
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix.lower() in (".js", ".css", ".html", ".json", ".srt", ".md", ".txt", ".py"):
            ctype = {".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".json": "application/json",
                     ".py": "text/x-python"}.get(path.suffix.lower(), "text/plain") + "; charset=utf-8"
        start, end, code = 0, size - 1, 200
        rng = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
        if rng and size:
            if rng.group(1):
                start = int(rng.group(1))
                end = min(size - 1, int(rng.group(2))) if rng.group(2) else size - 1
            elif rng.group(2):
                start = max(0, size - int(rng.group(2)))
            if start > end or start >= size:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            code = 206
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-cache")
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1 << 18, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionError, OSError):
            pass

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self._ok_host():
            return self._json({"error": "forbidden"}, 403)
        url = urlparse(self.path)
        path, q = unquote(url.path), parse_qs(url.query)
        try:
            if path == "/api/ping":
                dl = downloads_dir()
                return self._json({"ok": True, "version": VERSION, "ffmpeg": bool(ffmpeg_exe()), "pil": have_pil(),
                                   "films": str(FILMS), "notebook": NOTEBOOK.exists(), "watchDownloads": str(dl) if dl else "",
                                   "hfRepo": str(CFG.get("hf_results_repo") or ""), "syncDir": str(CFG.get("sync_dir") or "")})
            if path == "/api/films":
                return self._json({"films": [{"code": c, "dirName": d.name, "title": (read_json(d / "film.json", {}) or {}).get("title", ""),
                                              "runs": len(runs_of(d))} for c, d in film_dirs().items()]})
            if path == "/api/poll":
                with LOCK:
                    jobs = sorted(JOBS.values(), key=lambda j: j["at"])[-12:]
                    return self._json({"versions": dict(VERSIONS), "jobs": jobs, "events": EVENTS[-8:],
                                       "status": dict(STATUS), "now": time.time()})
            if path == "/api/config":
                return self._json({k: CFG.get(k) for k in ("watch_downloads", "downloads_dir", "sync_dir", "hf_results_repo")}
                                  | {"downloadsFound": str(downloads_dir() or ""),
                                     "syncFound": bool(CFG.get("sync_dir")) and Path(CFG["sync_dir"]).is_dir()})
            m = re.fullmatch(r"/api/film/([A-Za-z0-9]{1,12})", path)
            if m:
                return self._json(film_payload(clean_code(m.group(1))))
            m = re.fullmatch(r"/media/([A-Za-z0-9]{1,12})/(.+)", path)
            if m:
                fd = film_dirs().get(m.group(1).upper())
                target = (fd / m.group(2)).resolve() if fd else None
                if not target or fd.resolve() not in target.parents:
                    return self._json({"error": "Không có file này."}, 404)
                return self._file(target, target.name if "dl" in q else None)
            rel_path = "index.html" if path in ("/", "") else path.lstrip("/")
            target = (FRONTEND / rel_path).resolve()
            if FRONTEND.resolve() not in target.parents and target != FRONTEND.resolve():
                return self._json({"error": "forbidden"}, 403)
            return self._file(target)
        except Exception as exc:
            return self._json({"error": f"{type(exc).__name__}: {exc}"}, 500)

    def do_PUT(self):
        self.do_POST()

    def do_POST(self):
        if not self._ok_host():
            return self._json({"error": "forbidden"}, 403)
        url = urlparse(self.path)
        path, q = unquote(url.path), parse_qs(url.query)
        try:
            if path == "/api/config":
                body = json.loads(self._body(1 << 20).decode("utf-8") or "{}")
                for k in ("watch_downloads", "downloads_dir", "sync_dir", "hf_results_repo"):
                    if k in body:
                        CFG[k] = bool(body[k]) if k == "watch_downloads" else str(body[k] or "").strip()
                write_json(CONFIG, {k: CFG[k] for k in DEFAULT_CONFIG if k in CFG})
                return self._json({"ok": True})
            m = re.fullmatch(r"/api/film/([A-Za-z0-9]{1,12})(?:/([a-z-]+))?", path)
            if not m:
                return self._json({"error": "Không có đường dẫn này."}, 404)
            code, action = clean_code(m.group(1)), m.group(2) or "save"
            if action in ("ingest", "upload-still", "upload-music", "upload-sfx"):
                data, name = self._body(), (q.get("name") or ["upload"])[0]
                fd = ensure_film(code)
                if action == "ingest":
                    tmp = fd / "inbox" / ("_nhap_" + re.sub(r"[^\w.\-]+", "_", name))
                    tmp.write_bytes(data)
                    try:
                        return self._json(ingest(tmp, "nạp tay trong giao diện", code, keep_original=False))
                    finally:
                        tmp.unlink(missing_ok=True)
                if action == "upload-still":
                    res = upload_still(fd, (q.get("id") or [""])[0], data, name)
                    note(code, f"Đã thay tranh {res['id']} bằng file {name}")
                    return self._json(res)
                if action == "upload-sfx":
                    res = upload_sfx(fd, (q.get("id") or [""])[0], data, name)
                    note(code, f"Đã nhận hiệu ứng {res['id']} ({name})")
                    return self._json(res)
                res = upload_music(fd, data, name)
                note(code, f"Đã nhận file nhạc {name}")
                return self._json(res)
            body = json.loads(self._body(64 << 20).decode("utf-8") or "{}")
            if action == "save":
                return self._json(save_film(code, body))
            if action == "source":
                return self._json(make_source(code, body))
            if action == "job":
                return self._json(start_job(code, str(body.get("kind")), body))
            if action == "drop-local":
                res = drop_local(ensure_film(code), str(body.get("kind")), str(body.get("id")))
                note(code, (f"Đã bỏ file hiệu ứng {body.get('id')}" if body.get("kind") == "sfx"
                            else f"Đã bỏ bản chỉnh trên máy của {body.get('id')}"))
                return self._json(res)
            if action == "reveal":
                # open one of the film's own folders in the file manager of this machine
                sub = {"root": "", "source": "source", "exports": "exports", "runs": "runs", "inbox": "inbox"}.get(str(body.get("where")))
                if sub is None:
                    return self._json({"error": "Không có thư mục này."}, 400)
                target = ensure_film(code) / sub
                if hasattr(os, "startfile"):
                    os.startfile(str(target))
                return self._json({"ok": True, "path": str(target)})
            if action == "scan":
                return self._json({"ok": True})
            return self._json({"error": "Không có thao tác này."}, 404)
        except Exception as exc:
            return self._json({"error": str(exc) or type(exc).__name__}, 400)


def main() -> None:
    port = int(os.environ.get("AVP_STUDIO_PORT") or CFG.get("port") or 8765)
    FILMS.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=worker, daemon=True).start()
    if "--no-watch" not in sys.argv:
        threading.Thread(target=watcher, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.daemon_threads = True
    print(f"Xưởng phim đang chạy: http://127.0.0.1:{port}/  (Ctrl+C để tắt)", flush=True)
    print(f"Thư mục phim: {FILMS}", flush=True)
    dl = downloads_dir()
    for code, fd in film_dirs().items():
        st = read_json(fd / "inbox" / "status.json")
        if isinstance(st, dict):
            STATUS[code] = st
    print("Tự nhận gói kết quả từ: films/_inbox" + (f", {dl}" if dl else "") + (f", {CFG['sync_dir']}" if CFG.get("sync_dir") else "")
          + (f", kho {CFG['hf_results_repo']}" if CFG.get("hf_results_repo") else ""), flush=True)
    if "--open" in sys.argv:
        import webbrowser
        threading.Timer(0.8, lambda: webbrowser.open(f"http://127.0.0.1:{port}/")).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marimo",
#     "numpy",
#     "torch",
#     "soundfile",
#     "pillow",
#     "opencv-python-headless",
#     "imageio-ffmpeg",
#     "diffusers>=0.43",
#     "transformers>=4.57",
#     "peft",
#     "accelerate",
#     "safetensors",
#     "huggingface_hub",
#     "ftfy",
#     "kokoro>=0.9.4",
#     "font-source-serif-pro",
#     "font-source-sans-pro",
# ]
# [tool.marimo.runtime]
# dotenv = [".env"]   # where the Secrets panel saves AVP_SYNC / AVP_GDRIVE (beside the notebook, kept between sessions)
# ///
#
# molab_clips_A.py - A001 "Sơn Tinh and Thủy Tinh", FULL EPISODE as moving pictures with scene sound, made on molab.
#
# One notebook, run on molab with the GPU on, button by button, with someone at the computer (molab does not
# allow unattended jobs):
#   1 narration (Kokoro, or the optional designed VoxCPM2 narrator)   2 shot plan   3 start frames (Z-Image)
#   5 clips: MiniMax-H3 / Pika H3 Flex makes picture AND synchronized sound from each start frame; the model's own
#     Qwen3-VL-32B conditioner first acts as a director and writes timed action, camera and sound for every clip;
#     either one clip per shot, or multi-shot sequences of up to 14 s; a 480p draft mode for quick tests
#     (4 and the Wan modes: the older Wan2.2-TI2V-5B path, kept for comparison)
#     optional reference mode (ref2va): the start frame and character sheets (step 3b) go in as reference images
#     so that a character keeps one face and costume across the shots of a sequence
#   6 music (6a: MiniMax Music 3 composes an instrumental cue per section; or synthesised; or your files)
#     + ambience + effects + H3 scene sound, mixed under the voice to -14 LUFS
#   7 final 1080p MP4 + English SRT + thumbnail + YouTube upload notes + automatic checks   8 downloads
#
# Realistic films (2026-12-15): speed mode "WAN 2.2 A14B" makes the clips with Wan2.2 I2V A14B + the lightx2v 4-step
# LoRAs (both Apache-2.0, so the film can be monetised anywhere). It has no sound of its own: ambience ("cave",
# "sea", "hall" ...) and effects are synthesised here. This path, the Music 3 score and the VoxCPM2 narrator made
# film A002 on molab on 2026-12-15 (192 clips in 4.1 h). Added on 2026-12-16 and NOT yet run on a GPU: the short
# dissolve on calm cuts (softCut), the calm "hold" prompt for the later clips of a long shot, the lower limiter,
# the film finish of the render (finishLook; tried on one still on a laptop) and the music level (musicLevel).
#
# STATUS 2026-12-13: the Wan path ran on molab (narration, stills, test clips). The H3 path, the director, the
# sequence mode, the 480p draft and the reference mode have NEVER run on
# a GPU: they were written against the
# source of diffusers 0.43 (modular pipelines minimax_h3 / pika_h3_flex) and the model cards, and checked on the
# laptop for syntax and marimo structure only. Speed, memory and how well H3 keeps the painted style are unmeasured;
# step 5a measures them.
# Script: episodes/A001_son_tinh_thuy_tinh/script_v2.md (directed rewrite). AI-written draft, not fact-checked.
# Licences (from the model cards): Kokoro-82M, Z-Image-Turbo, Wan2.2-TI2V-5B, VoxCPM2: Apache-2.0.
#   RESTRICTED, testing only: Pika H3 Flex and MiniMax-H3 (MiniMax H3 Community Licence: not offered in the US, EU,
#   UK or South Korea and no display of outputs there), Wan 5B Turbo (CC BY-NC-SA). Step 7 flags any clip made
#   with them.
# Music, ambience and effects are synthesised in this notebook (numpy), or taken from files you upload.
# Rules kept: plain Python in marimo cells; no servers, ports, tunnels, SSH, ComfyUI, daemons or scheduling.

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium", app_title="A001 full episode")


@app.cell
def _():
    import marimo as mo
    return (mo,)


@app.cell(hide_code=True)
def _():
    # ---------------------------------------------------------------- 0a. the film packed into this file
    # studio.py replaces the next line when it writes films/<film>/source/<CODE>_molab_sNNN.py: the script, the
    # settings, the queue and the approved start frames of one film, as a zip in base64. Empty = the built-in film.
    FILM_PACKAGE_B64 = ""   # AVP:FILM_PACKAGE
    return (FILM_PACKAGE_B64,)


@app.cell
def _(mo):
    mo.md(
        """
        # Xưởng phim AI: notebook tạo hình, tiếng và dựng phim trên molab

        Bấm từng nút **từ trên xuống**, đợi ô đó xong rồi mới bấm nút sau, và ngồi trước máy trong lúc chạy.

        0b. **Phim đóng sẵn trong file này:** file do xưởng phim trên máy xuất ra (`films/<phim>/source/*_molab_sNNN.py`)
            đã chứa kịch bản, cấu hình, hàng đợi và tranh đã duyệt của một phim. Ô **0b** cho biết phim nào đang nạp;
            bấm một nút **Chạy hàng đợi từ Frontend**. Kết quả được đóng gói `*_ket_qua_*.zip`: nếu đã đặt nơi đồng bộ
            (ô **0d**) thì gói và tiến trình tự ghi ra đó, không thì bấm nút tải về. Vẫn có thể thả riêng một file
            `*_gui_molab.json` vào ô 0b như trước.
        1. **Giọng đọc**: chọn giọng (Kokoro, hoặc VoxCPM2 diễn cảm hơn) rồi nghe thử. Mọi bước sau dựa vào thời
           lượng của giọng đang chọn, nên chọn giọng trước khi làm clip.
        2. **Kế hoạch cảnh**: bảng tất cả cảnh và độ dài.
        3. **Tranh khởi đầu** (Z-Image): xem lưới tranh, gõ mã cảnh cần vẽ lại.
        4. Chỉ cần cho các chế độ Wan cũ. Dùng H3 thì bỏ qua.
        5. **Clip**: H3 tạo hình chuyển động kèm tiếng khớp hình; đạo diễn AI viết kịch bản từng clip. Thử bằng
           *NHÁP 480p* + **5a** trước, ưng rồi đổi sang *768p* và bấm **5b** (chạy nhiều lần được, clip đã xong
           được giữ).
        6. **Âm thanh**: nhạc, tiếng cảnh của H3, hiệu ứng, trộn dưới giọng đọc về −14 LUFS.
        7. **Dựng video cuối** + phụ đề + ảnh bìa + ghi chú đăng YouTube + bảng kiểm tra tự động.
        8. **Tải về**.

        Lỗi ở ô nào: chép nguyên khối **COPY THIS BACK** gửi lại. Hết phiên molab: file lớn hơn 1 GB và model bị
        xóa, nên tải video về ngay khi dựng xong.
        """
    )
    return


@app.cell
def _(mo):
    # ---------------------------------------------------------------- 0b. frontend sync widgets
    frontend_file = mo.ui.file(
        filetypes=[".json"],
        kind="area",
        label="Thả file *_gui_molab.json xuất từ frontend vào đây (tùy chọn)",
    )
    clear_fe_btn = mo.ui.run_button(label="Gỡ gói frontend (về mặc định)", kind="neutral")
    fe_run_btn = mo.ui.run_button(label="▶ Chạy trọn gói hàng đợi từ Frontend", kind="success")
    ship_btn = mo.ui.run_button(label="Đóng gói phần mới và gửi về máy", kind="neutral")
    drive_btn = mo.ui.run_button(label="Đăng nhập Google Drive cho phiên này", kind="neutral")
    restore_btn = mo.ui.run_button(label="Lấy lại kết quả của các phiên trước", kind="neutral")
    return clear_fe_btn, drive_btn, fe_run_btn, frontend_file, restore_btn, ship_btn


@app.cell
def _(BASE_CHARACTERS, BASE_DISSOLVE, BASE_LEXICON, BASE_LINES, BASE_NEGATIVE, BASE_SECTION_NAMES, BASE_SOURCES,
      BASE_STYLE, BASE_SUBTITLE, BASE_TITLE, BASE_TITLE_AFTER_LINE, BASE_VIDEO_STYLE, BASE_VIDEO_TITLE, BASE_VOICE,
      BASE_VOICE_LANG, clear_fe_btn, FILM_PACKAGE_B64, frontend_file, mo, SPEED_MODES, UPLOAD, WORK):
    # ---------------------------------------------------------------- 0b. load & apply frontend bundle
    import json as _fe_json

    _bundle_path = WORK / "frontend_bundle.json"
    _fe_err = ""
    if clear_fe_btn.value:
        if _bundle_path.exists():
            _bundle_path.unlink()
    elif frontend_file.value:
        try:
            _raw_bytes = frontend_file.value[0].contents
            _parsed = _fe_json.loads(_raw_bytes.decode("utf-8"))
            if not isinstance(_parsed, dict):
                raise ValueError("File JSON phải là đối tượng.")
            _bundle_path.write_text(_fe_json.dumps(_parsed, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception as _exc:
            _fe_err = f"Không đọc được file frontend: `{type(_exc).__name__}: {_exc}`."

    _bundle = None
    if _bundle_path.exists():
        try:
            _bundle = _fe_json.loads(_bundle_path.read_text(encoding="utf-8"))
        except Exception as _exc:
            _fe_err = f"Không đọc được `{_bundle_path.name}`: `{_exc}`."

    # The film packed into this file (cell 0a). It is used unless a newer bundle was dropped into the box above.
    _packed, _pkg_stills = None, []
    if FILM_PACKAGE_B64:
        import base64 as _b64
        import io as _pio
        import zipfile as _pzf
        import zlib as _zlib
        try:
            _pz = _pzf.ZipFile(_pio.BytesIO(_b64.b64decode(FILM_PACKAGE_B64)))
            _packed = _fe_json.loads(_pz.read("bundle.json").decode("utf-8"))
            if _bundle is None or str(_packed.get("exportedAt") or "") >= str(_bundle.get("exportedAt") or ""):
                _bundle = _packed
        except Exception as _exc:
            _fe_err = f"Không đọc được gói phim đóng sẵn trong file: `{type(_exc).__name__}: {_exc}`."
        if _packed is not None:
            # approved start frames travel inside the package: they land in stills_upload/, where step 3 takes
            # them instead of drawing. Frames from an older package that are no longer attached are removed.
            try:
                from PIL import Image as _PImage
                _keep = set()
                for _n in _pz.namelist():
                    if not (_n.startswith("stills/") and _n.lower().endswith((".jpg", ".jpeg", ".png"))):
                        continue
                    _sid = _n.split("/")[-1].rsplit(".", 1)[0]
                    _raw = _pz.read(_n)
                    _sig = f"{len(_raw)}-{_zlib.crc32(_raw)}"
                    _dst, _mark = UPLOAD / f"{_sid}.png", UPLOAD / f"{_sid}.from_package"
                    if not (_dst.exists() and _mark.exists() and _mark.read_text() == _sig):
                        _PImage.open(_pio.BytesIO(_raw)).convert("RGB").save(_dst, "PNG")
                        _mark.write_text(_sig)
                    _keep.add(_sid)
                    _pkg_stills.append(_sid)
                for _mark in UPLOAD.glob("*.from_package"):
                    if _mark.stem not in _keep:
                        (UPLOAD / f"{_mark.stem}.png").unlink(missing_ok=True)
                        _mark.unlink(missing_ok=True)
            except Exception as _exc:
                _fe_err = f"Không giải nén được tranh kèm trong gói phim: `{type(_exc).__name__}: {_exc}`."

    def _pick_speed_mode(video_id):
        _keys = list(SPEED_MODES)
        _want = {
            "pika768": ("pika_h3", 768),
            "pika480": ("pika_h3", 480),
            "pikaref480": ("pika_ref", 480),
            "pikaref768": ("pika_ref", 768),
            "h3base": ("h3", 768),
            "wan5b": ("wan5b", 704),
            "wan14": ("wan14", 720),
        }.get(video_id)
        if not _want:
            return _keys[0]
        for _k in _keys:
            _v = SPEED_MODES[_k]
            if _v[3] == _want[0] and _v[4][1] == _want[1]:
                return _k
        return _keys[0]

    _voice_labels = {
        "kokoro": "Kokoro bm_george (ổn định, đã dùng)",
        "voxcpm": "VoxCPM2: giọng kể thiết kế riêng, diễn cảm theo từng câu (thử nghiệm, phải cài thêm)",
    }
    _scene_labels = {
        "shot": "Từng cảnh một clip: mỗi cảnh bắt đầu từ tranh đã duyệt",
        "scene": "Phân đoạn liền mạch: gộp 2-5 cảnh thành một clip (tới 14 giây ở 480p, 8,5 giây ở 768p), H3 tự "
                 "cắt cảnh (thử nghiệm)",
    }
    _music_labels = {
        "music3": "Nhạc MiniMax Music 3 soạn riêng cho từng phần (thử nghiệm; bấm 6a trước)",
        "synth": "Nhạc tự tổng hợp bằng code (đơn giản)",
        "upload": "Nhạc tự tổng hợp bằng code (đơn giản)",
    }

    _code = str((((_bundle or {}).get("project") or {}).get("code")) or "A001").upper()
    _is_base = not _bundle or _code == "A001"          # the film written into this notebook
    LINES = BASE_LINES
    CHARACTERS = dict(BASE_CHARACTERS) if _is_base else {}
    SECTION_NAMES = dict(BASE_SECTION_NAMES)
    TITLE_AFTER_LINE = BASE_TITLE_AFTER_LINE

    _st = (_bundle or {}).get("settings") or {}
    _proj = (_bundle or {}).get("project") or {}
    _shot_notes = (_bundle or {}).get("shotNotes") or {}
    _jobs = (_bundle or {}).get("jobs") or []
    _tp = (_bundle or {}).get("testPlan") or {}

    _edited_lines = 0
    _edited_shots = 0
    if _bundle and isinstance(_bundle.get("lines"), list) and _bundle["lines"]:
        _new_lines = []
        for _idx, _ln in enumerate(_bundle["lines"]):
            _raw_shots = _ln.get("shots")
            if isinstance(_raw_shots, list) and _raw_shots:
                _shots_t = [(_sh.get("phrase"), str(_sh.get("picture", "")), str(_sh.get("motion", "")))
                            for _sh in _raw_shots]
            else:
                _shots_t = None
            _item = {
                "sec": int(_ln.get("sec", 1)),
                "text": str(_ln.get("text", "")),
                "voice": str(_ln.get("voice", "even")),
                "pause": float(_ln.get("pause", 0.5)),
                "int": int(_ln.get("int", 3)),
                "shots": _shots_t,
                "sfx": tuple(_ln.get("sfx") or ()),
            }
            _new_lines.append(_item)
            if _idx < len(BASE_LINES):
                _b = BASE_LINES[_idx]
                if (_item["text"] != _b["text"] or _item["voice"] != _b["voice"]
                        or abs(_item["pause"] - _b["pause"]) > 1e-4 or _item["int"] != _b["int"]):
                    _edited_lines += 1
                if _item["shots"] != _b["shots"]:
                    _edited_shots += 1
            else:
                _edited_lines += 1
        LINES = _new_lines

    if _proj.get("sections"):
        SECTION_NAMES = {int(s["id"]): (s.get("en") or s.get("name") or f"Section {s['id']}")
                         for s in _proj["sections"] if "id" in s}
    if "titleAfterLine" in _proj and _proj["titleAfterLine"] is not None:
        TITLE_AFTER_LINE = int(_proj["titleAfterLine"])
    if _proj.get("characters"):
        for _ch in _proj["characters"]:
            _cid = str(_ch.get("id", "")).strip().lower()
            if _cid and _ch.get("prompt"):
                _old_name = CHARACTERS[_cid][0] if _cid in CHARACTERS else str(_ch.get("nameEn") or _ch.get("name", _cid))
                CHARACTERS[_cid] = (_old_name, str(_ch["prompt"]))

    _still_ids = [str(x).strip().upper() for x in _tp.get("stillIds", []) if str(x).strip()]
    _sheet_ids = [str(x).strip().lower() for x in _tp.get("sheetIds", []) if str(x).strip()]
    _clip_ids = [str(x).strip().upper() for x in _tp.get("clipIds", []) if str(x).strip()]
    _dir_ids = [str(x).strip().upper() for x in _tp.get("directorIds", []) if str(x).strip()]
    _redraw_default = ", ".join(dict.fromkeys(_still_ids + _sheet_ids))
    _redo_default = ", ".join(dict.fromkeys(_clip_ids))

    # Everything that belongs to one film and not to the pipeline. A package may carry it in project.production;
    # what it leaves out falls back to the built-in film only when the package IS the built-in film.
    import re as _fre
    import unicodedata as _ud

    _prod = _proj.get("production") or {}

    def _txt(key, base):
        _v = _prod.get(key)
        return str(_v).strip() if isinstance(_v, str) and _v.strip() else base

    TITLE = _txt("title", BASE_TITLE if _is_base else str(_proj.get("titleEn") or _proj.get("title") or _code))
    SUBTITLE = _txt("subtitle", BASE_SUBTITLE if _is_base else str(_proj.get("subtitle") or ""))
    VIDEO_TITLE = _txt("videoTitle", BASE_VIDEO_TITLE if _is_base else (f"{TITLE}: {SUBTITLE}" if SUBTITLE else TITLE))
    STYLE = _txt("style", BASE_STYLE)
    VIDEO_STYLE = _txt("videoStyle", BASE_VIDEO_STYLE)
    NEGATIVE = _txt("negative", BASE_NEGATIVE)
    VOICE = _txt("voice", BASE_VOICE)
    VOICE_LANG = _txt("voiceLang", BASE_VOICE_LANG)
    LEXICON = ([(str(_a), str(_b)) for _a, _b in _prod["lexicon"]] if isinstance(_prod.get("lexicon"), list)
               else (BASE_LEXICON if _is_base else []))
    SOURCES = ([str(_s) for _s in _prod["sources"]] if isinstance(_prod.get("sources"), list)
               else (BASE_SOURCES if _is_base else []))
    if isinstance(_proj.get("dissolveInto"), list):
        DISSOLVE = tuple(int(_x) for _x in _proj["dissolveInto"])
    else:
        DISSOLVE = BASE_DISSOLVE if _is_base else tuple(sorted({_ln["sec"] for _ln in LINES}))

    _ttext = str(_prod.get("thumbText") or "").strip()
    _score_ids = sorted({int(_x) for _x in (_tp.get("scoreIds") or []) if str(_x).strip().lstrip("-").isdigit()})
    if "\n" in _ttext or "|" in _ttext:
        _tl = [_x.strip() for _x in _fre.split(r"[\n|]", _ttext, maxsplit=1)]
    elif " " in _ttext and len(_ttext) > 12:
        _gaps = [_i for _i, _c in enumerate(_ttext) if _c == " "]
        _cut = min(_gaps, key=lambda _i: abs(_i - len(_ttext) / 2))
        _tl = [_ttext[:_cut], _ttext[_cut + 1:]]
    else:
        _tl = [_ttext, ""]
    _slug = _fre.sub(r"[^a-z0-9]+", "_", "".join(
        _c for _c in _ud.normalize("NFD", TITLE.replace("đ", "d").replace("Đ", "D")) if _ud.category(_c) != "Mn"
    ).lower()).strip("_")[:40] or "film"
    # Sound effects of this film's own (files sent inside the source file): name -> file, level, offset, and the
    # words that describe the sound to the video model.
    _own_sfx = {}
    _sfx_dir = WORK / "sfx_upload"
    if _packed is not None and _bundle is _packed:
        try:
            _sfx_dir.mkdir(parents=True, exist_ok=True)
            _sfx_files = {}
            for _n in _pz.namelist():
                if _n.startswith("sfx/") and _n.lower().endswith((".wav", ".mp3", ".m4a", ".ogg", ".flac")):
                    _dst = _sfx_dir / _n.split("/")[-1]
                    _raw = _pz.read(_n)
                    if not (_dst.exists() and _dst.stat().st_size == len(_raw)):
                        _dst.write_bytes(_raw)
                    _sfx_files[_dst.stem] = _dst
            for _e in (_prod.get("sfx") or []):
                _sid = str(_e.get("id") or "").strip()
                if _sid:
                    _own_sfx[_sid] = {"file": str(_sfx_files[_sid]) if _sid in _sfx_files else "",
                                      "gain": float(_e.get("gain") or 0.0), "offset": float(_e.get("offset") or 0.0),
                                      "words": str(_e.get("words") or "").strip()}
        except Exception as _exc:
            _fe_err = f"Không giải nén được hiệu ứng âm thanh kèm trong gói phim: `{type(_exc).__name__}: {_exc}`."
    _amb_kinds = ("rain", "outdoor", "wind", "indoor", "cave", "sea", "hall", "none")
    _amb = {int(_k): str(_v) for _k, _v in (_prod.get("ambience") or {}).items()
            if str(_k).lstrip("-").isdigit() and str(_v) in _amb_kinds}
    for _sec in sorted({_ln["sec"] for _ln in LINES}):
        # the built-in film is a flood story: rain in its sections 1, 4 and 7. Another film gets no background
        # sound it did not ask for.
        _amb.setdefault(_sec, ("rain" if _sec in (1, 4, 7) else "outdoor") if _is_base else "none")
    FILM = {
        "code": _code,
        "title": str(_proj.get("title") or ("Sơn Tinh – Thủy Tinh" if _is_base else TITLE)),
        "is_base": _is_base,
        "packaged": _packed is not None and _bundle is _packed,
        "source_id": str(((_bundle or {}).get("source") or {}).get("id") or ""),
        "stem": "final_sontinh_v2" if _is_base else f"{_code}_{_slug}",
        "thumb_shot": str(_prod.get("thumbShot") or ("L08" if _is_base else "")).strip(),
        "thumb_lines": tuple(_tl) if _ttext else (("THE GOD WHO", "LOST A BRIDE") if _is_base else (TITLE.upper(), "")),
        "test_ids": [str(_x).strip() for _x in (_prod.get("testIds") or (["L08", "L45", "L49"] if _is_base else []))],
        "lines_vi": _prod.get("linesVi") if isinstance(_prod.get("linesVi"), list) else None,
        "score_style": str(_prod.get("scoreStyle") or "").strip(),
        "score_brief": {int(_k): str(_v) for _k, _v in (_prod.get("scoreBrief") or {}).items() if str(_v).strip()},
        "title_candidates": [str(_x) for _x in (_prod.get("titleCandidates") or []) if str(_x).strip()],
        "logline_en": str(_prod.get("loglineEn") or "").strip(),
        "tags": str(_prod.get("tags") or "").strip(),
        "fact_check": str(_prod.get("factCheck") or "").strip(),
        "attached_stills": sorted(_pkg_stills),
        "clip_look": str(_prod.get("clipLook") or "").strip(),
        "ambience": _amb,
        "ambience_words": {int(_k): str(_v).strip() for _k, _v in (_prod.get("ambienceWords") or {}).items()
                           if str(_k).lstrip("-").isdigit() and str(_v).strip()},
        "sfx": _own_sfx,
        # optional, per film: seconds of silence before the first line (None = the pipeline's own), how 16 fps
        # clips are brought to 24 fps ("mci" = motion interpolation, "dup" = repeated frames), and the film's own
        # sentence about how it was made ({video}, {voice}, {music} are filled in)
        "lead_in": float(_prod["leadIn"]) if isinstance(_prod.get("leadIn"), (int, float)) else None,
        "interp": str(_prod.get("interp") or "mci").strip(),
        # optional, per film: seconds of a short dissolve on calm cuts inside a section (0 = every cut is hard).
        # Used where both shots last at least 2 s and the incoming line's intensity is at most softCutUpTo
        # (3 unless the film says otherwise; 4 leaves hard cuts only on the strongest lines).
        "soft_cut": min(0.5, max(0.0, float(_prod["softCut"]))) if isinstance(_prod.get("softCut"), (int, float))
        else 0.0,
        "soft_cut_up_to": min(5, max(1, int(_prod["softCutUpTo"]))) if isinstance(_prod.get("softCutUpTo"), int)
        else 3,
        "disclosure": str(_prod.get("disclosure") or "").strip(),
        # "motion": the clip prompt is the shot's motion text alone (an image-to-video model reads the scene from
        # the start frame; repeating the picture's description makes it move less)
        "clip_prompt": str(_prod.get("clipPrompt") or "").strip(),
        # how far under the voice the background sound sits, in LU. 31 suits clips that bring their own scene
        # sound (H3); a film whose clips are silent wants its background closer (about 24).
        "amb_lu": float(_prod["ambienceLevel"]) if isinstance(_prod.get("ambienceLevel"), (int, float)) else 31.0,
        # how far under the voice the music sits, in LU (20 unless the film says otherwise; it dips 7 dB more
        # while the voice speaks)
        "music_lu": float(_prod["musicLevel"]) if isinstance(_prod.get("musicLevel"), (int, float)) else 20.0,
        # optional, per film: a film finish on the final frames: {"contrast", "tone", "vignette", "bloom", "grain"},
        # each 0..1 (see make_finish in the render step). Absent = the frames are left as they are.
        "finish_look": dict(_prod["finishLook"]) if isinstance(_prod.get("finishLook"), dict) else None,
        # optional, per film: "soft" = the gentler Kokoro reading (near the voice's natural pace, a real pause
        # between the sentences of a line, eased line edges); and words whose phonemes the film spells out itself
        # (names the voice's dictionary gets wrong), as [word, phonemes] in the voice's own phoneme letters
        "delivery": "soft" if str(_prod.get("delivery") or "").strip() == "soft" else "",
        "phonemes": [(str(_e[0]), str(_e[1])) for _e in (_prod.get("phonemes") if isinstance(_prod.get("phonemes"), list)
                                                         else [])
                     if isinstance(_e, (list, tuple)) and len(_e) == 2 and str(_e[0]).strip() and str(_e[1]).strip()],
    }

    FRONTEND_CFG = {
        "active": bool(_bundle),
        "code": str(_proj.get("code") or "A001"),
        "title": str(_proj.get("title") or "Sơn Tinh – Thủy Tinh"),
        "exported_at": str((_bundle or {}).get("exportedAt") or ""),
        "settings": _st,
        "defaults": {
            "voice_label": _voice_labels.get(_st.get("voice"), _voice_labels["kokoro"]),
            "read": FILM["delivery"] or "classic",
            "speed_label": _pick_speed_mode(_st.get("video")),
            "scene_label": _scene_labels.get(_st.get("staging"), _scene_labels["shot"]),
            "director": _st.get("director", "on") != "off",
            "music_label": _music_labels.get(_st.get("music"), _music_labels["music3"]),
            "upscale": _st.get("finish") == "sr",
            "redraw_text": _redraw_default,
            "redo_text": _redo_default,
        },
        "shot_notes": _shot_notes,
        "jobs": _jobs,
        "plan": {
            "want_narration": bool(_tp.get("wantNarration", False)),
            "want_all_stills": bool(_tp.get("wantAllStills", False)),
            "still_ids": _still_ids,
            "sheet_ids": _sheet_ids,
            "want_all_clips": bool(_tp.get("wantAllClips", False)),
            "clip_ids": _clip_ids,
            "director_ids": _dir_ids,
            "want_mix": bool(_tp.get("wantMix", False)),
            "want_render": bool(_tp.get("wantRender", False)),
            "want_upscale": bool(_tp.get("wantUpscale", False)),
            "score_ids": _score_ids,
            # which take comes next for assets the studio already holds (the counters here die with the session)
            "redo": _tp.get("redo") if isinstance(_tp.get("redo"), dict) else {},
        },
    }

    if FRONTEND_CFG["active"]:
        _p = FRONTEND_CFG["plan"]
        _q_bits = []
        if _p["want_all_stills"]:
            _q_bits.append("vẽ tất cả tranh còn thiếu")
        elif _still_ids:
            _q_bits.append(f"vẽ {len(_still_ids)} tranh (`{', '.join(_still_ids[:8])}{'…' if len(_still_ids) > 8 else ''}`)")
        if _sheet_ids:
            _q_bits.append(f"bảng nhân vật (`{', '.join(_sheet_ids)}`)")
        if _p["want_all_clips"]:
            _q_bits.append("tạo tất cả clip còn thiếu")
        elif _clip_ids:
            _q_bits.append(f"tạo {len(_clip_ids)} clip (`{', '.join(_clip_ids[:8])}{'…' if len(_clip_ids) > 8 else ''}`)")
        if _dir_ids:
            _q_bits.append(f"viết lại kịch bản clip (`{', '.join(_dir_ids[:8])}`)")
        if _score_ids:
            _q_bits.append(f"soạn lại nhạc phần {', '.join(str(_x) for _x in _score_ids)}")
        if _p["want_mix"]:
            _q_bits.append("trộn âm thanh")
        if _p["want_upscale"]:
            _q_bits.append("tăng nét clip bằng model")
        if _p["want_render"]:
            _q_bits.append("dựng video cuối")
        _notes_n = sum(1 for v in _shot_notes.values() if (v or {}).get("note"))
        _summary = mo.md(
            (f"**Phim đóng sẵn trong file này** (nguồn `{FILM['source_id'] or '?'}`"
             + (f", kèm {len(_pkg_stills)} tranh đã duyệt" if _pkg_stills else "") + "). "
             if FILM["packaged"] else "")
            + f"**Đã nạp gói từ Frontend:** `{FRONTEND_CFG['code']}` — *{FRONTEND_CFG['title']}* "
            f"(xuất lúc `{FRONTEND_CFG['exported_at'][:19] or '?'}`).\n\n"
            f"- Kịch bản: **{len(LINES)} câu** (khác bản mặc định: {_edited_lines} câu, {_edited_shots} lời tả cảnh"
            + (f", {_notes_n} ghi chú đạo diễn" if _notes_n else "") + ").\n"
            f"- Cấu hình đã tự điền: giọng `{_st.get('voice', 'kokoro')}`, video `{_st.get('video', 'pika768')}`, "
            f"dựng `{_st.get('staging', 'shot')}`, đạo diễn AI `{'bật' if FRONTEND_CFG['defaults']['director'] else 'tắt'}`, "
            f"nhạc `{_st.get('music', 'music3')}`.\n"
            f"- Hàng đợi cần chạy: " + (", ".join(_q_bits) if _q_bits else "_trống (sẽ chỉ đồng bộ cấu hình & kịch bản; có thể bấm chạy thử từng bước bên dưới)_") + "."
        )
    else:
        _summary = mo.md("_Chưa nạp gói frontend — đang dùng kịch bản và cấu hình mặc định trong notebook._")

    mo.vstack([
        mo.md("## 0b. Cầu nối Frontend (tùy chọn)"),
        frontend_file,
        mo.md(f"**Lỗi:** {_fe_err}") if _fe_err else mo.md(""),
        _summary,
        clear_fe_btn if FRONTEND_CFG["active"] else mo.md(""),
    ])
    return (CHARACTERS, DISSOLVE, FILM, FRONTEND_CFG, LEXICON, LINES, NEGATIVE, SECTION_NAMES, SOURCES, STYLE,
            SUBTITLE, TITLE, TITLE_AFTER_LINE, VIDEO_STYLE, VIDEO_TITLE, VOICE, VOICE_LANG)


@app.cell
def _(FRONTEND_CFG, fe_run_btn, mo):
    # ---------------------------------------------------------------- 0c. one-click trigger for frontend queue
    if FRONTEND_CFG["active"]:
        _fe_out = mo.vstack([
            mo.md("Bấm nút bên dưới để chạy lần lượt đúng các mục trong hàng đợi từ Frontend: tạo giọng đọc nếu chưa "
                  "có, vẽ các tranh cần, tạo các clip đã xếp hàng, rồi soạn nhạc, trộn âm thanh, tăng nét và dựng "
                  "bản 1080p nếu hàng đợi có các bước đó. Phiên mới mà phim đã có kết quả cũ: bấm nút ở ô **0e** trước."),
            fe_run_btn,
        ])
    else:
        _fe_out = mo.md("")
    _fe_out
    return


@app.cell
def _():
    # ---------------------------------------------------------------- settings
    import os
    from pathlib import Path

    WORK = Path(os.environ.get("AVP_FULL_WORK", Path.cwd() / "avp_full")).resolve()
    HF_CACHE = WORK / "hf_cache"
    CACHE = WORK / "cache"                 # tts sentences
    STILLS = WORK / "stills"
    UPLOAD = WORK / "stills_upload"        # put <shot id>.png here to use your own start frame
    CLIPS = WORK / "clips"
    AUDIO = WORK / "audio"
    MUSIC_UPLOAD = WORK / "music_upload"   # optional: your own music (see step 6)
    OUT = WORK / "out"
    for _p in (WORK, HF_CACHE, CACHE, STILLS, UPLOAD, CLIPS, AUDIO, MUSIC_UPLOAD, OUT):
        _p.mkdir(parents=True, exist_ok=True)
    os.environ["USE_HUB_KERNELS"] = "NO"
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

    MODELS = {   # pinned revisions
        "kokoro": ("hexgrad/Kokoro-82M", "f3ff3571791e39611d31c381e3a41a3af07b4987"),
        # optional expressive narrator (Apache-2.0, 48 kHz, voice design + per-line style): see step 1
        "voxcpm": ("openbmb/VoxCPM2", "7936080b41163874f38610f46f438e2c0757f9fd"),
        "zimage": ("Tongyi-MAI/Z-Image-Turbo", "f332072aa78be7aecdf3ee76d5c247082da564a6"),
        "wan5b": ("Wan-AI/Wan2.2-TI2V-5B-Diffusers", "b8fff7315c768468a5333511427288870b2e9635"),
        # 4-step, CFG-free distilled I2V/T2V transformer of the same model (Self-Forcing DMD, quanhaol).
        # LICENCE: CC BY-NC-SA 4.0 = research/testing only, NOT for a monetised upload.
        "wan5b_turbo": ("yetter-ai/Wan2.2-TI2V-5B-Turbo-Diffusers", "15f1944bf867c08e18dcf0a79e41a6176e590edc"),
        # MiniMax-H3 family (July 2026): the top open-weight image-to-video models on the Artificial Analysis
        # arena, video + synchronized audio, 1344x768, 24 fps, 5-15 s per clip. diffusers >= 0.43 modular pipelines.
        # Pika H3 Flex = H3 + a 6-step LoRA (no CFG); MiniMax-H3 = the 50-step base.
        "pika_h3": ("Pika-Labs/Pika-H3-Flex", "ca45d99f9b1d1859ffb9dc1cd6bfaaa994257f56"),
        "h3": ("MiniMaxAI/MiniMax-H3", "12253298adb81e36757eabebb81d2ba1c0cc70cc"),
        # the same Pika repo, used through its reference workflow (ref2va): transformer_ref + its own adapter
        "pika_ref": ("Pika-Labs/Pika-H3-Flex", "ca45d99f9b1d1859ffb9dc1cd6bfaaa994257f56"),
        # music: MiniMax Music 3 (MiniMax-Music3 Community License: commercial use allowed with conditions, the
        # name must be shown; about 29 GB of components, about 23 GB of VRAM, 44.1 kHz stereo, up to 360 s)
        "music3": ("MiniMaxAI/MiniMax-Music3", "1b525ccb685ae809f33027c51c351eeb5833cf72"),
        # optional model upscaling of the finished clips to 1080p (MIT; about 17.5 GB; step 7a)
        "k6sr": ("kandinskylab/Kandinsky-6.0-VSR-2.0-distilled2steps-Diffusers",
                 "8e0e442f31ddb946d5249da15f4d4ab1eff3bbb4"),
        # Wan2.2 I2V A14B (Apache-2.0): image-to-video with two 14B experts (high noise first, then low noise),
        # 1280x720, 81 frames at 16 fps. 126 GB on disk (fp32 files), about 57 GB of VRAM in bf16.
        "wan14": ("Wan-AI/Wan2.2-I2V-A14B-Diffusers", "596658fd9ca6b7b71d5057529bbf319ecbc61d74"),
        # lightx2v 4-step distillation LoRAs for it (Apache-2.0): 2 steps per expert, no CFG
        "wan14_lora": ("lightx2v/Wan2.2-Lightning", "18bccf8884ec0a078eed79785eb4ef13ea16ce1e"),
    }
    # models whose licence does not allow a normal monetised worldwide upload (checked again before publishing)
    NONCOMMERCIAL = {
        "wan5b_turbo": "CC BY-NC-SA 4.0 (phi thương mại)",
        "pika_h3": "MiniMax H3 Community Licence (không áp dụng ở Mỹ, EU, Anh, Hàn; cấm hiển thị ngoài vùng đó)",
        "h3": "MiniMax H3 Community Licence (không áp dụng ở Mỹ, EU, Anh, Hàn; cấm hiển thị ngoài vùng đó)",
        "pika_ref": "MiniMax H3 Community Licence (không áp dụng ở Mỹ, EU, Anh, Hàn; cấm hiển thị ngoài vùng đó)",
    }
    H3_MODELS = ("pika_h3", "pika_ref", "h3")
    # Longest multi-shot sequence per canvas tier (seconds). The 62 GB transformer and the 10 GB video VAE stay on
    # the GPU together, which leaves roughly 18 GB for the clip itself; Pika's hardware notes say a 15 s clip at
    # 768p did not fit an 80 GB card without offloading to 94 GB of RAM (this machine has 32). 8.5 s at 768p is an
    # estimate from those figures, not a measurement: step 5a shows the real peak VRAM, raise or lower it then.
    SEQ_MAX_S = {480: 14.2, 768: 8.5}
    WAN14_LORA_DIR = "Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1"
    MODEL_LABEL = {"wan5b": "Wan2.2", "wan5b_turbo": "Wan2.2 Turbo", "pika_h3": "Pika H3 Flex (MiniMax-H3)",
                   "wan14": "Wan2.2 I2V A14B with the lightx2v 4-step LoRA",
                   "pika_ref": "Pika H3 Flex with reference images (MiniMax-H3)", "h3": "MiniMax-H3"}

    # pictures
    STILL_W, STILL_H, STILL_STEPS = 1536, 864, 9
    # video model: Wan2.2-TI2V-5B, 1280x704, 24 fps, frame counts of the form 4k+1, at most 121 (5.04 s)
    CLIP_W, CLIP_H, CLIP_FPS, CLIP_MAX = 1280, 704, 24, 121
    FRAME_BUCKETS = (49, 73, 97, 121)
    GUIDANCE = 5.0
    # Speed settings: (denoising steps, First Block Cache threshold (0 = off), share of steps that use CFG).
    # First Block Cache skips the rest of the transformer on steps where the first block barely changed
    # (diffusers FirstBlockCacheConfig; Wan is supported and the pipeline keeps separate caches for the
    # conditional and unconditional passes). CFG doubles the work per step; after the given share of steps the
    # picture is laid out and the unconditional pass is dropped.
    # 4th value: which transformer weights. Turbo = 4 steps without CFG: about 20x fewer transformer passes than
    # 40 steps with CFG; quality on this painted style is not yet verified (compare with 5a).
    # 5th value: the canvas (width, height). Pika H3 Flex runs natively at 768p and 480p (its model card; 1080p
    # and up exist only in Pika's hosted API). The 480p draft has about 2.6x fewer tokens: use it to judge motion
    # and prompts quickly, then make the final clips at 768p.
    SPEED_MODES = {
        "H3 PIKA 6 bước, 768p: chất lượng hàng đầu, khoảng 1-1,5 phút/clip (mặc định)":
            (6, 0.0, 0.0, "pika_h3", (1344, 768)),
        "H3 PIKA NHÁP 480p: xem nhanh chuyển động và kịch bản trước khi làm bản 768p":
            (6, 0.0, 0.0, "pika_h3", (832, 480)),
        # Reference workflow (ref2va): the start frame and the character sheets of step 3b go in as reference
        # images, so a character keeps one face and costume across the shots of a sequence. There is no hard first
        # frame in this workflow: the clip opens "on the composition of Image 1" by prompt only. A reference costs
        # about 3.6k tokens at 480p and 14k at 768p (a 5 s 768p clip is 37k), hence one sheet only at 768p.
        "H3 PIKA THAM CHIẾU 480p: giữ nhân vật bằng bảng nhân vật, tới 2 nhân vật (thử nghiệm, tải thêm 69 GB)":
            (6, 0.0, 0.0, "pika_ref", (832, 480)),
        "H3 PIKA THAM CHIẾU 768p: giữ 1 nhân vật (thử nghiệm, sát giới hạn VRAM)":
            (6, 0.0, 0.0, "pika_ref", (1344, 768)),
        "H3 GỐC 50 bước, 768p: khoảng 6-9 phút/clip (cho cảnh quan trọng)": (50, 0.0, 0.0, "h3", (1344, 768)),
        "Wan TURBO 4 bước (cũ, để so sánh; giấy phép phi thương mại)": (4, 0.0, 0.0, "wan5b_turbo", (1280, 704)),
        "Wan cân bằng: 40 bước + cache + CFG 60% (cũ)": (40, 0.06, 0.6, "wan5b", (1280, 704)),
        "Wan nhanh: 30 bước + cache mạnh + CFG 50% (cũ)": (30, 0.10, 0.5, "wan5b", (1280, 704)),
        "Wan chất lượng gốc: 50 bước, không cache, CFG đủ (cũ, chậm nhất)": (50, 0.0, 1.0, "wan5b", (1280, 704)),
        # Wan2.2 I2V A14B + lightx2v 4-step LoRAs: 2 steps on the high-noise expert, 2 on the low-noise one, no CFG.
        # Both Apache-2.0. Made at 16 fps and brought to 24 fps afterwards. Speed and memory are unmeasured: 5a.
        "WAN 2.2 A14B 4 bước, 720p: tả thực, giấy phép Apache-2.0 (đăng kiếm tiền toàn cầu được)":
            (4, 0.0, 0.0, "wan14", (1280, 720)),
    }
    # final video
    VID_W, VID_H, FPS, CRF = 1920, 1080, 24, 17
    XFADE_S = 0.4                           # length of a dissolve
    # The sections that open with a dissolve: only those where the time or the place changes (dike at night -> the
    # court; the war -> the old manuscript; -> the river and its dikes; -> back to the dike). Every other change of
    # picture is a straight cut, also into "The race" and "The war", which follow on directly. In contemporary films
    # about 99% of transitions are cuts (Cutting et al. 2011, 160 films); here 4 of 95 are dissolves.
    BASE_DISSOLVE = (2, 5, 6, 7)

    # voice
    BASE_VOICE, BASE_VOICE_LANG = "bm_george", "b"
    SPEED = {"low": 0.88, "even": 0.95, "lift": 1.02, "punch": 0.92, "staccato": 0.90}
    GAIN_DB = {1: -1.5, 2: -1.0, 3: 0.0, 4: 0.5, 5: 1.0}      # intensity -> small level change before mixing
    LEAD_IN_S, TAIL_S, PUNCH_PRE_S = 2.6, 3.2, 0.25
    BASE_LEXICON = [("Thủy Tinh", "Twee Ting"), ("Sơn Tinh", "Sun Ting"), ("Mỵ Nương", "Mee Nung"),
               ("Tản Viên Sơn Thánh", "Tahn Vee-en Sun Tine"), ("Tản Viên", "Tahn Vee-en"), ("Hùng", "Hoong"),
               ("Phong Châu", "Fong Chow"), ("Lĩnh Nam chích quái", "Ling Nahm chick kwai"), ("Trần", "Chun"),
               ("Ba Vì", "Bah Vee"), ("1108", "eleven oh eight"), ("1248", "twelve forty-eight")]

    BASE_TITLE = "Sơn Tinh and Thủy Tinh"
    BASE_SUBTITLE = "The God Who Lost a Bride"
    BASE_VIDEO_TITLE = "Sơn Tinh and Thủy Tinh: The God Who Lost a Bride (Vietnamese Legend)"
    # {video} and {voice} are filled in at render time with the models that were really used
    AI_DISCLOSURE = ("The illustrations (Z-Image-Turbo), their animation and scene sound ({video}) and the narration "
                     "voice ({voice}) were generated with AI tools. {music} The script is an AI-assisted retelling of "
                     "a Vietnamese legend.")
    BASE_SOURCES = ["Lĩnh Nam chích quái (medieval collection of Vietnamese tales)",
               "Đại Việt sử ký toàn thư (Vietnamese chronicle; dike-building entries for 1108 and 1248)"]

    BASE_STYLE = ("Traditional ink-wash and gouache illustration, muted earth palette with indigo accents and small "
             "vermilion accents on cloth and ornaments only, fine brush linework, flat layered perspective, soft paper "
             "grain. Full-bleed composition: the painting fills the whole frame from edge to edge. Mountains and storm "
             "skies are slate-blue, indigo and forest-green. Roofs are brown thatch. Hand-painted and stylized, not "
             "photorealistic. The picture contains no text, no letters, no calligraphy, no seal stamps, no signature, "
             "no watermark, no border, no frame and no modern objects.")
    BASE_VIDEO_STYLE = ("The whole frame stays a hand-painted traditional ink-wash and gouache illustration with visible "
                   "brush texture and flat layered colour; slow gentle camera; smooth, natural, continuous motion; "
                   "faces, hands and animals keep their shape.")
    # The Wan model card's default negative prompt contains "style, works, paintings", which would push the video
    # away from a painted look, so it is not used.
    BASE_NEGATIVE = ("static frozen image, morphing, warping, melting shapes, distorted face, deformed hands, extra fingers, "
                "extra limbs, flickering, sudden cuts, text, subtitles, letters, watermark, logo, photorealistic, "
                "live-action footage, 3D render, CGI, glossy, oversaturated, overexposed, blurry, low quality, "
                "jpeg artifacts")
    return (AI_DISCLOSURE, AUDIO, CACHE, CLIPS, CLIP_FPS, CLIP_H, CLIP_MAX, CLIP_W, CRF, FPS, FRAME_BUCKETS,
            GAIN_DB, GUIDANCE, H3_MODELS, HF_CACHE, LEAD_IN_S, BASE_LEXICON, MODELS, MODEL_LABEL, MUSIC_UPLOAD, BASE_NEGATIVE, SEQ_MAX_S,
            NONCOMMERCIAL, OUT, BASE_DISSOLVE, WAN14_LORA_DIR,
            PUNCH_PRE_S, BASE_SOURCES, SPEED, SPEED_MODES, STILLS, STILL_H, STILL_STEPS, STILL_W, BASE_STYLE, BASE_SUBTITLE, TAIL_S, BASE_TITLE, UPLOAD, VID_H,
            VID_W, BASE_VIDEO_STYLE, BASE_VIDEO_TITLE, BASE_VOICE, BASE_VOICE_LANG, WORK, XFADE_S, os)


@app.cell
def _():
    # ---------------------------------------------------------------- the script (v2), one entry per spoken line
    # Each line: section, text, voice (speed), pause after (s), intensity 1-5, shots, sound effects.
    # shots = None: the picture of the previous line stays (a held shot).
    # shots = list of (phrase where the cut happens or None, picture, motion). picture "@L01" reuses that start frame.
    ST = ("the mountain spirit (a tall, calm young man with a square jaw, long black hair tied in a topknot under a "
          "headdress of tall brown feathers, bare-chested with tanned skin, a wrapped waist cloth in ochre and earth "
          "brown, a moss-green shoulder cloth, bronze arm rings, bare feet)")
    TT = ("the water spirit (a lean, restless young man with long loose black hair that flows like water, "
          "bare-chested with pale skin, a wrapped waist cloth in indigo and blue-green with a wave-pattern hem, a "
          "headband of white egret feathers, bronze arm rings, sharp eyes)")
    KING = ("the Hùng king (an elderly ruler with a thin white beard, bare-chested, wearing a large crown of tall white "
            "feathers, a simple dark-red cloth wrapped around his waist and bronze arm rings, sitting cross-legged on a "
            "low wooden platform covered with a woven mat, not a throne)")
    PR = ("the princess, shown strictly as a flat dark shadow silhouette, never in detail: a fully clothed young woman "
          "in a long high-collared wrapped dress that covers her shoulders and arms, hair pinned up with a feather")
    PPL = ("Costume of the Lạc Việt of Bronze Age northern Vietnam: bare chest, loincloth or simple wrapped cloth, tall "
           "feathered headdress, bronze arm rings. No Chinese imperial dress, no dragon robes, no crowns, no scholar "
           "hats, no wide-sleeved silk robes")
    BLD = "every building is a timber stilt house with a curved saddle-shaped brown thatched roof"
    WATER = ("the water is painted as broad soft washes of brown and grey with low rounded swells and fine spray, no "
             "curled wave crests, no foam claws")
    DRUM = ("a Đông Sơn bronze drum: a wide, squat, waisted bronze kettle drum standing directly on the ground with no "
            "legs, its flat top engraved with a many-pointed star in rings of flying birds")
    LAMP = "a small open clay oil-lamp dish with one flame"
    BOOK = ("a hand-stitched book of thin brown paper with soft paper covers, its pages showing only faint grey brush "
            "marks")

    RAIN_NIGHT = (f"Night over the wide Red River delta in heavy rain, a broad river swollen with brown water under a dark "
                  f"indigo sky, the dim shapes of stilt houses along a long earthen dike, rain streaking across the "
                  f"whole frame, {WATER}")
    DIKE_DRUM = (f"At night on top of an earthen dike in the rain, a few villagers beating {DRUM} with wooden mallets, "
                 f"lit by one flaming torch, their faces half in shadow. {PPL}")
    TT_BACK = (f"{TT} seen from behind, standing at the edge of a rising river in heavy slanting rain, looking toward a "
               f"distant mountain with three peaks half hidden in cloud, {WATER}")
    TANVIEN = ("Mount Tản Viên, a tall mountain with three peaks rising above a sea of cloud, forested slopes in "
               "slate-blue and forest-green, first light behind it")
    ELEPHANT = ("A great grey elephant standing in profile in a grassy clearing, its mouth bristling with nine long "
                "curved ivory tusks fanning outward, forest behind")
    TRAYS = ("Rows of round woven bamboo trays piled with white sticky rice beside stacks of square green rice cakes "
             "wrapped in leaves, laid out on woven mats")
    EARTH_UP = (f"The land rising: forested hills and slabs of rock lifting upward out of brown flood water, soil and "
                f"stones pouring from their edges, {WATER}")
    VILLAGERS = (f"Villagers on a muddy slope in the rain weaving tall bamboo fences and beating {DRUM}, the mountain "
                 f"behind them. {PPL}")

    def L(sec, text, voice, pause, inten, shots, sfx=()):
        return {"sec": sec, "text": text, "voice": voice, "pause": pause, "int": inten, "shots": shots,
                "sfx": tuple(sfx)}

    BASE_LINES = [
        # 1. cold open
        L(1, "Picture the Red River delta in the seventh month of the lunar year.", "low", 0.6, 2,
          [(None, RAIN_NIGHT, "Rain falls steadily across the frame, the brown river flows and swells slowly, the "
                              "clouds drift, faint ripples spread on the water.")], ["drums_distant", "thunder_distant"]),
        L(1, "The rain has been falling for days.", "low", 0.5, 2,
          [(None, "Close view of heavy rain pouring off the edge of a brown thatched roof, water streaming in strings "
                  "from the thatch into a puddle below",
            "Rain streams off the thatch in strings, drops splash into the puddle, the thatch drips.")]),
        L(1, "The river is the colour of rust, and it is still rising.", "low", 0.9, 3,
          [(None, f"Rust-brown flood water pressing high against the slope of a long earthen dike at dusk, swirling "
                  f"eddies, a line of wooden stakes half under water, {WATER}",
            "The brown water rises slowly up the dike slope, eddies swirl, the stakes sink deeper.")]),
        L(1, "On the dike, in the dark, people are beating drums.", "even", 0.5, 3,
          [(None, DIKE_DRUM, "The villagers swing their mallets and strike the drum, the torch flame flickers and leans "
                             "in the wind, rain falls through the torchlight.")], ["bronze_drum"]),
        L(1, "Not to call anyone.", "punch", 0.3, 3, None),
        L(1, "To warn someone.", "punch", 1.0, 4,
          [(None, f"Low close view of the flat star-patterned top of {DRUM}, struck by a wooden mallet at night, rain "
                  f"drops on the bronze, torchlight",
            "The mallet strikes the drum face, the bronze shivers, rain drops jump off the surface, the torchlight "
            "flickers.")], ["bronze_drum"]),
        L(1, "Every child in Vietnam knows who is coming up that river.", "lift", 0.4, 4,
          [(None, f"Dark flood water stretching away into a rainy night, the huge faint shape of a man made of rain and "
                  f"mist rising far away over the river, barely visible, {WATER}",
            "The misty shape slowly gathers and grows in the rain, the dark water flows toward the viewer.")]),
        L(1, "His name is Thủy Tinh, lord of the waters.", "even", 0.7, 4,
          [(None, f"{TT}, standing on a rock in the middle of a river with both arms raised to the sky, black clouds "
                  f"spiralling above him, lightning inside the clouds, the river rising around the rock, {WATER}. {PPL}",
            "Storm clouds spiral slowly above him, lightning flickers inside the clouds, the wind whips his long hair "
            "and waist cloth, the river swells around the rock, rain falls.")], ["thunder_close"]),
        L(1, "He has not come for the rice, or the houses.", "low", 0.4, 3,
          [(None, f"Flooded rice fields at dawn, only the tips of green rice showing above brown water, half-drowned "
                  f"stilt houses in the distance, {BLD}, {WATER}",
            "Brown water flows slowly over the fields, the rice tips sway, rain dimples the surface.")]),
        L(1, "He has come back for a bride he lost in the age of the Hùng kings.", "low", 1.0, 4,
          [(None, "An empty wooden palace gate with a thatched roof and a timber palisade at grey dawn, mist on the "
                  "ground, the open gate leading to an empty path",
            "Mist drifts slowly through the open gate, a few leaves blow across the path, the light grows faintly.")]),
        L(1, "This is the story of how he lost her,", "even", 0.4, 3,
          [(None, f"{PR}, behind a woven bamboo screen, warm amber light from {LAMP} glowing behind her",
            "The lamp light flickers softly behind the screen, the silhouette slowly turns her head away.")]),
        L(1, "why he keeps coming back,", "even", 0.4, 3,
          [(None, TT_BACK, "Rain sweeps across, his hair and waist cloth move in the wind, the river creeps up around "
                           "his feet.")]),
        L(1, "and why, every single year, the people on that dike choose the mountain.", "low", 3.6, 4,
          [(None, TANVIEN, "Clouds roll slowly around the three peaks, light grows on the slopes, mist drifts.")],
          ["swell_title"]),
        # 2. the test
        L(2, "The story begins at Phong Châu, at the court of the eighteenth Hùng king.", "even", 0.5, 2,
          [(None, f"Wide morning view of a royal hall of the ancient Văn Lang kingdom: a large timber stilt house with "
                  f"a tall curved saddle-shaped brown thatched roof, two of {DRUM} beside the steps, attendants with "
                  f"feathered headdresses, hills and rice fields behind. {PPL}",
            "Morning mist drifts past the hall, the attendants' feathers move in the breeze, smoke rises from a "
            "cooking fire, birds cross the sky.")]),
        L(2, "He had a daughter named Mỵ Nương, and he wanted a husband worthy of her.", "even", 0.8, 2,
          [(None, f"{PR}, behind a woven bamboo screen in a quiet timber room, warm amber light from {LAMP} behind "
                  f"her, a clay pot with an orchid in the foreground",
            "The lamp light flickers, the silhouette lowers her head gently, the orchid leaves stir.")]),
        L(2, "Then, on the same day, two strangers walked into his hall.", "lift", 0.9, 3,
          [(None, "Two tall bare-chested figures with feathered headdresses seen backlit in the wide doorway of a "
                  "timber hall, bright morning light behind them, the inside of the hall dim, their long shadows on "
                  "the wooden floor, one in earth-brown cloth and one in blue-green cloth",
            "The two figures step slowly forward into the hall, their long shadows stretch across the floor, dust "
            "floats in the light.")], ["swell_short"]),
        L(2, "The first came from the mountains: Sơn Tinh, spirit of Mount Tản Viên.", "even", 0.5, 3,
          [(None, f"{ST}, standing on a rocky ledge, a forested mountain with three peaks rising above the mist "
                  f"behind him, full figure seen from a middle distance. {PPL}",
            "His feathered headdress and shoulder cloth move in the wind, clouds drift behind the peaks, he slowly "
            "lifts his chin.")]),
        L(2, "He raised his hand to the east, and sandbanks rose out of the river.", "lift", 0.3, 4,
          [(None, f"Long curved sandbanks rising out of a wide river, golden-brown sand lifting through the water, "
                  f"water pouring off them, birds scattering into the sky, {WATER}",
            "The sandbanks rise up out of the river, water pours off their sides, the birds scatter.")],
          ["rumble"]),
        L(2, "He raised it to the west, and hills climbed out of the plain.", "lift", 0.8, 4,
          [(None, "Green hills climbing up out of a flat plain in layered terraces, the earth cracking and lifting, "
                  "trees tilting, a tiny figure with one raised arm standing on a hilltop",
            "The hills swell upward out of the plain, soil and small stones slide down their sides, the trees sway.")]),
        L(2, "The second came from the sea: Thủy Tinh.", "even", 0.4, 3,
          [(None, f"{TT}, rising from a grey sea in mist and spray, swells around his waist, wide sea behind, {WATER}",
            "Spray and mist swirl around him, the sea swells, his hair streams like water as he rises.")]),
        L(2, "He called the wind, and the wind came.", "lift", 0.2, 4,
          [(None, "A grove of tall bamboo bending hard in a violent wind under a grey sky, leaves torn off and flying",
            "The bamboo bends and whips in the wind, leaves fly across the frame.")], ["wind_rain"]),
        L(2, "He called the rain, and the sky opened.", "lift", 1.0, 4,
          [(None, "Sheets of rain sweeping across a wide river valley from a black sky, hills fading behind curtains "
                  "of rain",
            "Curtains of rain sweep across the valley, the black clouds churn, the river surface hisses.")],
          ["thunder_rain"]),
        L(2, "Two gods. One princess.", "punch", 0.8, 3,
          [(None, f"{KING}, alone and small in a dim timber hall, looking down, {DRUM} beside him",
            "A lamp flame flickers, the king slowly lowers his head, shadows shift on the walls.")]),
        L(2, "And a king who could not afford to offend either of them.", "low", 0.9, 3,
          [(None, f"Close view of the face of {KING}, lit by {LAMP}, worried eyes, one hand on his beard",
            "The lamp flickers, his eyes move from side to side, he slowly strokes his beard.")]),
        L(2, "So he did what kings do. He set a test.", "even", 0.8, 3,
          [(None, f"{KING}, raising one open hand as he speaks, attendants kneeling before him in the timber hall. {PPL}",
            "The king raises his hand slowly, the attendants bow their heads, the lamp light flickers.")]),
        L(2, "Bring me, he said, a hundred trays of sticky rice and a hundred square rice cakes,", "even", 0.3, 3,
          [(None, TRAYS, "Steam rises gently from the sticky rice, the camera drifts slowly along the rows.")]),
        L(2, "an elephant with nine tusks,", "even", 0.2, 4,
          [(None, ELEPHANT, "The elephant swings its trunk and flaps its ears, the grass sways, it shifts its weight.")]),
        L(2, "a rooster with nine spurs,", "even", 0.2, 4,
          [(None, "A proud rooster standing on a rock, red comb, dark green and copper feathers, its strong yellow legs "
                  "clearly visible with several sharp spurs on each leg",
            "The rooster turns its head and ruffles its feathers, the tail feathers sway in the wind.")]),
        L(2, "and a horse with a nine-tufted crimson mane.", "even", 0.6, 4,
          [(None, "Head, neck and chest of a pale grey horse in three-quarter view on a grassy hill, its long mane "
                  "divided into nine separate crimson-red tufts, the lower body hidden by tall grass",
            "The crimson tufts of the mane lift in the wind, the horse tosses its head, the grass ripples.")]),
        L(2, "Whoever brings them first, at dawn, takes my daughter home.", "low", 1.3, 4,
          [(None, "A closed wooden palace gate at first grey light, mist on the path, two torches burning low on either "
                  "side",
            "Mist drifts across the path, the torch flames flicker and burn low, the sky slowly brightens.")]),
        # 3. the race
        L(3, "Now look closely at that list.", "low", 0.6, 3,
          [(None, "Close view of " + TRAYS[0].lower() + TRAYS[1:] + ", warm light",
            "The camera pushes in slowly over the trays, a little steam rises.")], ["swell_low"]),
        L(3, "Sticky rice. Rice cakes. Elephants. Roosters. Horses.", "staccato", 0.5, 3,
          [(None, "Close view of a woven tray heaped with white sticky rice, steam rising", "Steam curls up slowly."),
           ("Rice cakes", "Close view of stacked square rice cakes wrapped in green leaves and tied with bamboo strings",
            "The camera drifts slowly past the cakes."),
           ("Elephants", "@L27", "The elephant lifts its trunk."),
           ("Roosters", "@L28", "The rooster flaps its wings once."),
           ("Horses", "@L29", "The crimson mane lifts in the wind.")]),
        L(3, "Every single thing on it comes from the land.", "even", 0.5, 3,
          [(None, "Green rice fields and rolling hills under a warm sky, a water buffalo far away, terraces climbing "
                  "the hills",
            "Wind ripples across the rice, clouds drift slowly, the buffalo walks.")]),
        L(3, "Nothing comes from the water.", "punch", 1.1, 4,
          [(None, f"An empty grey sea under a pale sky, nothing on it, {WATER}",
            "Slow swells roll across the empty sea, a thin mist drifts.")]),
        L(3, "Whether the king meant it or not, the race was decided before it began.", "low", 1.0, 3, None),
        L(3, "Sơn Tinh was at the gate before first light, with everything on the list,", "lift", 0.3, 3,
          [(None, f"A procession at a wooden palace gate in the dark before dawn, torches, a great elephant, a horse "
                  f"with a crimson mane, men carrying trays on their heads, {ST} at the front. {PPL}",
            "The procession moves slowly forward through the gate, the torch flames flicker, the elephant sways.")],
          ["drums_distant"]),
        L(3, "and by sunrise, Mỵ Nương was on the road to Tản Viên.", "even", 0.9, 3,
          [(None, "A tiny procession on a long dirt road winding through rice fields toward a distant mountain with "
                  "three peaks at sunrise, golden mist",
            "The small procession moves along the road, the sun rises, mist lifts from the fields.")]),
        L(3, "Thủy Tinh came later that morning.", "even", 0.5, 3,
          [(None, f"{TT}, striding toward a wooden palace gate in the morning, rain and mist following behind him, "
                  f"servants carrying baskets of pearls and fish. {PPL}",
            "He strides forward, mist trails behind him, the servants follow.")]),
        L(3, "He found the wedding over, and the road empty.", "low", 1.1, 4,
          [(None, "An empty dirt road through rice fields toward distant mountains, river mist, a few flower petals "
                  "in the dust",
            "Mist drifts slowly over the empty road, a few petals blow across it.")]),
        L(3, "If Thủy Tinh felt cheated, the story gives him reason.", "low", 0.8, 4,
          [(None, f"{TT}, seen from behind, standing before a closed wooden palace gate, fists clenched, the sky "
                  f"darkening",
            "His hair lifts in a rising wind, dark clouds gather overhead.")]),
        L(3, "And a god who feels cheated does not send a letter.", "punch", 0.5, 4,
          [(None, "A sky darkening fast over the river delta, black clouds boiling up over the fields",
            "Black clouds boil and spread across the sky, the light fades.")], ["thunder_distant"]),
        L(3, "He calls the sea.", "punch", 1.2, 5,
          [(None, f"A towering wall of black cloud and grey sea rolling in toward the land, {WATER}",
            "The wall of cloud and water surges toward the land, lightning flashes inside it.")], ["thunder_close"]),
        # 4. the war
        L(4, "The rain came first.", "lift", 0.3, 4,
          [(None, f"Heavy rain hammering down on the brown thatched roofs of a village, {BLD}",
            "Rain hammers the roofs, water pours from the eaves.")], ["rain_burst"]),
        L(4, "Then the wind, tearing the thatch from the roofs.", "lift", 0.3, 5,
          [(None, f"Violent wind tearing bundles of thatch from the roofs of stilt houses, thatch flying, {BLD}",
            "Thatch tears free and flies through the air, the houses shake, bamboo whips.")], ["wind_rain"]),
        L(4, "Then the rivers left their beds and came across the fields like an army.", "lift", 0.4, 5,
          [(None, f"Flood water bursting over a riverbank and rushing across flat rice fields, rank after rank of low "
                  f"brown swells advancing like an army, {WATER}, bamboo bending, a thatched stilt house in their path",
            "The brown flood surges forward across the rice fields in rolling ranks, spray lifts in the wind, the "
            "bamboo bends, the water reaches the stilts of the house.")], ["flood_surge"]),
        L(4, "The water took the rice. Then the houses. Then the lower hills.", "staccato", 0.4, 5,
          [(None, f"Rice fields vanishing under fast brown water, {WATER}", "The water sweeps over the rice."),
           ("Then the houses", f"Stilt houses half under brown flood water, {BLD}, {WATER}",
            "The water climbs the stilts, a house leans."),
           ("Then the lower hills", f"Low hills turned into islands in a brown flood, {WATER}",
            "The water rises around the hills.")]),
        L(4, "And then it began to climb Tản Viên itself.", "even", 0.9, 5,
          [(None, f"Flood water climbing the forested flank of a great mountain, trees half under water, {WATER}",
            "The water rises up the slope, the trees sway, the current swirls.")], ["flood_surge"]),
        L(4, "Sơn Tinh did not run, and he did not go down to fight.", "low", 0.5, 4,
          [(None, f"{ST}, standing calm on the summit of a mountain in a storm, looking down at the flood, rain "
                  f"around him. {PPL}",
            "Wind tugs at his shoulder cloth and feathers, rain falls, he stands still.")]),
        L(4, "He lifted the mountain.", "punch", 0.8, 5,
          [(None, f"{ST}, standing on the summit of a mountain with both hands lifting upward, the rock and forest "
                  f"of the mountain visibly rising under his feet in layered slabs, flood water far below. {PPL}",
            "The mountain slowly rises in layered slabs beneath him, dust and small stones fall from the rock, his "
            "shoulder cloth and feathers move in the wind; he stays calm and steady.")], ["rumble"]),
        L(4, "As the water rose, the hills rose higher.", "lift", 0.3, 5,
          [(None, EARTH_UP, "The hills push upward, water pours off the rising slabs.")]),
        L(4, "He tore up ridges and threw them into its path.", "lift", 0.9, 5,
          [(None, f"Great ridges of rock and earth hurled through a stormy sky and crashing into brown flood water, "
                  f"huge splashes, {WATER}",
            "The rocks tumble through the air and crash into the water, spray bursts upward.")], ["thunder_close"]),
        L(4, "And here, one medieval telling adds something the school version leaves out.", "low", 0.7, 3,
          [(None, f"A village of stilt houses at the foot of a great mountain in grey rain, {BLD}",
            "Rain falls softly, smoke drifts from a roof, mist moves along the mountain.")]),
        L(4, "The people at the foot of the mountain did not hide.", "even", 0.4, 4,
          [(None, f"Villagers standing together on a slope in the rain, holding bamboo poles and wooden mallets, "
                  f"determined faces. {PPL}",
            "Rain falls, the villagers step forward together, their feathers move in the wind.")]),
        L(4, "They wove bamboo into fences to hold back the current.", "lift", 0.3, 4,
          [(None, "Close view of hands weaving split bamboo strips into a tall fence at the edge of brown flood water",
            "The hands weave the bamboo strips quickly, water laps at the fence.")]),
        L(4, "They beat drums and pounded their rice pestles, raising a din against the water.", "lift", 0.7, 5,
          [(None, f"Villagers striking {DRUM} with mallets in the rain. {PPL}",
            "The mallets strike the drum again and again, rain bounces off the bronze."),
           ("pounded", f"Villagers pounding long wooden rice pestles into wooden mortars in the rain. {PPL}",
            "The pestles rise and fall in rhythm, rain splashes.")], ["bronze_drum"]),
        L(4, "They fought for the mountain.", "punch", 1.0, 5,
          [(None, f"Wide view: tiny villagers on a slope below, the mountain towering above them, a storm overhead, "
                  f"brown flood water below, {WATER}",
            "The storm churns above, rain sweeps across, the water heaves below.")], ["drums_distant"]),
        L(4, "The war went on for months.", "low", 0.7, 3,
          [(None, f"Grey rainy days over flooded fields, a lone thatched hut, endless rain, {WATER}",
            "Rain falls steadily, clouds drift, the light dims and brightens.")]),
        L(4, "Until, slowly, the water lost its strength and slid back down the valleys toward the sea.", "low", 0.6, 2,
          [(None, f"Brown flood water receding down a valley toward a distant sea, wet mud and fields reappearing, "
                  f"{WATER}",
            "The water slowly slides back down the valley, wet fields appear, the sky lightens.")], ["water_recede"]),
        L(4, "Thủy Tinh went with it.", "low", 0.7, 2,
          [(None, f"{TT}, seen from a distance over the receding water, turning away and fading into mist",
            "He slowly dissolves into the drifting mist, the water flows away.")]),
        L(4, "But he did not give up. He only left.", "punch", 1.4, 4, None),
        # 5. the older story
        L(5, "Here is the strange part.", "even", 0.6, 3,
          [(None, f"A rolled paper scroll tied with a cord and {BOOK} lying on a low wooden desk beside {LAMP}, dark "
                  f"room",
            "The lamp flame flickers, shadows move slowly over the desk.")], ["swell_low"]),
        L(5, "That nine-tusked elephant, the one every Vietnamese child can picture,", "even", 0.3, 3,
          [(None, "@L27", "The camera pushes in slowly on the elephant, its ears move.")]),
        L(5, "is not in Lĩnh Nam chích quái, the collection of tales where this story was written down in medieval "
             "Vietnam.", "even", 0.6, 3,
          [(None, f"A scholar of medieval Vietnam in a plain dark-brown wrapped garment writing with a brush at a low "
                  f"wooden desk by the light of {LAMP}, stacks of {BOOK}, night",
            "The brush moves over the paper, the lamp flame flickers, his shadow moves on the wall.")]),
        L(5, "In that telling, the king asks only for betrothal gifts, and promises his daughter to whoever brings "
             "them first.", "even", 0.6, 2,
          [(None, f"{KING}, holding out one open hand, simple gifts of folded cloth and woven baskets on the mat "
                  f"beside him",
            "He slowly opens his hand, the lamp light flickers.")]),
        L(5, "Somewhere between that old text and the version told today, the gifts became impossible.", "low", 1.0,
          3, [(None, "@L27", "Mist slowly drifts in front of the elephant until it is half hidden.")]),
        L(5, "But the old text keeps a detail that is easy to miss.", "low", 0.5, 3,
          [(None, f"{BOOK}, lying open on a low wooden desk beside {LAMP}",
            "The lamp flame flickers, a page lifts slightly in a draught.")]),
        L(5, "It gives the war a season:", "even", 0.3, 3,
          [(None, "Tall late-summer monsoon clouds building over green rice fields",
            "The clouds build and drift, the rice sways.")]),
        L(5, "the seventh or eighth month of the lunar year, when, it says, wind and flood still damage the crops of "
             "the people below the mountain.", "low", 0.8, 4,
          [(None, f"Drowned rice fields under brown water below a mountain, bent rice stalks, {WATER}",
            "Water flows over the bent rice, wind ripples the surface.")]),
        L(5, "Still.", "punch", 0.8, 4,
          [(None, f"Close view of rain drops falling into still brown flood water, rings spreading, {WATER}",
            "Rain drops fall and rings spread slowly across the water.")]),
        L(5, "The men who wrote that line were not describing a magical past.", "low", 0.4, 4,
          [(None, f"Close view of a brush resting across {BOOK} beside {LAMP}",
            "The flame flickers, its light moves on the paper.")]),
        L(5, "They were describing their own weather.", "low", 1.3, 4,
          [(None, f"Rain sweeping over the wide river delta, villages and dikes under a grey sky, {BLD}",
            "Rain sweeps across the delta, clouds roll slowly.")], ["rain_burst"]),
        # 6. what it means
        L(6, "The Red River gathers its water from the mountains of southern China and northern Vietnam,", "even",
          0.3, 2,
          [(None, "Range after range of misty mountains, clouds lying in the valleys, rivers in the folds",
            "Clouds drift slowly through the valleys.")], ["swell_low"]),
        L(6, "and in late summer, the monsoon pours into it all at once.", "even", 0.6, 3,
          [(None, "Dark monsoon rain fronts pouring over mountain ridges, streams turning white",
            "The rain fronts sweep over the ridges, the streams swell.")], ["rain_burst"]),
        L(6, "For as long as people have farmed the delta, they have lived beside a river that can rise higher than "
             "their fields.", "even", 0.8, 3,
          [(None, "A brown river held high between earthen banks, its water above the level of the rice fields beside "
                  "it, small farmers working in the fields below",
            "The river flows high between its banks, the farmers bend and work, clouds drift.")]),
        L(6, "Their answer was earth.", "punch", 0.9, 3,
          [(None, f"Villagers carrying baskets of soil on shoulder poles, building up a long earthen dike. {PPL}",
            "The villagers walk up the dike and tip out their baskets, soil slides down.")]),
        L(6, "The chronicles record a great dike raised beside the capital in the year 1108.", "even", 0.4, 2,
          [(None, "A great earthen dike beside an old town of timber buildings, workers on top of it, a wide river "
                  "beside it",
            "Workers move along the top of the dike, the river flows past.")]),
        L(6, "In 1248, the Trần court ordered dikes built along the river all the way to the sea.", "even", 0.9, 2,
          [(None, "A long earthen dike running beside a wide river all the way to the horizon and the sea",
            "The camera glides slowly along the dike, clouds drift, the river flows.")]),
        L(6, "Now read the legend again.", "low", 0.7, 3,
          [(None, "@L48", "He stands calm on the summit, the wind moves his feathers, clouds drift slowly.")]),
        L(6, "A spirit who beats the flood by raising the land.", "low", 0.5, 4,
          [(None, "@L50", "The land rises slowly, water pours from its edges.")]),
        L(6, "People weaving bamboo and beating drums beside him.", "low", 0.7, 4,
          [(None, VILLAGERS, "The villagers weave and strike the drum, rain falls.")]),
        L(6, "That is not only a myth.", "punch", 0.6, 4,
          [(None, f"Close view of the engraved star and flying birds on the top of {DRUM}, wet with rain",
            "Rain drops land and run across the bronze.")]),
        L(6, "That is a dike.", "punch", 1.5, 5,
          [(None, f"A massive earthen dike holding back a brown flood: the water high on one side, dry rice fields and "
                  f"stilt houses safe on the other, {WATER}",
            "The flood presses against the dike, the fields behind it stay calm, clouds drift.")], ["swell_short"]),
        L(6, "Sơn Tinh is still honoured as Tản Viên Sơn Thánh, one of the Four Immortals of Vietnamese folk belief,",
          "even", 0.3, 2,
          [(None, "An old timber temple roof among tall trees in mist on a mountain slope, a thin line of incense smoke, "
                  "no statues",
            "Mist drifts through the trees, the incense smoke curls upward.")]),
        L(6, "and his temples still stand on the slopes of Mount Ba Vì, west of Hanoi.", "even", 0.9, 2,
          [(None, "Mount Ba Vì with its peaks above the clouds, forested slopes, seen from the green plain below",
            "Clouds move slowly around the peaks.")]),
        L(6, "And Thủy Tinh?", "punch", 0.8, 3,
          [(None, "Dark calm water at dusk, a faint reflection of the sky, very still",
            "Slow ripples spread across the dark water.")]),
        L(6, "The story never destroys him.", "low", 0.6, 3,
          [(None, f"{TT}, a small figure standing far away on calm water in evening mist",
            "Mist drifts around him, the water moves gently.")]),
        L(6, "The water is not evil. It is only patient.", "low", 1.6, 4, None),
        # 7. closing
        L(7, "So in the seventh month, when the Red River turns the colour of rust,", "low", 0.4, 3,
          [(None, "@L01", "Rain falls, the brown river swells slowly in the dark.")], ["swell_low"]),
        L(7, "there are two ways to explain what is coming up the valley.", "low", 0.6, 3,
          [(None, "A long valley seen from above with a brown river winding through it under heavy clouds",
            "Clouds roll slowly along the valley, the river glints.")]),
        L(7, "One is rainfall, measured in millimetres, far upstream.", "even", 0.6, 2,
          [(None, "Rain falling on distant blue mountains far upstream, a thin silver river below",
            "Rain drifts across the mountains.")]),
        L(7, "The other is a rejected suitor, coming back for his bride.", "low", 1.0, 4,
          [(None, "@L12", "Rain sweeps across, his hair moves, the water rises around his feet.")], ["thunder_distant"]),
        L(7, "And if you stand on the dike on a night like that, it is not hard to hear the drums.", "low", 0.8, 4,
          [(None, "@L04", "The mallets strike the drum, the torch flickers in the rain.")], ["drums_distant"]),
        L(7, "The mountain is waiting.", "low", 3.0, 5,
          [(None, "Mount Tản Viên, a tall mountain with three peaks standing calm above a storm, lightning flickering "
                  "in the clouds far below, the summit clear",
            "Lightning flickers in the clouds below, mist drifts around the calm peaks.")], ["swell_title"]),
    ]
    BASE_SECTION_NAMES = {1: "Cold open", 2: "The test", 3: "The race", 4: "The war", 5: "The older story",
                          6: "What it means", 7: "Back to the dike"}
    BASE_TITLE_AFTER_LINE = 13      # the title card sits on the long pause after line 13
    # recurring characters with a face: id -> (name used in prompts, the fixed description used in every picture).
    # Each gets a character sheet (step 3b) that the reference video mode uses as identity evidence.
    BASE_CHARACTERS = {"sontinh": ("Son Tinh, the mountain spirit", ST), "thuytinh": ("Thuy Tinh, the water spirit", TT),
                       "king": ("the Hung king", KING)}
    return BASE_CHARACTERS, BASE_LINES, BASE_SECTION_NAMES, BASE_TITLE_AFTER_LINE


@app.cell
def _(FILM, LINES):
    # ---------------------------------------------------------------- the same lines in Vietnamese (subtitles only)
    # One entry per narration line, in the same order. AI-written translation, not reviewed by an editor: read it
    # once before publishing. Used for the second subtitle track (final_sontinh_v2.vi.srt), never spoken.
    _BASE_VI = [
        "Hãy hình dung châu thổ sông Hồng vào tháng bảy âm lịch.",
        "Mưa đã rơi suốt nhiều ngày.",
        "Nước sông đỏ màu gỉ sắt, và vẫn đang dâng.",
        "Trên đê, trong bóng tối, người ta đang đánh trống.",
        "Không phải để gọi ai.",
        "Mà để báo động.",
        "Đứa trẻ Việt Nam nào cũng biết ai đang ngược dòng sông ấy.",
        "Tên ông là Thủy Tinh, chúa tể của nước.",
        "Ông không đến vì lúa, cũng không vì nhà cửa.",
        "Ông trở lại vì người vợ đã để mất từ thời các vua Hùng.",
        "Đây là câu chuyện ông đã mất nàng thế nào,",
        "vì sao ông cứ trở lại,",
        "và vì sao, năm nào cũng vậy, những người trên con đê ấy lại chọn ngọn núi.",
        "Chuyện bắt đầu ở Phong Châu, nơi triều đình của vua Hùng thứ mười tám.",
        "Vua có một người con gái tên là Mỵ Nương, và muốn tìm cho nàng một người chồng xứng đáng.",
        "Rồi, trong cùng một ngày, hai người lạ bước vào điện.",
        "Người thứ nhất đến từ núi: Sơn Tinh, thần núi Tản Viên.",
        "Chàng giơ tay về phía đông, bãi cát nổi lên giữa sông.",
        "Chàng giơ tay về phía tây, đồi mọc lên giữa đồng bằng.",
        "Người thứ hai đến từ biển: Thủy Tinh.",
        "Chàng gọi gió, gió đến.",
        "Chàng hô mưa, trời mở ra.",
        "Hai vị thần. Một nàng công chúa.",
        "Và một ông vua không dám làm mất lòng ai trong hai người.",
        "Nên vua làm điều các ông vua vẫn làm. Vua ra một thử thách.",
        "Hãy mang đến đây, vua nói, một trăm ván cơm nếp và một trăm nệp bánh chưng,",
        "voi chín ngà,",
        "gà chín cựa,",
        "và ngựa chín hồng mao.",
        "Ai mang đến trước, lúc rạng đông, sẽ được rước con gái ta về.",
        "Giờ hãy nhìn kỹ danh sách ấy.",
        "Cơm nếp. Bánh chưng. Voi. Gà. Ngựa.",
        "Mọi thứ trong đó đều đến từ đất.",
        "Không có gì đến từ nước.",
        "Dù vua có chủ ý hay không, cuộc đua đã ngã ngũ trước khi bắt đầu.",
        "Sơn Tinh có mặt ở cổng trước lúc trời sáng, mang đủ mọi thứ trong danh sách,",
        "và khi mặt trời lên, Mỵ Nương đã trên đường về Tản Viên.",
        "Thủy Tinh đến muộn hơn trong buổi sáng ấy.",
        "Chàng thấy đám cưới đã xong, và con đường vắng tanh.",
        "Nếu Thủy Tinh thấy mình bị xử ép, câu chuyện cho chàng lý do để nghĩ vậy.",
        "Và một vị thần thấy mình bị xử ép thì không gửi thư.",
        "Chàng gọi biển.",
        "Mưa đến trước.",
        "Rồi gió, giật tung mái tranh khỏi nhà.",
        "Rồi các dòng sông rời lòng sông, tràn qua đồng ruộng như một đạo quân.",
        "Nước cuốn lúa. Rồi nhà. Rồi những ngọn đồi thấp.",
        "Và rồi nước bắt đầu leo lên chính núi Tản Viên.",
        "Sơn Tinh không chạy, cũng không xuống núi giao chiến.",
        "Chàng nâng núi lên.",
        "Nước dâng bao nhiêu, đồi núi cao bấy nhiêu.",
        "Chàng bốc từng dãy đồi, ném chặn đường nước.",
        "Và ở đây, một bản kể thời trung đại thêm một điều mà bản trong sách giáo khoa bỏ qua.",
        "Người dân dưới chân núi đã không trốn.",
        "Họ đan tre thành rào để chặn dòng nước.",
        "Họ đánh trống, gõ chày giã gạo, làm huyên náo để chống lại nước.",
        "Họ đã chiến đấu cho ngọn núi.",
        "Cuộc chiến kéo dài nhiều tháng.",
        "Cho đến khi, từ từ, nước kiệt sức và rút dần theo các thung lũng về phía biển.",
        "Thủy Tinh rút theo.",
        "Nhưng chàng không bỏ cuộc. Chàng chỉ rời đi.",
        "Đây mới là điều lạ.",
        "Con voi chín ngà ấy, con voi mà đứa trẻ Việt Nam nào cũng hình dung được,",
        "lại không có trong Lĩnh Nam chích quái, tập truyện đã chép lại câu chuyện này ở nước Việt thời trung đại.",
        "Trong bản ấy, vua chỉ đòi sính lễ, và hứa gả con gái cho ai mang đến trước.",
        "Đâu đó giữa văn bản cổ ấy và bản kể ngày nay, sính lễ đã trở thành thứ không thể có.",
        "Nhưng văn bản cổ giữ lại một chi tiết rất dễ bỏ sót.",
        "Nó cho cuộc chiến một mùa:",
        "tháng bảy, tháng tám âm lịch, khi mà, theo lời sách, gió và lũ vẫn còn làm hại mùa màng của dân dưới "
        "chân núi.",
        "Vẫn còn.",
        "Những người viết dòng ấy không tả một quá khứ thần kỳ.",
        "Họ tả thời tiết của chính mình.",
        "Sông Hồng gom nước từ núi non miền nam Trung Quốc và miền bắc Việt Nam,",
        "và cuối mùa hè, gió mùa trút tất cả xuống cùng một lúc.",
        "Từ khi con người cày cấy ở châu thổ, họ đã sống cạnh một dòng sông có thể dâng cao hơn ruộng của mình.",
        "Câu trả lời của họ là đất.",
        "Sử cũ chép về một con đê lớn đắp bên kinh thành vào năm 1108.",
        "Năm 1248, triều Trần ra lệnh đắp đê dọc sông cho tới tận biển.",
        "Giờ hãy đọc lại truyền thuyết.",
        "Một vị thần thắng lũ bằng cách nâng đất lên.",
        "Người dân đan tre và đánh trống bên cạnh thần.",
        "Đó không chỉ là thần thoại.",
        "Đó là một con đê.",
        "Sơn Tinh đến nay vẫn được thờ là Tản Viên Sơn Thánh, một trong Tứ Bất Tử của tín ngưỡng dân gian Việt Nam,",
        "và đền thờ ngài vẫn còn trên sườn núi Ba Vì, phía tây Hà Nội.",
        "Còn Thủy Tinh?",
        "Câu chuyện không bao giờ tiêu diệt ông.",
        "Nước không ác. Nước chỉ kiên nhẫn.",
        "Vậy nên vào tháng bảy, khi sông Hồng ngả màu gỉ sắt,",
        "có hai cách để giải thích điều đang ngược lên thung lũng.",
        "Một là lượng mưa, đo bằng mi-li-mét, ở tận thượng nguồn.",
        "Hai là một kẻ cầu hôn bị từ chối, trở lại tìm cô dâu của mình.",
        "Và nếu bạn đứng trên đê vào một đêm như thế, chẳng khó để nghe thấy tiếng trống.",
        "Ngọn núi đang đợi.",
    ]
    if isinstance(FILM["lines_vi"], list) and len(FILM["lines_vi"]) == len(LINES):
        LINES_VI = [str(_x) for _x in FILM["lines_vi"]]            # the package brings its own translation
    elif not FILM["is_base"]:
        LINES_VI = [ln["text"] for ln in LINES]                    # another film without a translation: no second language
    elif len(LINES) == len(_BASE_VI):
        LINES_VI = _BASE_VI
    else:
        LINES_VI = [_BASE_VI[i] if i < len(_BASE_VI) else LINES[i]["text"] for i in range(len(LINES))]
    return (LINES_VI,)


@app.cell
def _(WORK, mo):
    # ---------------------------------------------------------------- helpers
    import hashlib
    import json
    import platform
    import resource
    import shutil
    import subprocess
    import sys
    import time
    import traceback

    def sh(cmd):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return (r.stdout + r.stderr).strip()
        except Exception as e:
            return f"({type(e).__name__}: {e})"

    def cgroup_memory():
        for lim, cur in (("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory.current"),
                         ("/sys/fs/cgroup/memory/memory.limit_in_bytes", "/sys/fs/cgroup/memory/memory.usage_in_bytes")):
            try:
                raw = open(lim).read().strip()
                used = int(open(cur).read().strip()) / 2**30
                if raw == "max" or int(raw) > 2**50:
                    return f"không giới hạn ở cgroup (đang dùng {used:.1f} GiB)"
                return f"{int(raw) / 2**30:.1f} GiB (đang dùng {used:.1f} GiB)"
            except Exception:
                continue
        return "không đọc được"

    def free_gb(path=WORK):
        try:
            return shutil.disk_usage(path).free / 1e9
        except Exception:
            return None

    def ram_peak_gib():
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20

    def gpu_line():
        return sh(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu,temperature.gpu",
                   "--format=csv,noheader"]) or "nvidia-smi returned nothing"

    def key_of(*parts):
        return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]

    EVENT_HOOKS = []          # cell 0d listens here to keep status.json current

    def log_event(**rec):
        rec["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        with open(WORK / "run_log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        for _hook in list(EVENT_HOOKS):
            try:
                _hook(rec)
            except Exception:
                pass

    def read_json(path, default):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default

    def error_report(stage):
        vers = []
        for m in ("torch", "diffusers", "transformers", "accelerate", "peft", "kokoro", "voxcpm", "marimo"):
            try:
                vers.append(f"{m}={__import__('importlib.metadata').metadata.version(m)}")
            except Exception:
                vers.append(f"{m}=?")
        text = (f"COPY THIS BACK\nstage: {stage}\npython: {sys.version.split()[0]} on {platform.platform()}\n"
                f"gpu: {gpu_line()}\ncgroup memory: {cgroup_memory()}\nram peak: {ram_peak_gib():.1f} GiB\n"
                f"df: {sh(['df', '-h', str(WORK)])}\n{' '.join(vers)}\n\n{traceback.format_exc()[-6000:]}")
        (WORK / "last_error.txt").write_text(text, encoding="utf-8")
        for _hook in list(EVENT_HOOKS):
            try:
                _hook({"stage": stage, "error": traceback.format_exc()[-1500:], "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})
            except Exception:
                pass
        return mo.md(f"### Lỗi ở bước `{stage}` - chép nguyên khối dưới đây gửi lại\n\n```text\n{text}\n```")

    return (EVENT_HOOKS, cgroup_memory, error_report, free_gb, gpu_line, json, key_of, log_event, ram_peak_gib,
            read_json, sh,
            shutil, subprocess, sys, time)


@app.cell
def _(EVENT_HOOKS, FILM, WORK, drive_btn, gpu_line, json, mo, os, time):
    # ---------------------------------------------------------------- 0d. sync out: progress and result packages
    # This notebook WRITES its progress (status.json) and its result packages to storage the operator owns. It
    # never reads commands from anywhere: every step still starts from a button on this page. The only thing it
    # reads back from that storage is MEDIA (step 0e: its own earlier packages and the studio's library pack), and
    # only when the operator presses that step's button.
    # Where to write is set once in the molab Secrets panel (.env):
    #   AVP_SYNC=gdrive:AVP_sync          a folder in the operator's own Google Drive. Its key goes in a second
    #                                     secret, AVP_GDRIVE (one line made on the laptop by tools/drive_login.py:
    #                                     the operator's own OAuth client and refresh token, scope drive.file, so the
    #                                     notebook sees only the files it created itself)
    #   AVP_SYNC=hf:<user>/<dataset>      a private Hugging Face dataset (needs HF_TOKEN with write access)
    #   AVP_SYNC=dir:/some/path           a plain folder (used by the tests)
    # Without it nothing leaves the notebook and the package is downloaded by hand in step 8.
    # NOT YET RUN ON MOLAB with a real Drive: the client below was tested only against a local stand-in server.
    # (Without AVP_GDRIVE the older sign-in button of gdrive-fsspec is still offered; that one was never run either.)
    import builtins as _bi
    import queue as _queue
    import shutil as _shutil
    import threading as _threading
    import uuid as _uuid
    from pathlib import Path as _SPath

    SYNC_TARGET = os.environ.get("AVP_SYNC", "").strip()
    _kind, _, _where = SYNC_TARGET.partition(":")
    _where = _where.strip().strip("/") if _kind != "dir" else _where.strip()
    _reg = _bi.__dict__.setdefault("_avp_sync_registry", {})     # survives re-runs of this cell: one worker thread only
    _reg.setdefault("q", _queue.Queue())
    _reg.setdefault("log", [])
    _code = FILM["code"]

    _sess_file = WORK / "session.json"
    try:
        SESSION = json.loads(_sess_file.read_text(encoding="utf-8"))
        assert SESSION["id"]
    except Exception:
        SESSION = {"id": time.strftime("%Y%m%d-%H%M") + "-" + _uuid.uuid4().hex[:4], "startedAt": time.time()}
        _sess_file.write_text(json.dumps(SESSION), encoding="utf-8")

    class _Drive:
        """Google Drive v3 over plain HTTPS with a refresh token (secret AVP_GDRIVE). Files go up in resumable
        chunks of 32 MiB, so a 1 GB film survives a dropped connection; a file of the same name is replaced."""
        API = "https://www.googleapis.com/drive/v3"
        UP = "https://www.googleapis.com/upload/drive/v3"
        TOKEN = "https://oauth2.googleapis.com/token"
        FOLDER = "application/vnd.google-apps.folder"

        def __init__(self, cred, base=None):
            import requests as _rq
            self.rq, self.cred, self.tok, self.exp = _rq.Session(), cred, None, 0.0
            self.ids, self.lock = {"": "root"}, _threading.RLock()
            if base:                                    # tests: a local stand-in for the three Google hosts
                self.API, self.UP, self.TOKEN = base + "/drive/v3", base + "/upload/drive/v3", base + "/token"

        def _h(self):
            if not self.tok or time.time() > self.exp - 60:
                r = self.rq.post(self.TOKEN, data={"client_id": self.cred["client_id"],
                                                   "client_secret": self.cred["client_secret"],
                                                   "refresh_token": self.cred["refresh_token"],
                                                   "grant_type": "refresh_token"}, timeout=60)
                if r.status_code != 200:
                    raise RuntimeError(f"Google từ chối khóa AVP_GDRIVE ({r.status_code}): {r.text[:200]}. "
                                       "Chạy lại tools/drive_login.py trên máy và dán khóa mới vào Secrets.")
                j = r.json()
                self.tok, self.exp = j["access_token"], time.time() + float(j.get("expires_in", 3600))
            return {"Authorization": f"Bearer {self.tok}"}

        def _call(self, method, url, **kw):
            for k in range(6):
                try:
                    r = self.rq.request(method, url, headers={**self._h(), **kw.pop("headers", {})}, timeout=300,
                                        **kw)
                except Exception:
                    if k == 5:
                        raise
                    time.sleep(2 ** k)
                    continue
                if r.status_code in (429, 500, 502, 503, 504) and k < 5:
                    time.sleep(2 ** k)
                    continue
                if r.status_code == 401 and k < 5:
                    self.tok = None
                    continue
                if r.status_code >= 400:
                    raise RuntimeError(f"Drive {method} {r.status_code}: {r.text[:300]}")
                return r

        def _find(self, name, parent, folder=None):
            q = [f"name = '{name}'", f"'{parent}' in parents", "trashed = false"]
            if folder is not None:
                q.append(f"mimeType {'=' if folder else '!='} '{self.FOLDER}'")
            r = self._call("GET", f"{self.API}/files", params={"q": " and ".join(q), "spaces": "drive",
                                                               "fields": "files(id,name,size)", "pageSize": 10})
            got = r.json().get("files", [])
            return got[0]["id"] if got else None

        def folder(self, path, create=True):
            path = path.strip("/")
            with self.lock:
                if path in self.ids:
                    return self.ids[path]
                parent_path, _, name = path.rpartition("/")
                parent = self.folder(parent_path, create)
                if parent is None:
                    return None
                fid = self._find(name, parent, folder=True)
                if fid is None and create:
                    fid = self._call("POST", f"{self.API}/files", params={"fields": "id"},
                                     json={"name": name, "mimeType": self.FOLDER, "parents": [parent]}).json()["id"]
                if fid:
                    self.ids[path] = fid
                return fid

        def put(self, path, data):
            parent_path, _, name = path.strip("/").rpartition("/")
            parent = self.folder(parent_path)
            is_bytes = isinstance(data, (bytes, bytearray))
            total = len(data) if is_bytes else _SPath(data).stat().st_size
            old = self._find(name, parent, folder=False)
            if old:
                r = self._call("PATCH", f"{self.UP}/files/{old}", params={"uploadType": "resumable"}, json={})
            else:
                r = self._call("POST", f"{self.UP}/files", params={"uploadType": "resumable"},
                               json={"name": name, "parents": [parent]})
            url, pos, step = r.headers["Location"], 0, 32 * 1024 * 1024
            fh = None if is_bytes else open(data, "rb")
            try:
                while True:
                    if fh:
                        fh.seek(pos)
                        chunk = fh.read(step)
                    else:
                        chunk = bytes(data[pos:pos + step])
                    end = pos + len(chunk) - 1
                    rng = f"bytes {pos}-{end}/{total}" if chunk else f"bytes */{total}"
                    try:
                        r = self.rq.put(url, data=chunk, headers={**self._h(), "Content-Range": rng}, timeout=600)
                    except Exception:
                        r = None
                    if r is not None and r.status_code in (200, 201):
                        return r.json().get("id")
                    if r is not None and r.status_code == 308:
                        have = r.headers.get("Range")
                        pos = int(have.rsplit("-", 1)[1]) + 1 if have else 0
                        continue
                    if r is not None and r.status_code not in (500, 502, 503, 504):
                        raise RuntimeError(f"Drive upload {r.status_code}: {r.text[:300]}")
                    # ask the server how much it really has, then go on from there
                    q = self.rq.put(url, headers={**self._h(), "Content-Range": f"bytes */{total}"}, timeout=120)
                    if q.status_code in (200, 201):
                        return q.json().get("id")
                    have = q.headers.get("Range")
                    new_pos = int(have.rsplit("-", 1)[1]) + 1 if have else 0
                    if new_pos <= pos and r is None:
                        time.sleep(5)
                    pos = new_pos
            finally:
                if fh:
                    fh.close()

        def ls(self, path):
            fid = self.folder(path, create=False)
            if fid is None:
                return []
            out, token = [], None
            while True:
                params = {"q": f"'{fid}' in parents and trashed = false and mimeType != '{self.FOLDER}'",
                          "fields": "nextPageToken,files(id,name,size)", "pageSize": 1000, "spaces": "drive"}
                if token:
                    params["pageToken"] = token
                j = self._call("GET", f"{self.API}/files", params=params).json()
                out += [(f["name"], int(f.get("size") or 0)) for f in j.get("files", [])]
                token = j.get("nextPageToken")
                if not token:
                    return out

        def get(self, path, dst):
            parent_path, _, name = path.strip("/").rpartition("/")
            parent = self.folder(parent_path, create=False)
            fid = parent and self._find(name, parent, folder=False)
            if not fid:
                raise FileNotFoundError(path)
            r = self._call("GET", f"{self.API}/files/{fid}", params={"alt": "media"}, stream=True)
            tmp = _SPath(str(dst) + ".part")
            with open(tmp, "wb") as f:
                for b in r.iter_content(8 * 1024 * 1024):
                    f.write(b)
            os.replace(tmp, dst)

    _gcred = os.environ.get("AVP_GDRIVE", "").strip()
    if _kind == "gdrive" and _gcred and not isinstance(_reg.get("fs"), _Drive):
        try:
            _reg["fs"] = _Drive(json.loads(_gcred), base=os.environ.get("AVP_GDRIVE_BASE") or None)
        except Exception as _exc:
            _reg["drive_err"] = f"{type(_exc).__name__}: {str(_exc)[:200]}"

    def _put(rel, data):
        """Write one file to the sync target. data: bytes, or the path of a file on disk."""
        is_bytes = isinstance(data, (bytes, bytearray))
        if _kind == "dir":
            dst = _SPath(_where) / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmp = dst.with_name(dst.name + ".part")
            if is_bytes:
                tmp.write_bytes(data)
            else:
                _shutil.copyfile(data, tmp)
            os.replace(tmp, dst)
        elif _kind == "hf":
            from huggingface_hub import HfApi
            api = HfApi()
            if not _reg.get("hf_repo") == _where:
                api.create_repo(_where, repo_type="dataset", private=True, exist_ok=True)
                _reg["hf_repo"] = _where
            api.upload_file(path_or_fileobj=bytes(data) if is_bytes else str(data), path_in_repo=rel, repo_id=_where,
                            repo_type="dataset", commit_message=f"{_code}: {rel.split('/')[-1]}")
        elif _kind == "gdrive":
            fs = _reg.get("fs")
            if fs is None:
                raise RuntimeError("chưa có khóa Google Drive (secret AVP_GDRIVE) hay đăng nhập trong phiên này")
            path = f"{_where}/{rel}"
            if isinstance(fs, _Drive):
                fs.put(path, data)
                return
            parent = path.rsplit("/", 1)[0]
            if parent not in _reg.setdefault("dirs", set()):
                fs.makedirs(parent, exist_ok=True)
                _reg["dirs"].add(parent)
            if is_bytes:
                with fs.open(path, "wb") as f:
                    f.write(data)
            else:
                fs.put(str(data), path)
        else:
            raise RuntimeError(f"AVP_SYNC không hợp lệ: {SYNC_TARGET!r}")

    def _note(state, label):
        _reg["log"].append({"at": time.time(), "state": state, "what": label})
        del _reg["log"][:-30]

    def _worker():
        while True:
            fn, rel, data, label = _reg["q"].get()
            # a result package is tried up to 6 times over about 10 minutes before it is reported as failed: a short
            # network hiccup must not leave a hole in what reaches the sync target (status updates are not retried)
            tries = 1 if label == "status" else 6
            for k in range(tries):
                try:
                    fn(rel, data)
                    if label != "status":
                        _note("ok", label)
                    _reg["status_fail"] = 0
                    break
                except Exception as exc:
                    if k + 1 < tries:
                        time.sleep(20 * (k + 1))
                        continue
                    if label != "status" or _reg.get("status_fail", 0) % 15 == 0:
                        _note("error", f"{label}: {type(exc).__name__}: {str(exc)[:200]}")
                    _reg["status_fail"] = _reg.get("status_fail", 0) + 1

    def sync_pending():
        """How many files still wait to be sent (the page warns before the session is left)."""
        return _reg["q"].qsize()

    if not (_reg.get("thread") and _reg["thread"].is_alive()):
        _reg["thread"] = _threading.Thread(target=_worker, daemon=True, name="avp-sync-out")
        _reg["thread"].start()

    def sync_put(rel, data, label, wait=False):
        """Send a file out. Returns "" when there is no target, "sent"/"queued", or the error text."""
        if not SYNC_TARGET:
            return ""
        if not wait:
            _reg["q"].put((_put, rel, data, label))
            return "queued"
        try:
            _put(rel, data)
            _note("ok", label)
            return "sent"
        except Exception as exc:
            _note("error", f"{label}: {type(exc).__name__}: {str(exc)[:200]}")
            return f"{type(exc).__name__}: {str(exc)[:300]}"

    def sync_log():
        return list(_reg["log"])

    def sync_list(prefix):
        """[(path under the sync root, size)] of the files in one folder of the sync target, sorted by name."""
        if _kind == "dir":
            d = _SPath(_where) / prefix
            return sorted((f"{prefix}/{f.name}", f.stat().st_size) for f in (d.iterdir() if d.is_dir() else [])
                          if f.is_file() and not f.name.endswith(".part"))
        if _kind == "hf":
            from huggingface_hub import HfApi
            try:
                items = list(HfApi().list_repo_tree(_where, path_in_repo=prefix, repo_type="dataset"))
            except Exception as exc:
                if type(exc).__name__ in ("EntryNotFoundError", "RepositoryNotFoundError"):
                    return []
                raise
            return sorted((it.path, int(it.size or 0)) for it in items if getattr(it, "size", None) is not None)
        if _kind == "gdrive":
            fs = _reg.get("fs")
            if fs is None:
                raise RuntimeError("chưa có khóa Google Drive (secret AVP_GDRIVE) hay đăng nhập trong phiên này")
            root = f"{_where}/{prefix}"
            if isinstance(fs, _Drive):
                return sorted((f"{prefix}/{n}", sz) for n, sz in fs.ls(root))
            if not fs.exists(root):
                return []
            out = []
            for it in fs.ls(root, detail=True):
                if not isinstance(it, dict) or it.get("type") == "directory":
                    continue
                out.append((f"{prefix}/{str(it.get('name', '')).rstrip('/').split('/')[-1]}", int(it.get("size") or 0)))
            return sorted(out)
        return []

    def sync_get(rel, dst):
        """Copy one file from the sync target to `dst` on this machine's disk."""
        dst.parent.mkdir(parents=True, exist_ok=True)
        if _kind == "dir":
            _shutil.copyfile(_SPath(_where) / rel, dst)
        elif _kind == "hf":
            from huggingface_hub import hf_hub_download
            got = hf_hub_download(_where, rel, repo_type="dataset", local_dir=str(dst.parent / "_hf"))
            _shutil.move(got, dst)
        elif _kind == "gdrive":
            fs = _reg.get("fs")
            if fs is None:
                raise RuntimeError("chưa có khóa Google Drive (secret AVP_GDRIVE) hay đăng nhập trong phiên này")
            if isinstance(fs, _Drive):
                fs.get(f"{_where}/{rel}", dst)
                return
            fs.get(f"{_where}/{rel}", str(dst))
        else:
            raise RuntimeError("chưa đặt nơi đồng bộ (AVP_SYNC)")

    # ---- status.json: what is running, how far, how fast, what failed
    def _status():
        st = _reg.get("status")
        if st is None or st.get("session") != SESSION["id"] or st.get("film") != _code:
            st = {"schema": "avp.molab.status.v1", "film": _code, "title": FILM["title"], "source": FILM["source_id"],
                  "session": SESSION["id"], "startedAt": SESSION["startedAt"], "job": None, "stages": {},
                  "events": [], "errors": [], "packages": []}
            _reg["status"] = st
        return st

    def status_push(force=False, package=None, **fields):
        st = _status()
        st.update(fields)
        if package:
            st["packages"].append(package)
            del st["packages"][:-20]
        now = time.time()
        if now - _reg.get("gpu_at", 0) > 30:
            _reg["gpu_at"], _reg["gpu"] = now, gpu_line()
        st.update(updatedAt=now, gpu=_reg.get("gpu", ""), sync=_kind, syncLog=_reg["log"][-6:])
        data = json.dumps(st, ensure_ascii=False).encode("utf-8")
        (WORK / "status.json").write_bytes(data)
        gap = 300 if _kind == "hf" else 20            # a dataset commit per update: keep those rare
        if SYNC_TARGET and (force or now - _reg.get("pushed", 0) >= gap):
            _reg["pushed"] = now
            _reg["q"].put((_put, f"{_code}/status.json", data, "status"))

    def _on_event(rec):
        st = _status()
        stage = str(rec.get("stage") or "?")
        if rec.get("error"):
            st["errors"].append({"at": time.time(), "stage": stage, "text": str(rec["error"])[-1500:]})
            del st["errors"][:-10]
            status_push(force=True)
            return
        g = st["stages"].setdefault(stage, {"n": 0, "wall": 0.0, "frames": 0, "last": None, "lastWall": None, "vram": 0.0})
        g["n"] += 1
        wall = rec.get("wall_s")
        if isinstance(wall, (int, float)):
            g["wall"] = round(g["wall"] + wall, 1)
            g["lastWall"] = wall
        g["frames"] += int(rec.get("frames") or 0)
        g["last"] = rec.get("shot")
        g["vram"] = max(g["vram"], float(rec.get("peak_vram_gib") or 0))
        mode = rec.get("mode")
        if isinstance(mode, (list, tuple)) and len(mode) > 3:
            g["model"] = str(mode[3])
        st["events"].append({k: rec[k] for k in ("ts", "stage", "shot", "wall_s", "frames", "peak_vram_gib", "gpu_util")
                             if rec.get(k) is not None})
        del st["events"][:-40]
        job = st.get("job")
        if job and not job.get("finished") and job["stage"] == stage:
            job["done"] = min(job["total"], job["done"] + 1)
            job["current"] = rec.get("shot")
            spent = time.time() - job["startedAt"]
            job["avgS"] = round(spent / job["done"], 1)
            job["etaS"] = round((job["total"] - job["done"]) * spent / job["done"])
        status_push()

    EVENT_HOOKS[:] = [_on_event]

    def status_begin(stage, total, label):
        _status()["job"] = {"stage": stage, "label": label, "total": int(total), "done": 0, "current": None,
                            "startedAt": time.time(), "finished": False, "ok": True, "avgS": None, "etaS": None}
        status_push(force=True)

    def status_end(note="", ok=True):
        job = _status().get("job")
        if job:
            job.update(finished=True, ok=bool(ok), note=note, endedAt=time.time(), etaS=0)
        status_push(force=True)

    _drive_msg = ""
    if _kind == "gdrive" and drive_btn.value and not isinstance(_reg.get("fs"), _Drive):
        try:
            from gdrive_fsspec import GoogleDriveFileSystem
            _reg["fs"] = GoogleDriveFileSystem(use_listings_cache=False, skip_instance_cache=True,
                                               auth_kwargs={"use_local_webserver": False})
            _reg["fs"].makedirs(f"{_where}/{_code}/results", exist_ok=True)
            _reg["dirs"] = {f"{_where}/{_code}/results", f"{_where}/{_code}"}
            _drive_msg = "Đã đăng nhập Google Drive."
        except Exception as _exc:
            _drive_msg = f"Chưa đăng nhập được Google Drive: `{type(_exc).__name__}: {str(_exc)[:300]}`"
    status_push(force=bool(SYNC_TARGET))

    _lines = ["## 0d. Ghi tiến trình và kết quả ra nơi đồng bộ (tùy chọn)"]
    if not SYNC_TARGET:
        _lines.append("_Chưa đặt nơi đồng bộ (biến `AVP_SYNC` trong bảng Secrets). Notebook vẫn chạy bình thường; "
                      "tiến trình chỉ hiện ở đây và gói kết quả tải bằng nút ở bước 8._")
    else:
        _lines.append(f"Nơi ghi: `{SYNC_TARGET}` · phim `{_code}` · phiên `{SESSION['id']}`. Notebook chỉ **ghi ra**: "
                      "`status.json` (tiến trình, tốc độ, lỗi) và các gói `results/*.zip`. Nó không đọc lệnh từ đâu cả; "
                      "bước 0e chỉ đọc lại tranh, clip, âm thanh đã làm khi bạn bấm nút của bước đó.")
        if _kind == "gdrive":
            if isinstance(_reg.get("fs"), _Drive):
                _lines.append("Google Drive: **dùng khóa `AVP_GDRIVE`**. Các phần kết quả tự lên Drive trong lúc chạy, "
                              f"vào thư mục `{_where}/{_code}/results`.")
            elif _reg.get("drive_err"):
                _lines.append(f"Google Drive: **khóa `AVP_GDRIVE` không đọc được** ({_reg['drive_err']}). Dán lại khóa.")
            else:
                _lines.append("Google Drive: " + ("**đã đăng nhập trong phiên này.**" if _reg.get("fs") is not None
                                                  else "**chưa có khóa:** thêm secret `AVP_GDRIVE` (xem hướng dẫn), "
                                                       "hoặc thử nút đăng nhập dưới đây (chưa từng chạy được)."))
        for _e in _reg["log"][-4:]:
            _lines.append(f"- {time.strftime('%H:%M:%S', time.localtime(_e['at']))} · "
                          f"{'đã ghi' if _e['state'] == 'ok' else 'LỖI'} · {_e['what']}")
    mo.vstack([mo.md("\n\n".join(_lines[:2]) + ("\n\n" + "\n".join(_lines[2:]) if len(_lines) > 2 else "")),
               drive_btn if _kind == "gdrive" and not isinstance(_reg.get("fs"), _Drive) else mo.md(""),
               mo.md(_drive_msg)])
    return (SESSION, SYNC_TARGET, status_begin, status_end, status_push, sync_get, sync_list, sync_log, sync_pending,
            sync_put)


@app.cell
def _(FFMPEG, FILM, FRONTEND_CFG, SESSION, SYNC_TARGET, UPLOAD, WORK, fe_run_btn, json, mo, read_json, restore_btn,
      subprocess, sync_get, sync_list, time):
    # ---------------------------------------------------------------- 0e. bring earlier results into this session
    # molab wipes its disk when a session ends. This step puts back what earlier sessions made (narration, start
    # frames, clips with their sound, music), so a new session makes only what is new and can still mix and render
    # the whole film. It reads MEDIA only, from two places:
    #   - the film's folder at the sync target: the studio's library pack (<CODE>/library/*.zip: the versions the
    #     operator chose, with the edits made on their machine) or, when there is none, this notebook's own earlier
    #     result packages (<CODE>/results/*.zip), oldest first so the newest version of each thing wins;
    #   - avp_full/library_in/*.zip: the same packs put there by hand through the Files panel.
    # It never reads a queue or a command: what runs is still decided by the buttons on this page.
    # NOT YET RUN ON MOLAB (the folder and unpacking logic is covered by tests/library_restore_test.py).
    import io as _lio
    import shutil as _lsh
    import zipfile as _lzf
    from pathlib import Path as _LPath

    from PIL import Image as _LImage

    LIB = WORK / "library"
    LIB_IN = WORK / "library_in"
    for _d in (LIB / "clips", LIB / "score", LIB_IN):
        _d.mkdir(parents=True, exist_ok=True)
    _STATE = LIB / "library.json"
    _MODEL_OF = {"pika768": "pika_h3", "pika480": "pika_h3", "pikaref480": "pika_ref", "pikaref768": "pika_ref",
                 "h3base": "h3", "wan5b": "wan5b", "wan14": "wan14"}

    def lib_state():
        st = read_json(_STATE, None)
        if not isinstance(st, dict):
            st = {}
        for _k, _v in (("version", 0), ("clips", {}), ("scores", {}), ("packs", []), ("narration", None)):
            st.setdefault(_k, _v)
        return st

    def lib_clip(uid):
        """(video file, its soundtrack or None, entry) of a clip brought back from an earlier session, or None."""
        e = lib_state()["clips"].get(uid)
        if not e or not (LIB / "clips" / e["video"]).exists():
            return None
        a = LIB / "clips" / e["audio"] if e.get("audio") else None
        return LIB / "clips" / e["video"], (a if a is not None and a.exists() else None), e

    def lib_score(sec):
        """The music cue of a section brought back from an earlier session, or None."""
        e = lib_state()["scores"].get(str(sec))
        f = LIB / "score" / e["file"] if e else None
        return f if f is not None and f.exists() else None

    def lib_forget_stills(ids):
        """Start frames that are about to be drawn again must not be shadowed by the copy brought back."""
        n = 0
        for i in ids:
            mark = UPLOAD / f"{i}.restored"
            if mark.exists():
                (UPLOAD / f"{i}.png").unlink(missing_ok=True)
                mark.unlink(missing_ok=True)
                n += 1
        return n

    def _to_wav(data, dst, channels):
        """Any audio bytes -> PCM wav at 48 kHz (what the mixer and soundfile read)."""
        tmp = dst.with_name(dst.name + ".src")
        tmp.write_bytes(data)
        try:
            r = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp), "-vn", "-ar",
                                "48000", "-ac", str(channels), "-c:a", "pcm_s16le" if channels == 1 else "pcm_s24le",
                                str(dst)], capture_output=True, text=True, timeout=900)
            if r.returncode != 0 or not dst.exists():
                raise RuntimeError(f"ffmpeg không đọc được âm thanh của {dst.name}: {r.stderr[-300:]}")
        finally:
            tmp.unlink(missing_ok=True)

    def _unpack(zpath, st, log):
        got = {"clips": 0, "stills": 0, "sheets": 0, "scores": 0, "narration": 0}
        plan = FRONTEND_CFG["plan"]
        again = set(plan["still_ids"]) | set((plan.get("redo") or {}).get("stills") or {})
        with _lzf.ZipFile(zpath) as z:
            names = set(z.namelist())
            try:
                mf = json.loads(z.read("manifest.json").decode("utf-8"))
            except Exception:
                log.append(f"- `{zpath.name}`: không có manifest.json, bỏ qua.")
                return got
            if str(mf.get("projectCode") or "").upper() != FILM["code"]:
                log.append(f"- `{zpath.name}`: là của phim `{mf.get('projectCode')}`, không phải `{FILM['code']}`; "
                           "bỏ qua.")
                return got
            loss = mf.get("lossless") or {}
            model = _MODEL_OF.get(str((mf.get("settings") or {}).get("video") or ""), "")
            # narration: the timing file and its sound must come from the same package
            n_audio = loss.get("narration") or mf.get("narrationAudio")
            if mf.get("narration") in names and n_audio in names:
                info = json.loads(z.read(mf["narration"]).decode("utf-8"))
                eng = str(info.get("engine") or "kokoro")
                tag = "" if eng == "kokoro" else "_" + eng
                jf, wav = WORK / f"narration{tag}.json", WORK / "audio" / f"narration{tag}.wav"
                here = read_json(jf, None)
                if here and not here.get("restored") and _LPath(str(here.get("wav", ""))).exists():
                    log.append(f"- `{zpath.name}`: phiên này đã tự tạo giọng đọc ({eng}); giữ bản của phiên này.")
                else:
                    wav.parent.mkdir(parents=True, exist_ok=True)
                    _to_wav(z.read(n_audio), wav, 1)
                    info.update(wav=str(wav), restored=zpath.name)
                    jf.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
                    if eng != "kokoro":
                        (WORK / "narration_take.json").write_text(json.dumps(int(info.get("take") or 0)),
                                                                  encoding="utf-8")
                    st["narration"] = {"engine": eng, "from": zpath.name, "total_s": info.get("total_s"),
                                       "lossless": bool(loss.get("narration"))}
                    got["narration"] = 1
            # start frames and character sheets go to stills_upload/, where step 3 takes them instead of drawing
            for kind, pref in (("stills", ""), ("sheets", "sheet_")):
                for key, relp in (mf.get(kind) or {}).items():
                    name = f"{pref}{key}"
                    dst, mark = UPLOAD / f"{name}.png", UPLOAD / f"{name}.restored"
                    if relp not in names or key in again or (UPLOAD / f"{name}.from_package").exists() \
                            or (dst.exists() and not mark.exists()):
                        continue        # queued to be drawn again, sent inside this source file, or put there by hand
                    _LImage.open(_lio.BytesIO(z.read(relp))).convert("RGB").save(dst, "PNG")
                    mark.write_text(zpath.name)
                    got[kind] += 1
            for uid, e in (mf.get("clips") or {}).items():
                relv = (e or {}).get("video")
                if relv not in names:
                    continue
                vname = f"{uid}{_LPath(relv).suffix.lower() or '.mp4'}"
                with z.open(relv) as _src, open(LIB / "clips" / vname, "wb") as _dst:
                    _lsh.copyfileobj(_src, _dst, 1 << 20)
                aname = None
                if e.get("audio") in names:
                    aname = f"{uid}.wav"
                    _to_wav(z.read(e["audio"]), LIB / "clips" / aname, 2)
                else:
                    (LIB / "clips" / f"{uid}.wav").unlink(missing_ok=True)
                st["clips"][uid] = {"video": vname, "audio": aname, "from": zpath.name, "at": time.time(),
                                    "model": str(e.get("model") or model), "edited": bool(e.get("edited"))}
                got["clips"] += 1
            scores = dict(mf.get("scores") or {})
            scores.update(loss.get("scores") or {})
            for sec, relp in scores.items():
                if relp in names:
                    _to_wav(z.read(relp), LIB / "score" / f"sec{sec}.wav", 2)
                    st["scores"][str(sec)] = {"file": f"sec{sec}.wav", "from": zpath.name}
                    got["scores"] += 1
            # what the AI director wrote for each clip, so it is not written again
            add = {k: v for k, v in (mf.get("h3Prompts") or {}).items() if isinstance(v, dict)}
            if add:
                cur = read_json(WORK / "h3_prompts.json", {})
                new = {k: v for k, v in add.items() if k not in cur}
                if new:
                    cur.update(new)
                    (WORK / "h3_prompts.json").write_text(json.dumps(cur, ensure_ascii=False, indent=1),
                                                          encoding="utf-8")
        return got

    def restore_library():
        """Unpack every pack not yet seen. Returns (state, lines for the page)."""
        st, log = lib_state(), []
        seen = {(x["name"], x["size"]) for x in st["packs"]}
        todo = []
        if SYNC_TARGET:
            try:
                packs = [x for x in sync_list(f"{FILM['code']}/library") if x[0].lower().endswith(".zip")][-1:]
                if packs:
                    log.append(f"- Nơi đồng bộ có gói thư viện của xưởng: dùng `{packs[0][0].split('/')[-1]}` "
                               "(các phiên bản người làm đã chọn).")
                else:
                    packs = [x for x in sync_list(f"{FILM['code']}/results")
                             if x[0].lower().endswith(".zip") and SESSION["id"] not in x[0]]
                    log.append(f"- Nơi đồng bộ chưa có gói thư viện: dùng {len(packs)} gói kết quả của các phiên trước "
                               "(bản mới nhất của mỗi thứ).")
                todo += [(relp.split("/")[-1], size, relp) for relp, size in packs]
            except Exception as exc:
                log.append(f"- **Không đọc được nơi đồng bộ `{SYNC_TARGET}`:** `{type(exc).__name__}: {str(exc)[:240]}`")
        todo += [(f.name, f.stat().st_size, f) for f in sorted(LIB_IN.glob("*.zip"))]
        if not todo:
            log.append("- Không thấy gói nào: chưa đặt nơi đồng bộ, hoặc nơi đó và `avp_full/library_in/` đều trống.")
        for name, size, src in todo:
            if (name, size) in seen:
                log.append(f"- `{name}`: đã lấy rồi.")
                continue
            zp = src
            try:
                if isinstance(src, str):
                    zp = WORK / "library_dl" / name
                    sync_get(src, zp)
                got = _unpack(zp, st, log)
            except Exception as exc:
                log.append(f"- **`{name}`: lỗi** `{type(exc).__name__}: {str(exc)[:240]}`")
                continue
            finally:
                if isinstance(src, str):
                    _LPath(zp).unlink(missing_ok=True)
            st["packs"].append({"name": name, "size": size, "at": time.time(), "got": got})
            seen.add((name, size))
            bits = [f"{got['clips']} clip", f"{got['stills']} tranh", f"{got['sheets']} bảng nhân vật",
                    f"{got['scores']} đoạn nhạc"] + (["giọng đọc"] if got["narration"] else [])
            log.append(f"- `{name}` ({size / 1e6:.0f} MB): " + ", ".join(bits) + ".")
        st["version"] = int(st.get("version", 0)) + 1
        _STATE.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        return st, log

    _log = []
    # with a sync target set, the green queue button (step 0c) also brings back what earlier sessions sent there, so
    # a session that molab cut off is continued instead of started again (media only; packs already taken are skipped)
    if restore_btn.value or (fe_run_btn.value and SYNC_TARGET):
        try:
            with mo.status.spinner(title="Đang lấy lại kết quả của các phiên trước..."):
                _st, _log = restore_library()
        except Exception as _exc:
            _log = [f"- **Lỗi khi lấy lại kết quả:** `{type(_exc).__name__}: {str(_exc)[:300]}`"]
    _st = lib_state()
    lib_version = int(_st["version"])
    _nstill = len(list(UPLOAD.glob("*.restored")))
    _have = (f"Đang giữ từ các phiên trước: **{len(_st['clips'])} clip**, **{_nstill} tranh và bảng nhân vật**, "
             f"**{len(_st['scores'])} đoạn nhạc**"
             + (f", giọng đọc `{_st['narration']['engine']}` ({float(_st['narration'].get('total_s') or 0):.0f} giây)"
                if _st.get("narration") else "") + "."
             if _st["packs"] else "_Chưa lấy lại gì trong phiên này._")
    mo.vstack([
        mo.md("## 0e. Lấy lại kết quả của các phiên trước (tùy chọn)\n\n"
              "molab xóa mọi file khi phiên tắt. Bấm nút này ở đầu một phiên mới để đưa trở lại giọng đọc, tranh, "
              "clip và nhạc đã làm: phiên này chỉ phải làm phần mới, và vẫn trộn âm thanh, dựng 1080p được cho cả phim. "
              "Nguồn: gói thư viện do xưởng phim ghi ra nơi đồng bộ (các phiên bản bạn đã chọn, kể cả bản đã chỉnh "
              "trên máy), hoặc các gói kết quả cũ ở đó; hoặc file `.zip` bạn tự đặt vào `avp_full/library_in/` qua "
              "bảng Files. Clip làm mới trong phiên này luôn được ưu tiên hơn bản lấy lại. Bước này chỉ đọc tranh, "
              "clip, âm thanh; nó không đọc lệnh hay hàng đợi nào.\n\n" + _have),
        restore_btn,
        mo.md("\n".join(_log)),
    ])
    return LIB_IN, lib_clip, lib_forget_stills, lib_score, lib_version


@app.cell
def _(WORK, cgroup_memory, gpu_line, mo, sh, sys):
    # ---------------------------------------------------------------- 0. environment
    import importlib.util as _ilu

    REQUIRED = {"numpy": "numpy", "torch": "torch", "soundfile": "soundfile", "PIL": "pillow",
                "cv2": "opencv-python-headless", "imageio_ffmpeg": "imageio-ffmpeg", "diffusers": "diffusers",
                "transformers": "transformers", "accelerate": "accelerate", "safetensors": "safetensors",
                "huggingface_hub": "huggingface_hub", "ftfy": "ftfy", "kokoro": "kokoro", "misaki": "misaki",
                "phonemizer": "phonemizer-fork", "espeakng_loader": "espeakng-loader", "loguru": "loguru",
                "font_source_serif_pro": "font-source-serif-pro", "font_source_sans_pro": "font-source-sans-pro",
                # MiniMax-H3 / Pika H3 Flex need diffusers 0.43+ (modular pipelines), Qwen3-VL and peft (LoRA)
                "peft": "peft", "diffusers.modular_pipelines.pika_h3_flex": "diffusers>=0.43",
                "transformers.models.qwen3_vl": "transformers>=4.57"}

    def missing_packages():
        out = []
        for mod, pkg in REQUIRED.items():
            try:
                if _ilu.find_spec(mod) is None:
                    out.append(pkg)
            except Exception:
                out.append(pkg)
        return out

    _missing = missing_packages()
    mo.md(f"""
    ## 0. Kiểm tra môi trường

    | | |
    |---|---|
    | Python | `{sys.version.split()[0]}` |
    | GPU | `{gpu_line()}` |
    | RAM (cgroup) | {cgroup_memory()} |
    | Gói còn thiếu | {", ".join(f"`{p}`" for p in _missing) if _missing else "không thiếu gói nào"} |

    ```text
    {sh(["df", "-h", str(WORK)])}
    ```

    Cần khoảng **220 GB đĩa** (Z-Image 33 GB + Wan 5B 34 GB + Pika H3 Flex khoảng 150 GB; thêm khoảng 145 GB nếu
    dùng H3 gốc) và GPU *RTX Pro 6000* 96 GB.
    Nếu dòng GPU trống: bật GPU ở nút cấu hình máy trên thanh tiêu đề rồi chạy lại ô này.
    """)
    return (missing_packages,)


@app.cell
def _(FRONTEND_CFG, SPEED_MODES, mo):
    # ---------------------------------------------------------------- all buttons and inputs
    _d = FRONTEND_CFG["defaults"]
    _p = FRONTEND_CFG["plan"]
    install_btn = mo.ui.run_button(label="(Dự phòng) Cài gói còn thiếu", kind="warn")
    narr_btn = mo.ui.run_button(label="1. Tạo giọng đọc", kind="success")
    voice_pick = mo.ui.dropdown(
        options={"Kokoro bm_george (ổn định, đã dùng)": "kokoro",
                 "VoxCPM2: giọng kể thiết kế riêng, diễn cảm theo từng câu (thử nghiệm, phải cài thêm)": "voxcpm"},
        value=_d["voice_label"], label="Giọng kể")
    vox_install_btn = mo.ui.run_button(label="(Tùy chọn) Cài VoxCPM2", kind="neutral")
    _reads = {"Mềm: nhịp tự nhiên, nghỉ rõ giữa các câu": "soft", "Như phim 1: chậm đều": "classic"}
    read_pick = mo.ui.dropdown(options=_reads, label="Cách đọc (Kokoro)",
                               value=next(_k for _k, _v in _reads.items() if _v == (_d.get("read") or "classic")))
    scene_pick = mo.ui.dropdown(
        options={"Từng cảnh một clip: mỗi cảnh bắt đầu từ tranh đã duyệt": "shot",
                 "Phân đoạn liền mạch: gộp 2-5 cảnh thành một clip (tới 14 giây ở 480p, 8,5 giây ở 768p), H3 tự "
                 "cắt cảnh (thử nghiệm)": "scene"},
        value=_d["scene_label"], label="Cách dựng (chỉ cho H3)")
    _n_fe_stills = len(_p["still_ids"])
    fe_still_btn = mo.ui.run_button(
        label=f"3a. Vẽ đúng {_n_fe_stills} tranh trong hàng đợi Frontend" if _n_fe_stills
        else "3a. Vẽ tranh theo hàng đợi Frontend", kind="success")
    still_btn = mo.ui.run_button(label="3. Vẽ tất cả tranh còn thiếu", kind="success")
    sheet_btn = mo.ui.run_button(label="3b. Vẽ bảng nhân vật (cho chế độ THAM CHIẾU)", kind="neutral")
    redraw_in = mo.ui.text(value=_d["redraw_text"], placeholder="ví dụ: L27, L29",
                           label="Vẽ lại các tranh (mã cảnh, cách nhau dấu phẩy)", full_width=True)
    redraw_btn = mo.ui.run_button(label="Vẽ lại các tranh này", kind="neutral")
    free_zimage_btn = mo.ui.run_button(label="Xóa Z-Image khỏi đĩa (33 GB) khi tranh đã ưng", kind="neutral")
    dl_btn = mo.ui.run_button(label="4. (Chỉ cho chế độ Wan cũ) Tải Wan2.2 5B (34 GB)", kind="neutral")
    steps_pick = mo.ui.dropdown(options=list(SPEED_MODES), value=_d["speed_label"], label="Tốc độ / chất lượng")
    # a whole-film queue needs about 3.5 h of clips: 90 minutes would stop it part way and render a film with gaps
    budget_in = mo.ui.number(start=5, stop=600, step=5, value=480 if _p.get("want_all_clips") else 90,
                             label="Chạy tối đa (phút) mỗi lần bấm")
    _n_fe_clips = len(dict.fromkeys(_p["clip_ids"] + _p["director_ids"]))
    fe_clip_btn = mo.ui.run_button(
        label=f"5q. Tạo đúng {_n_fe_clips} clip trong hàng đợi Frontend" if _n_fe_clips
        else "5q. Tạo clip theo hàng đợi Frontend", kind="success")
    test_btn = mo.ui.run_button(label="5a. Thử 3 clip (đo thời gian)", kind="success")
    clips_btn = mo.ui.run_button(label="5b. Tạo tất cả clip còn thiếu", kind="success")
    redo_in = mo.ui.text(value=_d["redo_text"], placeholder="ví dụ: L08, L45",
                         label="Làm lại clip của các cảnh (đổi seed)", full_width=True)
    redo_btn = mo.ui.run_button(label="Làm lại các clip này", kind="neutral")
    director_cb = mo.ui.checkbox(value=_d["director"], label="Đạo diễn AI (Qwen3-VL-32B nhìn tranh) viết kịch bản hành động, "
                                                             "góc máy và âm thanh cho từng cảnh H3")
    amb_pick = mo.ui.dropdown(
        options={"Tiếng H3 khớp hình + tiếng tổng hợp nhẹ (khuyên dùng)": "both", "Chỉ tiếng H3 khớp hình": "h3",
                 "Chỉ tiếng tổng hợp (cũ)": "synth"},
        value="Tiếng H3 khớp hình + tiếng tổng hợp nhẹ (khuyên dùng)", label="Tiếng nền và hiệu ứng")
    sound_btn = mo.ui.run_button(label="6. Làm âm thanh và trộn", kind="success")
    music_pick = mo.ui.dropdown(
        options={"Nhạc MiniMax Music 3 soạn riêng cho từng phần (thử nghiệm; bấm 6a trước)": "model",
                 "Nhạc tự tổng hợp bằng code (đơn giản)": "synth"},
        value=_d["music_label"], label="Nhạc nền")
    score_btn = mo.ui.run_button(label="6a. Soạn nhạc từng phần (MiniMax Music 3, lần đầu tải 29 GB)",
                                 kind="neutral")
    score_redo_in = mo.ui.text(placeholder="ví dụ: 4, 6", label="Soạn lại các phần (số phần; để trống = chỉ soạn "
                                                                "phần còn thiếu)", full_width=True)
    render_btn = mo.ui.run_button(label="7. Dựng video cuối + kiểm tra", kind="success")
    sr_cb = mo.ui.checkbox(value=_d["upscale"], label="Dùng bản tăng nét bằng model (Kandinsky 6 VSR 2.0) khi dựng: "
                           "thử nghiệm, tải thêm 17 GB, chậm (ước 1-3 phút mỗi clip, chưa đo trên máy này)")
    sr_btn = mo.ui.run_button(label="7a. Tăng nét các clip đang dùng", kind="neutral")
    return (amb_pick, budget_in, clips_btn, director_cb, dl_btn, fe_clip_btn, fe_still_btn, free_zimage_btn,
            install_btn, music_pick, narr_btn, read_pick, redo_btn, redo_in, redraw_btn, redraw_in, render_btn, scene_pick,
            score_btn, score_redo_in, sheet_btn, sound_btn, sr_btn, sr_cb, steps_pick, still_btn, test_btn, voice_pick,
            vox_install_btn)


@app.cell
def _(WORK, install_btn, missing_packages, mo, shutil, subprocess, sys):
    # ---------------------------------------------------------------- packages (fallback only)
    def _pip_like(args):
        cmd = (["uv", "pip", "install", "--python", sys.executable] if shutil.which("uv")
               else [sys.executable, "-m", "pip", "install"]) + list(args)
        r = subprocess.run(cmd, capture_output=True, text=True)
        return " ".join(cmd), r.returncode, (r.stdout + r.stderr)[-3000:]

    def _vendor_pure_wheel(name, version):
        """kokoro/misaki are pure Python but declare python < 3.13: unpack the wheel next to the notebook."""
        import io
        import json as _j
        import urllib.request
        import zipfile
        dest = WORK / "vendor"
        dest.mkdir(parents=True, exist_ok=True)
        meta = _j.load(urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=60))
        url = next(u["url"] for u in meta["urls"] if u["filename"].endswith("py3-none-any.whl"))
        zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url, timeout=120).read())).extractall(dest)
        if str(dest) not in sys.path:
            sys.path.insert(0, str(dest))
        return url

    if (WORK / "vendor").is_dir() and str(WORK / "vendor") not in sys.path:
        sys.path.insert(0, str(WORK / "vendor"))

    def vox_install():
        """Install the optional narrator `voxcpm` with every core package pinned to its installed version, so the
        installer either fits around the working environment or stops without changing it."""
        import importlib as _il2
        import importlib.metadata as _md
        pins = []
        for name in ("torch", "torchvision", "torchaudio", "transformers", "diffusers", "numpy", "huggingface_hub",
                     "tokenizers", "safetensors", "accelerate", "peft", "marimo", "pillow", "soundfile",
                     "opencv-python-headless", "kokoro"):
            try:
                pins.append(f"{name}=={_md.version(name)}")
            except Exception:
                pass
        cfile = WORK / "vox_constraints.txt"
        cfile.write_text("\n".join(pins) + "\n", encoding="utf-8")
        cmd, rc, out = _pip_like(["-c", str(cfile), "voxcpm"])
        _il2.invalidate_caches()
        return f"`{cmd}` -> exit {rc}\n\n```text\n{out[-2500:]}\n```"

    def torch_pair_fix():
        """torchvision is built for exactly one torch release. An installer that moves torch alone (seen on molab:
        torch 2.15.0 next to torchvision 0.26.0) makes `import transformers` fail with a message that hides the
        cause. Fetch the torchvision that fits the installed torch; torch itself is left alone.
        Returns a note for the page, or "" when the pair is fine or torchvision is absent."""
        import importlib as _il3
        import importlib.metadata as _md3
        import re as _re3
        try:
            torch_v = _md3.version("torch")
            tv_v = _md3.version("torchvision")
            reqs = _md3.requires("torchvision") or []
        except Exception:
            return ""
        hits = [_re3.match(r"torch\s*\(?\s*==\s*([0-9][0-9a-zA-Z.]*)", r) for r in reqs]
        want = next((h.group(1) for h in hits if h), None)
        if want is None or want == torch_v.split("+")[0]:
            return ""
        cmd, rc, out = _pip_like([f"torch=={torch_v}", f"torchvision!={tv_v}"])
        _il3.invalidate_caches()
        note = (f"torchvision {tv_v} cần torch {want} nhưng máy có torch {torch_v}: đã cài lại torchvision cho khớp "
                f"(`{cmd}` -> exit {rc}).")
        if rc != 0:
            note += f"\n\n```text\n{out[-1200:]}\n```"
        if "torchvision" in sys.modules or "transformers.modeling_utils" in sys.modules:
            note += " **Khởi động lại kernel** (☰ → Restart kernel) rồi chạy lại tất cả các ô."
        return note

    _log = []
    if install_btn.value:
        if missing_packages():
            _log.append(_pip_like(missing_packages()))
        import importlib as _il
        _il.invalidate_caches()
        if any(p in missing_packages() for p in ("kokoro", "misaki")):
            for _n in ("kokoro", "misaki"):
                try:
                    _log.append((f"vendor {_n} 0.9.4", 0, _vendor_pure_wheel(_n, "0.9.4")))
                except Exception as _e:
                    _log.append((f"vendor {_n} 0.9.4", 1, repr(_e)))
            _log.append(_pip_like(["loguru", "phonemizer-fork", "espeakng-loader", "transformers"]))
            _il.invalidate_caches()
    deps_missing_after = missing_packages()
    mo.vstack([
        mo.md("### Cài gói\n\nĐồng ý khi marimo hỏi cài gói ở ô kế tiếp. Chỉ bấm nút này nếu cách đó không được, "
              "rồi khởi động lại kernel."),
        install_btn,
        mo.md("\n\n".join(f"`{c}` -> exit {rc}\n\n```text\n{o}\n```" for c, rc, o in _log) if _log else ""),
        mo.md(f"Gói còn thiếu: **{', '.join(deps_missing_after) or 'không'}**"),
    ])
    return deps_missing_after, torch_pair_fix, vox_install


@app.cell
def _(deps_missing_after, error_report, mo, torch_pair_fix):
    # ---------------------------------------------------------------- imports
    import importlib.util as _ilu2

    _pair_note = torch_pair_fix()   # before anything imports torchvision, so no restart is needed
    try:
        import accelerate  # noqa: F401
        import cv2
        import diffusers
        import font_source_sans_pro
        import font_source_serif_pro
        import ftfy  # noqa: F401  (Wan prompt cleaning)
        import imageio_ffmpeg
        import numpy as np
        import soundfile as sf
        import torch
        import transformers  # noqa: F401
        from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
        if _ilu2.find_spec("kokoro") is None:
            import kokoro  # noqa: F401  (lets marimo offer to install it)
        if _ilu2.find_spec("peft") is None:
            # the 6-step adapter of Pika H3 Flex loads through peft; diffusers imports it only at that moment, which
            # on molab was after the narration, the frames and the director had already run
            import peft  # noqa: F401  (lets marimo offer to install it)
    except ModuleNotFoundError:
        raise
    except Exception:
        mo.stop(True, error_report("imports"))

    # transformers remembers (lru_cache) whether accelerate was installed the first time it was asked. When the
    # packages are installed after the kernel started, it keeps saying "no", and the 62 GB H3 text encoder then
    # fails to load after the narration and the frames are done. Stop here instead, before any GPU time is spent.
    from transformers.utils import is_accelerate_available as _tf_accel
    mo.stop(not _tf_accel(), mo.callout(mo.md(
        "**Cần khởi động lại kernel một lần.** Gói *accelerate* được cài sau khi kernel đã chạy, nên thư viện "
        "transformers vẫn tưởng là chưa có và sẽ không nạp được model video. Bấm **☰ (góc trên phải) → Restart "
        "kernel**, rồi bấm **▷** chạy lại. Gói đã cài, tranh và giọng đọc đã làm đều được giữ."), kind="danger"))

    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    _fonts = {}
    for _mod in (font_source_serif_pro, font_source_sans_pro):
        _fonts.update(_mod.font_files_ttf)
    FONT_TITLE = _fonts.get("SourceSerifProSemibold")
    FONT_SUB = _fonts.get("SourceSerifPro")
    FONT_BOLD = _fonts.get("SourceSansProBold") or _fonts.get("SourceSansProSemibold")
    try:
        # reading these names makes diffusers import transformers; a broken install shows up here
        _have = all(hasattr(diffusers, n) for n in ("ZImagePipeline", "WanImageToVideoPipeline", "AutoencoderKLWan"))
    except Exception:
        mo.stop(True, mo.vstack([mo.md(_pair_note), error_report("imports")]))
    _ok = _have and all((FONT_TITLE, FONT_SUB, FONT_BOLD))
    mo.stop(not _ok, mo.md(f"**Dừng lại:** diffusers {diffusers.__version__} thiếu ZImagePipeline/WanImageToVideo"
                           f"Pipeline (nâng cấp trong bảng Packages), hoặc thiếu font ({sorted(_fonts)[:6]})."))
    mo.md(f"Đã import. torch `{torch.__version__}`, CUDA `{torch.cuda.is_available()}`, diffusers "
          f"`{diffusers.__version__}`. Còn thiếu: {deps_missing_after or 'không'}."
          + (f"\n\n{_pair_note}" if _pair_note else ""))
    return (FFMPEG, FONT_BOLD, FONT_SUB, FONT_TITLE, Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont,
            ImageOps, cv2, np, sf, torch)


@app.cell
def _(FFMPEG, HF_CACHE, MODELS, json, subprocess, torch):
    # ---------------------------------------------------------------- model store, downloads, ffmpeg
    import builtins as _b
    import gc

    from huggingface_hub import snapshot_download

    STORE = _b.__dict__.setdefault("_avp_full_models", {})   # survives cell re-runs

    PATTERNS = {
        "zimage": ["model_index.json", "scheduler/*", "text_encoder/*", "tokenizer/*", "vae/*", "transformer/*"],
        "wan5b": ["model_index.json", "scheduler/*", "text_encoder/*", "tokenizer/*", "vae/*", "transformer/*"],
        "wan5b_turbo": ["transformer/*"],     # same config as the base; VAE, tokenizer, encoder come from wan5b
        # H3: only what the fl2va workflow loads (not transformer_ref/ for references, not the original checkpoint)
        "pika_h3": ["*.json", "text_encoder/*", "tokenizer/*", "processor/*", "vae/*", "audio_vae/*",
                    "transformer/*", "scheduler/*", "audio_scheduler/*", "fl2va/*"],
        "h3": ["*.json", "text_encoder/*", "tokenizer/*", "processor/*", "vae/*", "audio_vae/*",
               "transformer/*", "scheduler/*", "audio_scheduler/*"],
        "pika_ref": ["*.json", "text_encoder/*", "tokenizer/*", "processor/*", "vae/*", "audio_vae/*",
                     "transformer_ref/*", "scheduler/*", "audio_scheduler/*", "ref2va/*"],
        # only the diffusers components (the repo also carries 38 GB of original-format weights)
        "music3": ["*.json", "tokenizer/*", "language_model/*", "rvq_depth_decoder/*", "condition_encoder/*",
                   "transformer/*", "scheduler/*", "vocoder/*"],
        "k6sr": ["model_index.json", "scheduler/*", "transformer/*", "vae/*", "latent_upscaler/*"],
        "wan14": ["model_index.json", "scheduler/*", "text_encoder/*", "tokenizer/*", "vae/*", "transformer/*",
                  "transformer_2/*"],
        "wan14_lora": ["Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1/*.safetensors"],
    }

    def snap(key):
        repo, rev = MODELS[key]
        return snapshot_download(repo, revision=rev, cache_dir=HF_CACHE, allow_patterns=PATTERNS[key])

    def local_snap(key):
        repo, rev = MODELS[key]
        p = HF_CACHE / ("models--" + repo.replace("/", "--")) / "snapshots" / rev
        return str(p) if p.is_dir() else None

    def free_gpu(*keys):
        for k in keys or list(STORE):
            STORE.pop(k, None)
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def run_ffmpeg(args):
        cmd = [FFMPEG, "-hide_banner", "-nostdin", "-y", *map(str, args)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise RuntimeError(f"ffmpeg failed ({r.returncode}): {' '.join(cmd)[:600]}\n{r.stderr[-2500:]}")
        return r.stderr

    def loudness(path):
        """EBU R128 integrated loudness (LUFS), true peak (dBTP) and LRA of a file, measured by ffmpeg."""
        e = run_ffmpeg(["-i", path, "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null",
                        "-"])
        m = json.loads(e[e.rindex("{"): e.rindex("}") + 1])
        return {"I": float(m["input_i"]), "TP": float(m["input_tp"]), "LRA": float(m["input_lra"]),
                "thresh": float(m["input_thresh"]), "offset": float(m["target_offset"])}

    return STORE, free_gpu, local_snap, loudness, run_ffmpeg, snap


@app.cell
def _(CACHE, FILM, GAIN_DB, HF_CACHE, LEAD_IN_S, LEXICON, LINES, MODELS, PUNCH_PRE_S, SPEED, STORE, TAIL_S, VOICE,
      VOICE_LANG, WORK, json, key_of, log_event, loudness, np, run_ffmpeg, sf, sys, time, torch):
    # ---------------------------------------------------------------- narration functions (Kokoro-82M)
    import importlib
    import re
    import types

    PUNCT = ",.:;!?"
    # The "soft" reading. Slowing Kokoro stretches every sound alike, which is what makes a slow line drag; so the
    # soft reading stays near the voice's natural pace and takes its time in the pauses instead: the voice already
    # rests about 0.3 s at a comma but barely longer at a full stop inside a line, so the sentences of a line run
    # together. BREATH is the pause wanted after each of those marks (seconds), BREATH_BY scales it per direction.
    SPEED_SOFT = {"low": 0.93, "even": 0.98, "lift": 1.03, "punch": 0.95, "staccato": 0.94}
    BREATH = {".": 0.62, "!": 0.62, "?": 0.66, ":": 0.60, ";": 0.50}
    BREATH_BY = {"low": 1.2, "even": 1.0, "lift": 0.75, "punch": 1.1, "staccato": 1.15}

    def word_fixes(text):
        """The film's own phoneme spellings that apply to this text: [(word, phonemes)]."""
        return [(w, p) for w, p in FILM.get("phonemes") or []
                if re.search(rf"(?<!\w){re.escape(w)}(?!\w|['’]\w)", text)]

    def _g2p_text(g2p, text):
        return g2p(types.SimpleNamespace(text=text))[0].replace("ɹɹ", "ɹ")

    def phonemes_of(g2p, text, fixes=(), vocab=None):
        """Phonemes of a line. A word the film spells out is spoken exactly as given; the text around it goes
        through the dictionary as usual, and every punctuation mark stays where it was (the timings rely on it).
        A spelling with a letter the voice does not know is ignored."""
        table = {w: p for w, p in fixes if vocab is None or all(c in vocab for c in p)}
        if not table:
            return _g2p_text(g2p, text)
        pat = re.compile("|".join(rf"(?<!\w){re.escape(w)}(?!\w|['’]\w)" for w in sorted(table, key=len, reverse=True)))
        edge = " " + PUNCT + "\"'“”‘’"
        out, pos = [], 0
        for m in [*pat.finditer(text), None]:
            seg = text[pos:m.start()] if m else text[pos:]
            core = seg.strip(edge)
            if core:
                a = seg.index(core)
                out += [seg[:a], _g2p_text(g2p, core), seg[a + len(core):]]
            else:
                out.append(seg)
            if m:
                out.append(table[m.group(0)])
                pos = m.end()
        return re.sub(r" +", " ", "".join(out)).strip()

    def breathe(audio, marks, voice, sr=24000):
        """Lengthens the pause the voice already makes at a sentence end inside a line, up to BREATH. The silence
        goes into the middle of the voice's own quiet stretch, so no word is cut; a mark the voice ran through
        without a pause is left alone. -> (audio, marks with their new times)."""
        x = np.asarray(audio, np.float32)
        marks = [(str(c), float(t)) for c, t in marks]
        hop = sr // 200
        n = len(x) // hop
        if n < 40 or not marks:
            return x, marks
        env = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
        quiet = env < float(np.percentile(env, 90)) * 0.03
        total = len(x) / sr
        cuts, ends = [], []
        for c, t in marks:
            t_end = t
            if c in BREATH and t < total - 0.15:
                lo, hi = max(0, int((t - 0.20) * sr / hop)), min(n, int((t + 0.10) * sr / hop) + 1)
                idx = np.flatnonzero(quiet[lo:hi]) + lo
                if len(idx):
                    a = b = int(idx[np.argmin(np.abs(idx - t * sr / hop))])
                    while a > 0 and quiet[a - 1]:
                        a -= 1
                    while b < n - 1 and quiet[b + 1]:
                        b += 1
                    extra = min(0.5, BREATH[c] * BREATH_BY.get(voice, 1.0) - (b + 1 - a) * hop / sr)
                    at = (a + b + 1) // 2 * hop
                    if extra >= 0.03 and (not cuts or at > cuts[-1][0]):
                        cuts.append((at, int(extra * sr)))
                        t_end = max(t, (b + 1) * hop / sr)
            ends.append((c, t_end))
        if not cuts:
            return x, marks
        f = min(72, hop)
        up = np.linspace(0.0, 1.0, f, dtype=np.float32)
        parts, last = [], 0
        for at, n_add in cuts:
            seg = x[last:at].copy()
            if len(seg) >= f:
                seg[-f:] *= up[::-1]
            parts += [seg, np.zeros(n_add, np.float32)]
            last = at
        y = np.concatenate(parts + [x[last:]])
        pos = 0
        for at, n_add in cuts:                       # and back in after each added silence
            st = at + pos + n_add
            k = max(0, min(f, len(y) - st))
            y[st:st + k] *= up[:k]
            pos += n_add
        return y, [(c, round(t + sum(k for at, k in cuts if at / sr <= t + 1e-6) / sr, 4)) for c, t in ends]

    def ease(audio, sr=24000, t_in=0.006, t_out=0.03):
        """A line fades in over a few milliseconds and out over a few more, instead of starting and stopping dead."""
        x = np.array(audio, np.float32)
        a, b = min(len(x) // 2, int(t_in * sr)), min(len(x) // 2, int(t_out * sr))
        if a:
            x[:a] *= np.linspace(0.0, 1.0, a, dtype=np.float32)
        if b:
            x[-b:] *= np.linspace(1.0, 0.0, b, dtype=np.float32)
        return x

    def tts_text(display):
        out = display
        for disp, spoken in sorted(LEXICON, key=lambda e: -len(e[0])):
            out = re.sub(rf"(?<!\w){re.escape(disp)}(?!\w)", spoken, out)
        return out

    def _kokoro_model_module():
        """kokoro.model is pure PyTorch: import it without kokoro/__init__ (which pulls in spaCy)."""
        if "kokoro.model" in sys.modules:
            return sys.modules["kokoro.model"]
        spec = importlib.util.find_spec("kokoro")
        if "kokoro" not in sys.modules:
            pkg = types.ModuleType("kokoro")
            pkg.__path__ = list(spec.submodule_search_locations)
            pkg.__spec__ = spec
            sys.modules["kokoro"] = pkg
        return importlib.import_module("kokoro.model")

    def _tts_load():
        repo, rev = MODELS["kokoro"]
        if "tts" not in STORE:
            from huggingface_hub import snapshot_download
            p = snapshot_download(repo, revision=rev, cache_dir=HF_CACHE,
                                  allow_patterns=["config.json", "kokoro-v1_0.pth", f"voices/{VOICE}.pt"])
            try:
                from loguru import logger
                logger.disable("kokoro")
            except Exception:
                pass
            model = _kokoro_model_module().KModel(repo_id=repo, config=f"{p}/config.json",
                                                  model=f"{p}/kokoro-v1_0.pth").to("cuda").eval()
            g2p = importlib.import_module("misaki.espeak").EspeakFallback(british=(VOICE_LANG == "b"))
            pack = torch.load(f"{p}/voices/{VOICE}.pt", weights_only=True)
            STORE["tts"] = (model, g2p, pack)
        return STORE["tts"]

    def synth_line(text, speed):
        """-> (audio float32 at 24 kHz, [(punctuation, end time s)]); cached on disk."""
        fixes = word_fixes(text)
        d = CACHE / "tts" / key_of(text, VOICE, VOICE_LANG, speed, MODELS["kokoro"][1], *([fixes] if fixes else []))
        if (d / "meta.json").exists():
            m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
            return sf.read(d / "audio.wav", dtype="float32")[0], m["marks"]
        model, g2p, pack = _tts_load()
        ps = phonemes_of(g2p, text, fixes, model.vocab)
        if len(ps) > 510:
            raise ValueError(f"line too long for Kokoro ({len(ps)} phonemes): {text!r}")
        with torch.inference_mode():
            out = model(ps, pack[len(ps) - 1], speed, return_output=True)
        audio = out.audio.detach().float().cpu().numpy()
        dur = len(audio) / 24000
        kept = [c for c in ps if c in model.vocab]
        durs = [float(x) for x in out.pred_dur.tolist()]
        marks = []
        if len(durs) == len(kept) + 2:
            edges = np.concatenate([[0.0], np.cumsum(durs)]) * (dur / sum(durs))
            marks = [(c, round(float(edges[i + 2]), 4)) for i, c in enumerate(kept) if c in PUNCT]
        d.mkdir(parents=True, exist_ok=True)
        sf.write(d / "audio.wav", audio, 24000, subtype="PCM_16")
        (d / "meta.json").write_text(json.dumps({"marks": marks, "phonemes": ps}, ensure_ascii=False),
                                     encoding="utf-8")
        return audio, marks

    # ---- optional narrator: VoxCPM2 (Apache-2.0). The voice is DESIGNED from a text description (no real
    # person is cloned): one reference clip is generated once, then every line is spoken in that voice with a
    # delivery instruction taken from the script's direction.
    VOX_NARRATOR = ("A deep, warm, resonant middle-aged male storyteller with a British accent, the unhurried, "
                    "gripping voice of a cinematic history documentary")
    VOX_REF_TEXT = ("Long ago, when the mountains and the rivers still had gods, a king had a daughter, and two "
                    "strangers came to ask for her hand on the very same day.")
    VOX_STYLE = {"low": "slow, low and hushed, grave, with weight on every phrase",
                 "even": "calm, warm and measured storytelling",
                 "lift": "rising energy, vivid and urgent, the pace picks up",
                 "punch": "short and firm, with dramatic emphasis",
                 "staccato": "clipped and rhythmic, each item spoken separately"}

    def _vox_load():
        if "vox" not in STORE:
            from huggingface_hub import snapshot_download
            from voxcpm import VoxCPM
            repo, rev = MODELS["voxcpm"]
            p = snapshot_download(repo, revision=rev, cache_dir=HF_CACHE)
            try:
                STORE["vox"] = VoxCPM.from_pretrained(p, load_denoiser=False, optimize=False)
            except TypeError:
                STORE["vox"] = VoxCPM.from_pretrained(p, load_denoiser=False)
        return STORE["vox"]

    def _vox_generate(m, text, ref, seed):
        import inspect
        kw = {"text": text, "cfg_value": 2.0, "inference_timesteps": 10}
        if ref is not None:
            kw["reference_wav_path"] = str(ref)
        if "retry_badcase" in inspect.signature(m.generate).parameters:
            kw["retry_badcase"] = True
        torch.manual_seed(seed)
        w = m.generate(**kw)
        w = np.asarray(w.detach().cpu() if hasattr(w, "detach") else w, dtype=np.float32).reshape(-1)
        return w, int(m.tts_model.sample_rate)

    def _trim(x, sr, pad=0.03):
        """Cut leading and trailing silence (45 dB under the peak), keeping 30 ms."""
        idx = np.flatnonzero(np.abs(x) > 10 ** (-45 / 20) * max(1e-6, float(np.max(np.abs(x)))))
        if len(idx) == 0:
            return x
        return x[max(0, idx[0] - int(pad * sr)):min(len(x), idx[-1] + int(pad * sr))]

    def _vox_ref():
        ref = WORK / "audio" / "vox_narrator_ref.wav"
        if not ref.exists():
            w, sr = _vox_generate(_vox_load(), f"({VOX_NARRATOR}){VOX_REF_TEXT}", None, 4242)
            sf.write(ref, _trim(w, sr), sr, subtype="PCM_16")
        return ref

    def synth_line_vox(text, voice, inten):
        """-> (audio float32, sample rate); cached on disk. Up to 3 takes: keeps the one with the most natural
        pace (a take that is far too short or long is the usual sign of a skipped or repeated phrase)."""
        style = VOX_STYLE[voice] + (", intense" if inten >= 4 else "")
        d = CACHE / "tts_vox" / key_of(text, style, MODELS["voxcpm"][1], VOX_NARRATOR, VOX_REF_TEXT, "v1",
                                       narration_take())
        if (d / "audio.wav").exists():
            return sf.read(d / "audio.wav", dtype="float32")
        ref, m = _vox_ref(), _vox_load()
        want = max(0.5, len(text) / 14.0)                 # seconds at a documentary pace
        best = None
        for take in range(3):
            w, sr = _vox_generate(m, f"({style}){text}", ref,
                                  int(key_of(text)[:6], 16) + 77 * take + 100003 * narration_take())
            w = _trim(w, sr)
            dur = len(w) / sr
            score = abs(float(np.log(max(dur, 0.05) / want)))
            if best is None or score < best[0]:
                best = (score, w, sr, take, dur)
            if 0.6 * want <= dur <= 1.9 * want:
                break
        _, w, sr, take, dur = best
        w = w * (0.08 / (float(np.sqrt(np.mean(w ** 2))) + 1e-9))         # same level for every line
        w = np.clip(w, -0.98, 0.98).astype(np.float32)
        d.mkdir(parents=True, exist_ok=True)
        sf.write(d / "audio.wav", w, sr, subtype="PCM_16")
        (d / "meta.json").write_text(json.dumps({"text": text, "style": style, "take": take, "dur": dur,
                                                 "expected": want}), encoding="utf-8")
        return w, sr

    def narration_take():
        """How many times the whole narration was asked to be read again. VoxCPM2 uses other seeds for each take;
        Kokoro reads the same text the same way every time."""
        try:
            return int(json.loads((WORK / "narration_take.json").read_text(encoding="utf-8")))
        except Exception:
            return 0

    def lead_in_s():
        """Silence before the first line: the film's own value if it gave one (a film cut for short-video feeds
        starts speaking at once), else the pipeline's."""
        return LEAD_IN_S if FILM.get("lead_in") is None else max(0.0, float(FILM["lead_in"]))

    def narration_key(engine, read="classic"):
        """Changes when anything that changes the spoken track changes: the lines and their direction, how names
        are respelled for the voice, the voice itself, the take, the way of reading."""
        return key_of([(ln["text"], tts_text(ln["text"]), ln["voice"], ln["pause"], ln["int"]) for ln in LINES],
                      engine, VOICE if engine == "kokoro" else "", VOICE_LANG if engine == "kokoro" else "",
                      0 if engine == "kokoro" else narration_take(),
                      *([round(lead_in_s(), 3)] if FILM.get("lead_in") is not None else []),
                      *([FILM["phonemes"]] if engine == "kokoro" and FILM.get("phonemes") else []),
                      *(["soft", SPEED_SOFT, BREATH, BREATH_BY] if engine == "kokoro" and read == "soft" else []))

    def narration_files(engine):
        tag = "" if engine == "kokoro" else "_" + engine          # Kokoro keeps the file names it always had
        return (WORK / f"narration{tag}.json", WORK / "audio" / f"narration{tag}_raw.wav",
                WORK / "audio" / f"narration{tag}.wav")

    def build_narration(engine="kokoro", read="classic"):
        """All lines with their direction (speed, level, pauses) -> one track at -16 LUFS and an exact timeline."""
        t0 = time.perf_counter()
        soft = engine == "kokoro" and read == "soft"
        spoken = []
        for ln in LINES:
            if engine == "kokoro":
                a, mk = synth_line(tts_text(ln["text"]), (SPEED_SOFT if soft else SPEED)[ln["voice"]])
                if soft:
                    a, mk = breathe(a, mk, ln["voice"])
                    a = ease(a)
                spoken.append((a, mk, 24000))
            else:
                a, sr_line = synth_line_vox(tts_text(ln["text"]), ln["voice"], ln["int"])
                spoken.append((a, [], sr_line))
        sr = spoken[0][2]
        info_file, raw, dst = narration_files(engine)
        parts = [np.zeros(int(lead_in_s() * sr), np.float32)]
        timeline = []
        pos = len(parts[0])
        for i, ln in enumerate(LINES):
            if ln["voice"] == "punch" and i > 0:
                parts.append(np.zeros(int(PUNCH_PRE_S * sr), np.float32))
                pos += len(parts[-1])
            audio, marks, _sr = spoken[i]
            audio = audio * 10 ** (GAIN_DB[ln["int"]] / 20)
            start = pos / sr
            parts.append(audio.astype(np.float32))
            pos += len(audio)
            timeline.append({"line": i + 1, "start": start, "end": pos / sr,
                             "marks": [(c, start + t) for c, t in marks]})
            gap = TAIL_S if i == len(LINES) - 1 else ln["pause"]
            parts.append(np.zeros(int(gap * sr), np.float32))
            pos += len(parts[-1])
        mono = np.concatenate(parts)
        sf.write(raw, mono, sr, subtype="PCM_16")
        m = loudness(raw)                          # dst: 48 kHz mono, -16 LUFS, room left for the mix
        run_ffmpeg(["-i", raw, "-af", f"volume={-16.0 - m['I']:.2f}dB", "-ar", 48000, "-ac", 1, "-c:a", "pcm_s16le",
                    dst])
        info = {"wav": str(dst), "total_s": len(mono) / sr, "timeline": timeline, "loud_in": m,
                "wall_s": round(time.perf_counter() - t0, 1), "engine": engine,
                "voice": VOICE if engine == "kokoro" else "VoxCPM2 (giọng thiết kế)",
                "read": "soft" if soft else "classic",
                "lines_key": narration_key(engine, read), "take": 0 if engine == "kokoro" else narration_take()}
        info_file.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        log_event(stage="narration", engine=engine, total_s=round(info["total_s"], 2), wall_s=info["wall_s"])
        return info

    return PUNCT, build_narration, narration_files, narration_key, tts_text


@app.cell
def _(FILM, FRONTEND_CFG, WORK, build_narration, error_report, fe_run_btn, json, lib_version, mo, narr_btn,
      narration_files, narration_key, read_json, read_pick, voice_pick, vox_install, vox_install_btn):
    # ---------------------------------------------------------------- 1. narration
    import importlib.util as _ilu3

    _eng = voice_pick.value
    # "read the whole narration again", asked for in the studio: once per source file, and as a new take
    _again = int((FRONTEND_CFG["plan"].get("redo") or {}).get("narration") or 0)
    _mark = WORK / f"narration_again_{FILM['source_id'] or 'file'}.done"
    _force = bool(fe_run_btn.value and _again and not _mark.exists())
    if _force and _eng != "kokoro":
        (WORK / "narration_take.json").write_text(json.dumps(_again), encoding="utf-8")
    _read = read_pick.value if _eng == "kokoro" else "classic"
    _key = narration_key(_eng, _read)
    _vmsg = vox_install() if vox_install_btn.value else ""
    _vox_ok = _ilu3.find_spec("voxcpm") is not None
    _old = read_json(narration_files(_eng)[0], None)
    _cached_ok = bool(_old and _old.get("lines_key") == _key)
    narration = _old if _cached_ok else None
    if narr_btn.value or (fe_run_btn.value and not _cached_ok) or _force:
        mo.stop(_eng == "voxcpm" and not _vox_ok, mo.md("**Chưa cài VoxCPM2:** bấm *(Tùy chọn) Cài VoxCPM2* trước, "
                                                         "hoặc chọn lại giọng Kokoro."))
        try:
            with mo.status.spinner(title="Đang tạo giọng đọc..."):
                narration = build_narration(_eng, _read)
            if _force:
                _mark.write_text("1", encoding="utf-8")
        except Exception:
            mo.stop(True, error_report("narration"))
    _ = lib_version                      # lib_version: this cell reads the narration again after step 0e
    if narration:
        _m, _s = divmod(narration["total_s"], 60)
        _out = mo.vstack([
            mo.md(f"**Giọng đọc xong:** dài **{int(_m)} phút {_s:.0f} giây**, {len(narration['timeline'])} câu, "
                  f"giọng `{narration['voice']}`"
                  f"{', đọc kiểu mềm' if narration.get('read') == 'soft' else ''}."),
            mo.audio(src=open(narration["wav"], "rb").read()),
        ])
    else:
        _out = mo.md("_Chưa có giọng đọc cho lựa chọn này._")
    mo.vstack([mo.md("## 1. Giọng đọc\n\nMỗi câu đọc theo chỉ dẫn trong kịch bản: chậm và trầm ở câu `low`, nhanh hơn "
                     "ở câu `lift`, dừng trước và sau câu ngắn `punch`, và có khoảng lặng riêng sau từng câu.\n\n"
                     "**Chọn giọng trước khi làm clip:** mỗi giọng có thời lượng riêng, nên kế hoạch cảnh và mọi clip "
                     "đi theo giọng đang chọn (đổi giọng thì clip của giọng kia vẫn được giữ, không bị xóa). VoxCPM2 "
                     "là giọng *thiết kế bằng mô tả* (không nhại người thật), diễn cảm hơn Kokoro nhưng chưa được "
                     "kiểm chứng ở đây: nghe hết một lượt, câu nào đọc sai thì báo lại.\n\n"
                     "**Cách đọc (chỉ cho Kokoro):** kiểu *mềm* đọc gần tốc độ tự nhiên của giọng và nghỉ rõ hơn "
                     "giữa các câu trong cùng một dòng; kiểu *như phim 1* đọc chậm đều như trước. Hai kiểu dài ngắn "
                     "khác nhau, nên cũng phải chọn xong trước khi làm clip."),
               mo.hstack([voice_pick, read_pick, vox_install_btn]), mo.md(_vmsg),
               mo.md(f"VoxCPM2: **{'đã cài' if _vox_ok else 'chưa cài'}**."), narr_btn, _out])
    return (narration,)


@app.cell
def _(CLIP_FPS, CLIP_MAX, DISSOLVE, FILM, FPS, FRAME_BUCKETS, LINES, PUNCT, TITLE_AFTER_LINE, XFADE_S, key_of):
    # ---------------------------------------------------------------- shot plan functions
    import math

    def _cut_time(seg, text, phrase):
        """Time inside a line where `phrase` starts: exact at punctuation (TTS timings), else by characters."""
        idx = text.index(phrase)
        before = text[:idx].rstrip()
        if before and before[-1] in PUNCT and len(seg["marks"]) == sum(text.count(c) for c in PUNCT):
            k = sum(before.count(c) for c in PUNCT)
            return seg["marks"][k - 1][1] + 0.05
        return seg["start"] + (seg["end"] - seg["start"]) * idx / len(text)

    def plan_shots(narration):
        tl = narration["timeline"]
        shots = []
        for n, (ln, seg) in enumerate(zip(LINES, tl), start=1):
            if not ln["shots"]:
                continue
            prev_end = tl[n - 2]["end"] if n > 1 else 0.0
            many = len(ln["shots"]) > 1
            for k, (phrase, picture, motion) in enumerate(ln["shots"]):
                if n == 1 and k == 0:
                    t = 0.0
                elif k == 0:
                    t = seg["start"] - min(0.25, (seg["start"] - prev_end) / 2)
                else:
                    t = _cut_time(seg, ln["text"], phrase)
                sid = f"L{n:02d}" + ("abcdef"[k] if many else "")
                section_turn = n > 1 and LINES[n - 2]["sec"] != ln["sec"] and k == 0 and ln["sec"] in DISSOLVE
                # "action >> continuation": the continuation is for the later parts of a long shot (video_prompt)
                motion, _, motion_more = str(motion).partition(">>")
                shots.append({"id": sid, "line": n, "sec": ln["sec"], "start": t, "picture": picture,
                              "motion": motion.strip(), "motion_more": motion_more.strip(), "int": ln["int"],
                              "xfade_in": XFADE_S * (1.5 if section_turn else 1.0) if section_turn else 0.0,
                              "title": n == TITLE_AFTER_LINE})
        total = narration["total_s"]
        for a, b in zip(shots, shots[1:]):
            a["end"] = b["start"]
        shots[-1]["end"] = total
        soft = float(FILM.get("soft_cut") or 0.0)
        if soft > 0:
            for a, b in zip(shots, shots[1:]):
                if (not b["xfade_in"] and b["int"] <= int(FILM.get("soft_cut_up_to") or 3)
                        and min(a["end"] - a["start"], b["end"] - b["start"]) >= 2.0):
                    b["xfade_in"] = soft
        for i, s in enumerate(shots):
            s["frames"] = int(round(s["end"] * FPS)) - int(round(s["start"] * FPS))
            tail = shots[i + 1]["xfade_in"] if i + 1 < len(shots) else 0.0
            s["need"] = s["frames"] + int(math.ceil(tail * FPS))       # frames past the cut feed the dissolve
            s["parts"] = clip_parts(int(math.ceil(s["need"] * CLIP_FPS / FPS)) + 1)
            s["still_id"] = s["picture"][1:] if s["picture"].startswith("@") else s["id"]
            s["seed"] = 70000 + i * 37
        ids = {s["id"] for s in shots}
        bad = [s["picture"] for s in shots if s["picture"].startswith("@") and s["picture"][1:] not in ids]
        if bad:
            raise ValueError(f"picture references to unknown shots: {bad}")
        if any(s["frames"] <= 0 for s in shots):
            raise ValueError("a shot has no frames: " + str([s["id"] for s in shots if s["frames"] <= 0]))
        return shots

    def clip_parts(frames_needed):
        """Frame counts of the clips for one shot. Longer than one clip: the next clip starts from the last frame
        of the previous one (its first frame is dropped), so the motion continues without a cut."""
        def bucket(n):
            return next((b for b in FRAME_BUCKETS if b >= n), CLIP_MAX)
        parts = [bucket(frames_needed)]
        have = parts[0]
        while have < frames_needed:
            nxt = bucket(frames_needed - have + 1)
            parts.append(nxt)
            have += nxt - 1
        return parts

    def plan_key(shots):
        return key_of([(s["id"], s["start"], s["end"]) for s in shots])

    def plan_scenes(shots, max_s=14.2, max_shots=5):
        """Sequences for H3's multi-shot mode: consecutive hard-cut shots of one section become ONE clip of up to
        14 s that the model cuts itself, so characters, light and sound continue across the cuts. A dissolve or a
        new section always starts a new sequence. Returns units shaped like shots (a shot that stays alone is
        returned unchanged); a sequence starts from the start frame of its first shot."""
        groups = []
        for s in shots:
            g = groups[-1] if groups else None
            if (g and not s["xfade_in"] and s["sec"] == g[0]["sec"] and len(g) < max_shots
                    and s["end"] - g[0]["start"] <= max_s):
                g.append(s)
            else:
                groups.append([s])
        units = []
        for g in groups:
            if len(g) == 1:
                units.append(g[0])
                continue
            u = dict(g[0])
            u.update(id=f"S{g[0]['id'][1:]}-{g[-1]['id'][1:]}", end=g[-1]["end"],
                     frames=sum(x["frames"] for x in g), need=sum(x["frames"] for x in g[:-1]) + g[-1]["need"],
                     int=max(x["int"] for x in g), title=any(x["title"] for x in g),
                     members=[{"id": x["id"], "line": x["line"], "at": x["start"] - g[0]["start"],
                               "len": x["end"] - x["start"], "picture": x["picture"], "motion": x["motion"],
                               "still_id": x["still_id"]} for x in g])
            units.append(u)
        return units

    return clip_parts, plan_key, plan_scenes, plan_shots


@app.cell
def _(CLIP_FPS, SECTION_NAMES, error_report, mo, narration, plan_shots):
    # ---------------------------------------------------------------- 2. shot plan
    mo.stop(narration is None, mo.md("## 2. Kế hoạch cảnh\n\n_Làm bước 1 trước._"))
    try:
        shots = plan_shots(narration)
    except Exception:
        mo.stop(True, error_report("plan"))
    _clips = sum(len(s["parts"]) for s in shots)
    _frames = sum(sum(s["parts"]) for s in shots)
    _durs = [s["frames"] / 24 for s in shots]
    _rows = "\n".join(
        f"| {s['id']} | {SECTION_NAMES[s['sec']]} | {s['start']:.1f} | {s['frames'] / 24:.1f} s | "
        f"{'+'.join(map(str, s['parts']))} | {'mờ dần' if s['xfade_in'] else 'cắt'} | "
        f"{(s['picture'] if s['picture'].startswith('@') else s['picture'][:70] + '…')} |" for s in shots)
    mo.vstack([
        mo.md(f"## 2. Kế hoạch cảnh\n\n**{len(shots)} cảnh**, mỗi cảnh một clip chuyển động thật (cảnh dài thì nối "
              f"2 clip). Tổng **{_clips} clip, {_frames} khung hình** ({_frames / CLIP_FPS / 60:.1f} phút video "
              f"model phải tạo). Cảnh ngắn nhất {min(_durs):.1f} s, dài nhất {max(_durs):.1f} s, trung bình "
              f"{sum(_durs) / len(_durs):.1f} s."),
        mo.accordion({"Bảng tất cả cảnh": mo.md(
            "| Cảnh | Phần | Bắt đầu (s) | Dài | Khung/clip | Chuyển cảnh | Tranh |\n|---|---|---|---|---|---|---|\n"
            + _rows)}),
    ])
    return (shots,)


@app.cell
def _(H3_MODELS, SEQ_MAX_S, SPEED_MODES, plan_scenes, scene_pick, shots, steps_pick):
    # ---------------------------------------------------------------- units: what one video-model call makes
    # One unit = one clip. Normally a unit is a shot. In H3's sequence mode consecutive shots are merged into
    # multi-shot clips (see plan_scenes); the Wan modes always work shot by shot.
    _mode = SPEED_MODES[steps_pick.value]
    units = (plan_scenes(shots, max_s=SEQ_MAX_S[480 if _mode[4][1] <= 480 else 768])
             if scene_pick.value == "scene" and _mode[3] in H3_MODELS else shots)
    return (units,)


@app.cell
def _(CHARACTERS, Image, ImageOps, MODELS, STILLS, STILL_H, STILL_STEPS, STILL_W, STORE, STYLE, UPLOAD, WORK,
      free_gpu, key_of, log_event, read_json, snap, time, torch):
    # ---------------------------------------------------------------- start frame functions (Z-Image-Turbo)
    import io

    def redraw_counts():
        return read_json(WORK / "redraws.json", {})

    def still_seed(still_id, base):
        return base + 100003 * int(redraw_counts().get(still_id, 0))

    def still_path(shot_by_id, still_id):
        up = UPLOAD / f"{still_id}.png"
        if up.exists():
            return up
        s = shot_by_id[still_id]
        k = key_of(s["picture"], STYLE, still_seed(still_id, s["seed"]), STILL_W, STILL_H, STILL_STEPS,
                   MODELS["zimage"][1])
        return STILLS / f"{still_id}_{k}.png"

    def _zimage():
        free_gpu("video", "video14", "video_tr", "embeds", "embeds14", "tts", "vox", "h3_gen", "h3_gen_model")
        if "zimage" not in STORE:
            from diffusers import ZImagePipeline
            STORE["zimage"] = ZImagePipeline.from_pretrained(snap("zimage"), torch_dtype=torch.bfloat16).to("cuda")
            STORE["zimage"].set_progress_bar_config(disable=True)
        return STORE["zimage"]

    # ---- character sheets: one clean full-body picture per recurring character, square (a square reference costs
    # the video model the fewest tokens). The reference video mode reads face, hair, headdress and costume from it.
    SHEET_PX = 1024

    def sheet_prompt(cid):
        return (f"Character reference picture of one single figure: {CHARACTERS[cid][1]}. Full body from head to "
                "feet, standing upright in a relaxed neutral pose, seen from the front, centred, alone, on a plain "
                f"pale paper background with nothing else in the picture. {STYLE}")

    def _sheet_seed(cid):
        return still_seed("sheet_" + cid, 9100 + sorted(CHARACTERS).index(cid))

    def sheet_path(cid):
        up = UPLOAD / f"sheet_{cid}.png"
        if up.exists():
            return up
        k = key_of(sheet_prompt(cid), _sheet_seed(cid), SHEET_PX, STILL_STEPS, MODELS["zimage"][1])
        return STILLS / f"sheet_{cid}_{k}.png"

    def draw_sheets(only=None):
        todo = [c for c in CHARACTERS if (only is None or c in only) and not sheet_path(c).exists()]
        if not todo:
            return 0
        pipe = _zimage()
        with torch.inference_mode():
            ims = pipe(prompt=[sheet_prompt(c) for c in todo], height=SHEET_PX, width=SHEET_PX,
                       num_inference_steps=STILL_STEPS, guidance_scale=0.0,
                       generator=[torch.Generator("cpu").manual_seed(_sheet_seed(c)) for c in todo]).images
        for c, im in zip(todo, ims):
            im.save(sheet_path(c))
            log_event(stage="sheet", shot=c)
        return len(todo)

    def draw_stills(shots, only=None, progress=None):
        by_id = {s["id"]: s for s in shots}
        todo = [s for s in shots if not s["picture"].startswith("@") and (only is None or s["id"] in only)
                and not still_path(by_id, s["id"]).exists()]
        if not todo:
            return 0
        pipe = _zimage()
        # 4 pictures per call keep the GPU busy (one 1536x864 picture alone leaves most of it idle); each picture
        # keeps its own seed, so file names and results stay the same as before.
        batch = 4
        for i in range(0, len(todo), batch):
            group = todo[i:i + batch]
            t0 = time.perf_counter()
            with torch.inference_mode():
                ims = pipe(prompt=[f"{s['picture'].rstrip('. ')}. {STYLE}" for s in group], height=STILL_H,
                           width=STILL_W, num_inference_steps=STILL_STEPS, guidance_scale=0.0,
                           generator=[torch.Generator("cpu").manual_seed(still_seed(s["id"], s["seed"]))
                                      for s in group]).images
            per = (time.perf_counter() - t0) / len(group)
            for s, im in zip(group, ims):
                im.save(still_path(by_id, s["id"]))
                log_event(stage="still", shot=s["id"], wall_s=round(per, 1), batch=len(group))
                if progress:
                    progress.update()
        return len(todo)

    def thumb(path, w=300):
        im = ImageOps.contain(Image.open(path).convert("RGB"), (w, w))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        return buf.getvalue()

    return draw_sheets, draw_stills, redraw_counts, sheet_path, still_path, thumb


@app.cell
def _(CHARACTERS, FRONTEND_CFG, HF_CACHE, MODELS, WORK, draw_sheets, draw_stills, error_report, fe_still_btn, free_gpu,
      free_zimage_btn, json, lib_forget_stills, mo, redraw_btn, redraw_counts, redraw_in, sheet_btn, sheet_path, shots,
      shutil, still_btn, still_path, thumb, time):
    # ---------------------------------------------------------------- 3. start frames
    _by = {s["id"]: s for s in shots}
    _own = [s for s in shots if not s["picture"].startswith("@")]
    _msg = ""
    if fe_still_btn.value:
        _fp = FRONTEND_CFG["plan"]
        _want = None if _fp["want_all_stills"] or not _fp["still_ids"] else {
            _by[i]["still_id"] for i in _fp["still_ids"] if i in _by
        }
        _todo = [s for s in _own if (_want is None or s["id"] in _want) and not still_path(_by, s["id"]).exists()]
        _sh_want = set(_fp["sheet_ids"]) if _fp["sheet_ids"] else set()
        try:
            _t0 = time.perf_counter()
            with mo.status.progress_bar(total=max(1, len(_todo)), title="Đang vẽ tranh theo hàng đợi Frontend") as _bar:
                _n = draw_stills(shots, only=_want, progress=_bar)
                if _sh_want:
                    _n += draw_sheets(only=_sh_want)
            _msg = f"Đã vẽ {_n} tranh theo hàng đợi Frontend trong {time.perf_counter() - _t0:.0f} s."
        except Exception:
            mo.stop(True, error_report("stills_frontend"))
    if redraw_btn.value and redraw_in.value.strip():
        _raw = [x.strip() for x in redraw_in.value.replace(";", ",").split(",") if x.strip()]
        _sheets = [x.lower() for x in _raw if x.lower() in CHARACTERS]        # a character id redraws its sheet
        _ids = [x.upper() for x in _raw if x.lower() not in CHARACTERS]
        _ids = [i if i.startswith("L") else "L" + i for i in _ids]
        _bad = [i for i in _ids if i not in _by or _by[i]["picture"].startswith("@")]
        _ok = [i for i in _ids if i not in _bad]
        _c = redraw_counts()
        for _i in _ok + ["sheet_" + x for x in _sheets]:
            _c[_i] = int(_c.get(_i, 0)) + 1
        (WORK / "redraws.json").write_text(json.dumps(_c), encoding="utf-8")
        lib_forget_stills(_ok + ["sheet_" + x for x in _sheets])
        try:
            _t0 = time.perf_counter()
            with mo.status.progress_bar(total=max(1, len(_ok)), title="Đang vẽ lại") as _bar:
                _n = draw_stills(shots, only=set(_ok), progress=_bar) + draw_sheets(only=set(_sheets))
            _msg = f"Đã vẽ lại {_n} tranh trong {time.perf_counter() - _t0:.0f} s."
        except Exception:
            mo.stop(True, error_report("redraw"))
        if _bad:
            _msg += f" Bỏ qua mã không có tranh riêng: {', '.join(_bad)}."
    if still_btn.value:
        _todo = [s for s in _own if not still_path(_by, s["id"]).exists()]
        try:
            _t0 = time.perf_counter()
            with mo.status.progress_bar(total=max(1, len(_todo)), title="Đang vẽ tranh") as _bar:
                _n = draw_stills(shots, progress=_bar)
            _msg = f"Đã vẽ {_n} tranh trong {time.perf_counter() - _t0:.0f} s (gồm tải model nếu là lần đầu)."
        except Exception:
            mo.stop(True, error_report("stills"))
    if sheet_btn.value:
        try:
            with mo.status.spinner(title="Đang vẽ bảng nhân vật..."):
                _msg = f"Đã vẽ {draw_sheets()} bảng nhân vật."
        except Exception:
            mo.stop(True, error_report("sheets"))
    if free_zimage_btn.value:
        free_gpu("zimage")
        shutil.rmtree(HF_CACHE / ("models--" + MODELS["zimage"][0].replace("/", "--")), ignore_errors=True)
        _msg += " Đã xóa Z-Image khỏi đĩa."
    _have = [s for s in _own if still_path(_by, s["id"]).exists()]
    _grid = [mo.vstack([mo.image(src=thumb(still_path(_by, s["id"]))), mo.md(f"**{s['id']}**")]) for s in _have]
    mo.vstack([
        mo.md(f"## 3. Tranh khởi đầu\n\n{len(_have)}/{len(_own)} tranh đã có (cảnh ghi `@Lxx` dùng lại tranh của cảnh "
              "đó). Tranh của bạn đặt ở `avp_full/stills_upload/<mã cảnh>.png` sẽ được dùng thay. Xem kỹ: trống "
              "đồng không có chân, không đồ vật hiện đại, không chữ, đúng trang phục."),
        mo.hstack([fe_still_btn, still_btn, sheet_btn, free_zimage_btn] if FRONTEND_CFG["active"]
                  else [still_btn, sheet_btn, free_zimage_btn], wrap=True), mo.hstack([redraw_in, redraw_btn]), mo.md(_msg),
        mo.md("**3b. Bảng nhân vật** (chỉ cần cho chế độ video THAM CHIẾU): mỗi nhân vật một tranh toàn thân trên nền "
              "trơn; model video lấy mặt, tóc, mũ và trang phục từ đó cho mọi cảnh có nhân vật ấy. Vẽ lại một bảng: "
              f"gõ mã nhân vật ({', '.join(CHARACTERS)}) vào ô vẽ lại. Tranh của bạn: "
              "`stills_upload/sheet_<mã>.png`."),
        mo.hstack([mo.vstack([mo.image(src=thumb(sheet_path(_c2), 220)), mo.md(f"**{_c2}**")]) for _c2 in CHARACTERS
                   if sheet_path(_c2).exists()], wrap=True),
        mo.hstack(_grid, wrap=True) if _grid else mo.md("_Chưa có tranh._"),
    ])
    return


@app.cell
def _(dl_btn, error_report, free_gb, local_snap, mo, sh, snap, time, WORK):
    # ---------------------------------------------------------------- 4. video model download
    from pathlib import Path as _P

    _msg = ""
    if dl_btn.value:
        _t0 = time.perf_counter()
        try:
            snap("wan5b")
            snap("wan5b_turbo")
            _msg = f"Tải xong trong {time.perf_counter() - _t0:.0f} s."
        except Exception:
            mo.stop(True, error_report("download wan5b"))

    def _has(key):
        s = local_snap(key)
        return bool(s) and any((_P(s) / "transformer").glob("*.safetensors"))

    _ready = _has("wan5b")
    _turbo = _has("wan5b_turbo")
    _free = free_gb()
    mo.vstack([mo.md("## 4. (Chỉ cho chế độ Wan cũ) Wan2.2-TI2V-5B (Apache-2.0) + bản Turbo 4 bước (CC BY-NC-SA)"
                     "\n\n**Dùng H3 thì bỏ qua bước này**: H3 tự tải ở bước 5. Nút này tải cả hai bản Wan (44 GB)."),
               dl_btn, mo.md(_msg),
               mo.md(f"Trạng thái: gốc **{'đã có' if _ready else 'chưa tải'}**, Turbo "
                     f"**{'đã có' if _turbo else 'chưa tải (tự tải khi dùng chế độ TURBO)'}**. Đĩa trống: "
                     f"{f'{_free:.0f} GB' if _free is not None else '?'}\n\n```text\n{sh(['df', '-h', str(WORK)])}\n```")])
    return


@app.cell
def _(CACHE, CHARACTERS, CLIPS, CLIP_FPS, CLIP_H, CLIP_W, FFMPEG, FILM, FRONTEND_CFG, GUIDANCE, H3_MODELS, HF_CACHE,
      LINES, MODELS, NEGATIVE, SPEED_MODES, STORE, STYLE, VIDEO_STYLE, WAN14_LORA_DIR, WORK, Image, ImageOps, cv2,
      free_gpu, json, key_of, lib_clip, local_snap, np, read_json, sf, sh, sheet_path, shots, snap, subprocess, torch):
    # ---------------------------------------------------------------- video functions
    import threading
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path as _P2

    _BY_ID = {s["id"]: s for s in shots}

    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
    torch.backends.cudnn.benchmark = True

    HOLD_PROMPT = ("The same moment continues without a break: nothing new begins and nothing is undone, only "
                   "small natural movement of breath, cloth, light and air.")

    def video_prompt(s, k=0):
        """The text for part k of a shot's clip. Part 0 gets the shot's action. A later part starts from the last
        frame of the part before it, where that action is already done; given the same words again the model
        undid the action to do it once more (A002: a sheathed sword came back out). So a later part gets the
        continuation written after ">>" in the motion text, or else a calm hold with the same camera move."""
        motion = s["motion"]
        if k:
            cam = motion.rsplit(";", 1)[-1].strip() if ";" in motion else ""
            motion = s.get("motion_more") or (HOLD_PROMPT + (" " + cam[:1].upper() + cam[1:] if cam else ""))
        pic = s["picture"]
        if pic.startswith("@") or FILM.get("clip_prompt") == "motion":
            return f"{motion} {VIDEO_STYLE}"
        return f"{pic.rstrip('. ')}. {motion} {VIDEO_STYLE}"

    def clip_seed(s):
        return s["seed"] + 500009 * int(read_json(WORK / "clip_redo.json", {}).get(s["id"], 0))

    def h3_frames(need):
        """H3 makes 5-15 s clips: frame counts of the form 17n+5 from 124 (5.17 s) to 362. Shorter shots use the
        first frames of a 124-frame clip; longer ones get one clip of their own length (no chaining)."""
        n = max(124, int(need))
        return min(362, 17 * (-(-(n - 5) // 17)) + 5)

    def canvas_of(mode):
        return SPEED_MODES[mode][4]

    def parts_of(s, mode):
        return [h3_frames(s["need"])] if SPEED_MODES[mode][3] in H3_MODELS else s["parts"]

    def part_path(s, k, still_file, mode):
        parts = parts_of(s, mode)
        model = SPEED_MODES[mode][3]
        if model in H3_MODELS:
            key = key_of(str(still_file.name), _prompt_of(s, mode), clip_seed(s), SPEED_MODES[mode][:4], parts,
                         MODELS[model][1], canvas_of(mode), "h3p2", *_ref_sig(s, mode))
        elif model == "wan14":
            key = key_of(str(still_file.name), video_prompt(s, k), clip_seed(s), SPEED_MODES[mode][:4], parts[:k + 1],
                         MODELS[model][1], MODELS["wan14_lora"][1], canvas_of(mode), FILM["interp"], "w14a")
        else:
            key = key_of(str(still_file.name), video_prompt(s, k), clip_seed(s), SPEED_MODES[mode][:4], parts[:k + 1],
                         MODELS[model][1], CLIP_W, CLIP_H, "vae-bf16")
        return CLIPS / f"{s['id']}_p{k}_{parts[k]}f_{key}.mp4"

    # ---- prompts for MiniMax-H3 / Pika H3 Flex.
    # Each unit has two fields, VISUAL (timed beats, camera) and SOUND, written by the AI director or taken from
    # the script. They are wrapped per model: Pika H3 Flex gets the free-form style of its own showcase prompts
    # ("Image 1 is the exact ...", time ranges, "normal real-time speed, no slow motion", "Sound: ..."); the
    # MiniMax-H3 base gets the structured fields of H3's prompt guide.
    # the same look the start frames were drawn in (STYLE in the settings): naming another style here would pull
    # the video away from its own first frame
    H3_STYLE = ("2D-animated hand-painted illustration, traditional ink-wash and gouache, muted earth palette with "
                "indigo accents, fine brush linework, flat layered perspective, visible brush texture and soft paper "
                "grain, never photorealistic and never 3D")
    LOOK_WORD = "hand-painted look"
    if FILM["clip_look"] or not FILM["is_base"]:
        # another film: its own one-line look for the video model, or else the start of its picture style
        _cut = STYLE[:340]
        _end = max(_cut.rfind(". "), _cut.rfind("; "))
        H3_STYLE = FILM["clip_look"] or (_cut[:_end] if _end > 80 else _cut).rstrip(". ")
        LOOK_WORD = "look and rendering style" if not FILM["is_base"] else LOOK_WORD
    AMBIENCE_WORDS = {"rain": "Steady rain and moving water.", "outdoor": "Soft wind and distant birds.",
                      "wind": "Wind moving across open ground.", "indoor": "A quiet interior with faint room tone.",
                      "cave": "A large stone cave: low room tone, slow dripping water, a fire crackling.",
                      "sea": "Waves washing on a shore and a steady sea wind.",
                      "hall": "A torch-lit hall with a crackling hearth.", "none": ""}
    SOUND_WORDS = {
        "thunder_close": "A sharp crack of thunder breaks overhead.",
        "thunder_distant": "Thunder rolls far away.",
        "thunder_rain": "Thunder rolls over heavy rain.",
        "rain_burst": "Heavy rain hammers down.",
        "wind_rain": "Strong wind drives the rain and whips the bamboo.",
        "flood_surge": "Flood water rushes and roars.",
        "water_recede": "Water drains away with a low gurgle.",
        "bronze_drum": "Bronze drums are struck in a steady, booming rhythm.",
        "drums_distant": "Bronze drums beat in the distance.",
        "rumble": "A deep rumble of shifting earth and rock.",
    }
    _PROMPTS = {"mtime": None, "data": {}}

    def stored_prompts():
        """avp_full/h3_prompts.json (re-read only when the file changes; it can be edited by hand)."""
        f = WORK / "h3_prompts.json"
        try:
            mt = f.stat().st_mtime_ns
        except OSError:
            return {}
        if _PROMPTS["mtime"] != mt:
            _PROMPTS["data"], _PROMPTS["mtime"] = read_json(f, {}), mt
        return _PROMPTS["data"]

    def _pic(picture, still_id):
        return _BY_ID.get(still_id, {}).get("picture", "the scene") if picture.startswith("@") else picture

    def members_of(s):
        """The shots inside a unit: [(start s, length s, line index, picture text, motion)]."""
        if s.get("members"):
            return [(m["at"], m["len"], m["line"] - 1, _pic(m["picture"], m["still_id"]), m["motion"])
                    for m in s["members"]]
        return [(0.0, s["need"] / 24.0, s["line"] - 1, _pic(s["picture"], s["still_id"]), s["motion"])]

    def _fe_note(s):
        """Director revision note written in the frontend for this unit or any member shot (empty string if none)."""
        notes = FRONTEND_CFG.get("shot_notes") or {}
        ids = [s["id"]] + [m["id"] for m in s.get("members", [])]
        parts = [str((notes.get(i) or {}).get("note", "")).strip() for i in ids]
        return " ".join(dict.fromkeys(p for p in parts if p))

    def _director_src(s):
        """What a prompt was written from: if the script, the timing or the start frame changes, it is rewritten."""
        note = _fe_note(s)
        items = [(round(a, 2), round(b, 2), LINES[i]["text"], pc, mo_) for a, b, i, pc, mo_ in members_of(s)]
        return key_of(items, "dir2", note) if note else key_of(items, "dir2")

    def _sound_hint(*idx):
        """Sound cues of the given lines, each sentence once, in order."""
        out = []
        for i in idx:
            ln = LINES[i]
            out.append(FILM["ambience_words"].get(ln["sec"])
                       or AMBIENCE_WORDS.get(FILM["ambience"].get(ln["sec"], "none"), ""))
            out += [SOUND_WORDS[x] for x in ln["sfx"] if x in SOUND_WORDS]
            out += [FILM["sfx"][x]["words"] for x in ln["sfx"] if x in FILM["sfx"] and FILM["sfx"][x]["words"]]
        return " ".join(dict.fromkeys(x for x in out if x)) or "Quiet natural room tone."

    def template_fields(s):
        """Prompt fields straight from the script: used when the AI director is off or its answer is unusable."""
        mem = members_of(s)
        if len(mem) == 1:
            _a, _b, _i, pic, motion = mem[0]
            visual = (f"It opens exactly on Image 1: {pic.rstrip('. ')}. From the first second: "
                      f"{motion.rstrip('. ')}. The action keeps developing until the end.")
        else:
            visual = "\n".join(
                f"[Shot {k + 1}] {a:.1f}-{a + b:.1f} s: "
                + ("opens exactly on Image 1: " if k == 0 else "hard cut to a new angle: ")
                + f"{pic.rstrip('. ')}. {motion.rstrip('. ')}." for k, (a, b, _i, pic, motion) in enumerate(mem))
        return {"visual": visual, "sound": _sound_hint(*[m[2] for m in mem])}

    def ref_sheets(s, mode):
        """Character sheets that go in as reference images for this unit: [(id, name, file)], in the order the
        characters first appear, at most 2 at 480p and 1 at 768p (each costs the model thousands of tokens)."""
        if SPEED_MODES[mode][3] != "pika_ref":
            return []
        text = " ".join(m[3] for m in members_of(s))
        found = sorted((text.find(desc), cid) for cid, (_n, desc) in CHARACTERS.items() if desc in text)
        out = [(cid, CHARACTERS[cid][0], sheet_path(cid)) for _pos, cid in found if sheet_path(cid).exists()]
        return out[:2 if canvas_of(mode)[1] <= 480 else 1]

    def _ref_sig(s, mode):
        return [f"{cid}:{f.name}" for cid, _n, f in ref_sheets(s, mode)]

    def _prompt_of(s, mode):
        return h3_prompt(s, SPEED_MODES[mode][3], ref_sheets(s, mode))

    def format_h3_prompt(fields, model, multi, sheets=()):
        visual = fields["visual"].strip()
        sound = fields["sound"].strip().rstrip(".") + "."
        if model in ("pika_h3", "pika_ref"):
            cuts = ("Hard cuts only at the shot times given; every shot keeps the same characters, costumes, colours "
                    f"and {'painted style' if FILM['is_base'] else 'visual style'} as Image 1." if multi
                    else "One continuous shot with no cuts.")
            if model == "pika_ref":
                # the pipeline itself labels the references "<Picture 1>: ", "<Picture 2>: ", ... in this order
                who = "".join(
                    f" Image {k + 2} (<Picture {k + 2}>) is a character sheet of {name}: use it as identity evidence "
                    "only, for that character's face, hair, headdress, clothing and colours in every shot where "
                    "they appear; its plain background and standing pose are never shown."
                    for k, (_c, name, _f) in enumerate(sheets))
                head = ("References: Image 1 (<Picture 1>) is the approved opening frame of this clip. Shot 1 opens "
                        "on exactly the composition of Image 1: the same framing, setting, characters, colours and "
                        f"{LOOK_WORD}.{who} Style: {H3_STYLE}.")
            else:
                head = ("Image 1 is the exact opening frame: keep its characters, clothing, colours, composition and "
                        f"{LOOK_WORD} exactly as in Image 1. Style: {H3_STYLE}.")
            return (f"{head}\n\n{visual}\n\n{cuts} Everything "
                    "moves at normal real-time speed with real weight and follow-through: no slow motion, never "
                    "frozen, no morphing. No on-screen text, no captions, no logos, no subtitles.\n\n"
                    f"Sound: {sound} Natural diegetic sound only, synchronized with the action. No music, no score. "
                    "No speech, no voices, no narration.")[:7900]
        desc = f"{H3_STYLE}. {visual}" if visual.startswith("[Shot") else f"[Shot 1] {H3_STYLE}. {visual}"
        return ("For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully "
                f"referenced.\n\nintegrated_multimodal_description: {desc} Nobody speaks and there is no on-screen "
                f"text.\n\noverall_soundscape: {sound} No speech.\n\nnon_diegetic_music: N/A")

    def h3_fields(s):
        d = stored_prompts().get(s["id"])
        if d and d.get("src") == _director_src(s) and d.get("visual") and d.get("sound"):
            return d
        return template_fields(s)

    def h3_prompt(s, model, sheets=()):
        return format_h3_prompt(h3_fields(s), model, bool(s.get("members")), sheets)

    def director_brief(s):
        """Instructions for the Qwen3-VL-32B conditioner, used as a film director that looks at the start frame."""
        mem = members_of(s)
        shown = s["need"] / 24.0
        gen_s = h3_frames(s["need"]) / 24.0

        def line(i):
            return LINES[i]["text"] if 0 <= i < len(LINES) else "(nothing)"

        head = ("You are the director of a cinematic animated documentary that retells the Vietnamese legend of Son "
                "Tinh (the mountain spirit) and Thuy Tinh (the water spirit), set in Bronze Age Vietnam. Every frame "
                "is a hand-painted ink-wash and gouache illustration, never photorealistic and never 3D. A "
                "video model will animate your description, starting exactly from the attached image, and will also "
                "generate the sound. A narrator speaks over the film; the clip itself has no speech and no music.\n\n")
        if len(mem) == 1:
            _a, _b, i, pic, motion = mem[0]
            body = (f"Narration just before: {line(i - 1)}\nNarration over this clip: {line(i)}\n"
                    f"Narration right after: {line(i + 1)}\n"
                    f"Story intensity (1 calm - 5 violent battle): {LINES[i]['int']}\n"
                    f"The attached image shows: {pic.rstrip('. ')}.\nPlanned motion: {motion}\n"
                    f"Sound hints: {_sound_hint(i)}\n"
                    f"The clip is {gen_s:.0f} seconds long but the film shows only its first {shown:.1f} seconds, so "
                    f"the main action starts at once and reads clearly within {shown:.1f} seconds.\n\n"
                    "Write ONE continuous shot with no cuts, as 2 to 4 beats in time order, each beginning with its "
                    "time range, for example '0-2 s:'. ")
            form = "VISUAL: <80-150 words: the timed beats and the camera move>\n"
        else:
            rows = "\n".join(
                f"Shot {k + 1}, {a:.1f}-{a + b:.1f} s. Narration: \"{line(i)}\" Shows: "
                f"{'(the attached image) ' if k == 0 else ''}{pic.rstrip('. ')}. Planned motion: {motion}"
                for k, (a, b, i, pic, motion) in enumerate(mem))
            hints = _sound_hint(*[m[2] for m in mem])
            body = (f"Narration just before: {line(mem[0][2] - 1)}\n"
                    f"This clip is a sequence of {len(mem)} shots with hard cuts, {shown:.1f} seconds in total, cut "
                    f"to the narration:\n{rows}\nNarration right after: {line(mem[-1][2] + 1)}\n"
                    f"Story intensity (1 calm - 5 violent battle): {s['int']}\nSound hints: {hints}\n\n"
                    "Write one paragraph per shot. Each begins '[Shot k] a-b s:' with exactly the times above, then "
                    "the shot size and angle (wide, medium, close-up, low angle, overhead), then what happens. Shot "
                    "1 opens exactly on the attached image. Every later shot is a hard cut to a new angle in the "
                    "same story world; the video model has no picture for it, so describe everything it shows, and "
                    "repeat the look of every character that appears (hair, headdress, clothing, colours) so that "
                    "they stay the same person. ")
            form = "VISUAL: <one paragraph per shot, 40-80 words each>\n"
        _note = _fe_note(s)
        if _note:
            body += f"\nDirector revision note (follow strictly): {_note}\n"
        rules = ("The characters, animals and elements PERFORM clear, continuous, physically convincing full-body "
                 "actions that show this moment of the story (walking, turning, raising arms, striking drums, waves "
                 "rising and crashing, mountains lifting), not just hair moving or a slow drift. Give each shot one "
                 "camera move in plain film language (push in, pull out, pan, truck, tilt, crane, orbit, tracking "
                 "shot, handheld shake, or locked off) with its speed, matched to the intensity. Keep the people, "
                 "clothing, colours and hand-painted look of the image. No on-screen text; nobody speaks.\n\n"
                 "Answer in exactly this form and nothing else:\n" + form +
                 "SOUND: <2-4 sentences of vivid diegetic sound synchronized to the actions, in time order: "
                 "footsteps, cloth, water, wind, rain, thunder, drums, animals, a crowd murmuring without words>")
        return head + body + rules

    def parse_director(text, multi=False):
        """The director's answer -> {"visual", "sound"}; None if it does not have the two fields."""
        import re
        m = re.search(r"VISUAL\s*:\s*(.+?)\n\s*SOUND\s*:\s*(.+)", text.replace("*", ""), re.S | re.I)
        if not m:
            return None
        visual = re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", m.group(1))).strip()
        sound = re.split(r"\b(?:MUSIC|VISUAL|NOTE|NOTES)\s*:", " ".join(m.group(2).split()))[0].strip()
        if len(visual) < 120 or len(sound) < 20 or (multi and "[Shot 2]" not in visual):
            return None
        return {"visual": visual[:6000], "sound": sound[:900]}

    class GpuSampler:
        """Reads nvidia-smi every 2 s while a clip is generated: average compute use (%) and memory (MiB)."""
        def __init__(self):
            self.vals, self._stop = [], threading.Event()
            self._t = threading.Thread(target=self._run, daemon=True)

        def _run(self):
            while not self._stop.wait(2.0):
                out = sh(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"])
                try:
                    u, m = (float(x) for x in out.splitlines()[0].split(","))
                    self.vals.append((u, m))
                except Exception:
                    pass

        def __enter__(self):
            self._t.start()
            return self

        def __exit__(self, *exc):
            self._stop.set()
            self._t.join(timeout=5)

        def util(self):
            return round(sum(u for u, _ in self.vals) / len(self.vals)) if self.vals else None

    def encode_prompts(texts, model="wan5b"):
        """Text embeddings of the prompts, made once with the model's own UMT5 encoder and kept on the CPU, so the
        encoder never shares the GPU with the video transformer."""
        from diffusers import WanPipeline
        from transformers import AutoTokenizer, UMT5EncoderModel
        w14 = model == "wan14"
        cached = STORE.setdefault("embeds14" if w14 else "embeds", {})
        todo = [t for t in list(texts) + [NEGATIVE] if t not in cached]
        if todo:
            if w14:
                free_gpu("zimage", "tts", "vox", "video", "video_tr", "h3_gen", "h3_gen_model")
            p = snap("wan14") if w14 else (local_snap("wan5b") or snap("wan5b"))
            tok = AutoTokenizer.from_pretrained(p, subfolder="tokenizer")
            enc = UMT5EncoderModel.from_pretrained(p, subfolder="text_encoder", torch_dtype=torch.bfloat16,
                                                   device_map="cuda")
            tp = WanPipeline(tokenizer=tok, text_encoder=enc, vae=None, scheduler=None, transformer=None)
            with torch.inference_mode():
                for t in todo:
                    e, _ = tp.encode_prompt(t, do_classifier_free_guidance=False, device="cuda",
                                            max_sequence_length=512)
                    cached[t] = e.to("cpu")
            del tp, enc
            free_gpu("none")
        return cached

    def load_video_pipe():
        if "video" in STORE:
            return STORE["video"]
        free_gpu("zimage", "tts", "h3_gen", "h3_gen_model", "video14")
        from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanTransformer3DModel
        from transformers import AutoTokenizer
        p = local_snap("wan5b")
        if not p or not any((_P2(p) / "transformer").glob("*.safetensors")):
            raise RuntimeError("Chưa tải model Wan 5B: bấm nút ở bước 4 trước.")
        tok = AutoTokenizer.from_pretrained(p, subfolder="tokenizer")
        # bf16 VAE: about half the encode/decode time of fp32 on this card
        vae = AutoencoderKLWan.from_pretrained(p, subfolder="vae", torch_dtype=torch.bfloat16).to("cuda")
        tr = WanTransformer3DModel.from_pretrained(p, subfolder="transformer", torch_dtype=torch.bfloat16,
                                                   device_map="cuda")
        pipe = WanImageToVideoPipeline.from_pretrained(p, tokenizer=tok, text_encoder=None, vae=vae, transformer=tr,
                                                       torch_dtype=torch.bfloat16)
        pipe.set_progress_bar_config(disable=True)
        STORE["video"] = pipe
        STORE["video_tr"] = {"wan5b": tr}
        return pipe

    def use_transformer(pipe, model):
        """Put the base or the Turbo transformer into the pipeline (both stay on the GPU, about 10 GB each)."""
        trs = STORE.setdefault("video_tr", {"wan5b": pipe.transformer})
        if model not in trs:
            from diffusers import WanTransformer3DModel
            p = local_snap(model) or snap(model)
            trs[model] = WanTransformer3DModel.from_pretrained(p, subfolder="transformer", torch_dtype=torch.bfloat16,
                                                               device_map="cuda")
        pipe.transformer = trs[model]
        return trs[model]

    def set_cache(tr, threshold):
        """Turn First Block Cache on/off on a transformer. Returns a note if it could not be enabled."""
        cur = getattr(tr, "_avp_fbc", 0.0)
        if cur == threshold:
            return ""
        try:
            if cur:
                tr.disable_cache()
            if threshold:
                from diffusers import FirstBlockCacheConfig
                tr.enable_cache(FirstBlockCacheConfig(threshold=threshold))
            tr._avp_fbc = threshold
            return ""
        except Exception as e:
            tr._avp_fbc = 0.0
            return f"First Block Cache không bật được ({type(e).__name__}: {e}); chạy không cache."

    def _writer():
        if "writer" not in STORE:
            STORE["writer"] = ThreadPoolExecutor(max_workers=2)
            STORE["pending"] = []
        return STORE["writer"]

    def flush_writes():
        """Wait for the background encoders; raises if one failed."""
        pending, STORE["pending"] = STORE.get("pending", []), []
        for f in pending:
            f.result()

    def write_mp4(frames_u8, path, fps):
        import imageio_ffmpeg
        h, w = frames_u8[0].shape[:2]
        tmp = path.with_suffix(".part.mp4")
        gen = imageio_ffmpeg.write_frames(str(tmp), (w, h), fps=fps, codec="libx264", macro_block_size=1,
                                          output_params=["-crf", "14", "-preset", "medium"])
        gen.send(None)
        for f in frames_u8:
            gen.send(np.ascontiguousarray(f))
        gen.close()
        tmp.replace(path)          # a clip file only appears when it is complete

    def read_frames(path):
        cap = cv2.VideoCapture(str(path))
        out = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            out.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
        cap.release()
        return out

    # ---- Wan2.2 I2V A14B with the lightx2v 4-step LoRAs (realistic films; Apache-2.0)
    def load_wan14():
        """Both 14B experts in bf16 on the GPU (about 57 GB) with their LoRAs, the VAE in fp32. The prompts are
        encoded beforehand (encode_prompts), so the 11 GB text encoder is not loaded here."""
        if "video14" in STORE:
            return STORE["video14"]
        free_gpu("video", "video_tr", "zimage", "tts", "vox", "h3_gen", "h3_gen_model")
        from diffusers import (AutoencoderKLWan, FlowMatchEulerDiscreteScheduler, WanImageToVideoPipeline,
                               WanTransformer3DModel)
        from safetensors.torch import load_file
        from transformers import AutoTokenizer
        p = snap("wan14")
        tok = AutoTokenizer.from_pretrained(p, subfolder="tokenizer")
        vae = AutoencoderKLWan.from_pretrained(p, subfolder="vae", torch_dtype=torch.float32).to("cuda")
        # device_map="cuda" streams each weight file straight to the GPU (never through the 32 GB of RAM)
        tr = WanTransformer3DModel.from_pretrained(p, subfolder="transformer", torch_dtype=torch.bfloat16,
                                                   device_map="cuda")
        tr2 = WanTransformer3DModel.from_pretrained(p, subfolder="transformer_2", torch_dtype=torch.bfloat16,
                                                    device_map="cuda")
        pipe = WanImageToVideoPipeline.from_pretrained(p, tokenizer=tok, text_encoder=None, vae=vae, transformer=tr,
                                                       transformer_2=tr2, torch_dtype=torch.bfloat16)
        if getattr(pipe, "transformer_2", None) is None or pipe.config.boundary_ratio is None:
            raise RuntimeError("Wan2.2 A14B: pipeline thiếu transformer_2 hoặc boundary_ratio; diffusers đã đổi cấu trúc.")
        lora = _P2(snap("wan14_lora")) / WAN14_LORA_DIR
        # high-noise LoRA into `transformer`, low-noise LoRA into `transformer_2`
        pipe.load_lora_weights(load_file(str(lora / "high_noise_model.safetensors")), adapter_name="light_high")
        pipe.load_lora_weights(load_file(str(lora / "low_noise_model.safetensors")), adapter_name="light_low",
                               load_into_transformer_2=True)
        for _name, _tr in (("transformer", pipe.transformer), ("transformer_2", pipe.transformer_2)):
            if not any("lora" in _n.lower() for _n, _ in _tr.named_parameters()):
                raise RuntimeError(f"Wan2.2 A14B: LoRA 4 bước không vào được {_name}; không chạy bản 4 bước thiếu LoRA.")
        # The sampler of the lightx2v reference workflow: Euler, shift 5, evenly spaced sigmas before the shift. With
        # 4 steps the timesteps are 1000, 937, 833, 625: the first two are above the pipeline's boundary (900) and
        # run on the high-noise expert. (The scheduler's own spacing would give 1000, 910, 717, 24.)
        sch = FlowMatchEulerDiscreteScheduler(num_train_timesteps=1000, shift=5.0)
        _set = sch.set_timesteps

        def _even(num_inference_steps=None, device=None, **kw):
            if kw.get("sigmas") is None and kw.get("timesteps") is None:
                kw["sigmas"] = np.linspace(1.0, 0.0, int(num_inference_steps) + 1)[:-1]
            return _set(num_inference_steps, device=device, **kw)

        sch.set_timesteps = _even
        sch.set_timesteps(4)
        _ts = [round(float(_x)) for _x in sch.timesteps]
        if any(abs(_a - _b) > 2 for _a, _b in zip(_ts, (1000, 937.5, 833.3, 625))) or len(_ts) != 4:
            raise RuntimeError(f"Wan2.2 A14B: lịch 4 bước sai ({_ts}); cần 1000, 937, 833, 625.")
        pipe.scheduler = sch
        pipe.set_progress_bar_config(disable=True)
        STORE["video14"] = pipe
        return pipe

    def _wan14_frames(n24):
        """Frames to generate at 16 fps for a part that is n24 frames at 24 fps (4k+1: 121 -> 81, 49 -> 33)."""
        n = max(17, int(np.ceil((n24 - 1) * 16 / 24)) + 1)
        return min(81, n + (-(n - 1)) % 4)

    def write_mp4_24(frames_u8, path, n24):
        """Write a 16 fps clip as exactly n24 frames at 24 fps. "mci": motion-compensated interpolation (ffmpeg
        minterpolate); if that fails or the film asks for "dup": every second frame shown twice."""
        src = path.with_suffix(".src16.mp4")
        write_mp4(frames_u8, src, 16)
        tmp = path.with_suffix(".part.mp4")
        # minterpolate gives a few frames fewer than asked at the end of a clip: the last frame is held (tpad) so
        # that the file always has n24 frames, and the count is checked before the file takes its name
        filters = ["fps=24"] if FILM["interp"] == "dup" else [
            "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none", "fps=24"]
        err = ""
        for vf in filters:
            try:
                r = subprocess.run([FFMPEG, "-hide_banner", "-nostdin", "-y", "-loglevel", "error", "-i", str(src),
                                    "-vf", vf + ",tpad=stop_mode=clone:stop_duration=1", "-frames:v", str(n24), "-an",
                                    "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p",
                                    str(tmp)],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
                got = 0
                if r.returncode == 0 and tmp.exists():
                    cap = cv2.VideoCapture(str(tmp))
                    while cap.grab():
                        got += 1
                    cap.release()
                if got == n24:
                    tmp.replace(path)          # a clip file only appears when it is complete
                    src.unlink(missing_ok=True)
                    return
                err = r.stderr[-800:] or f"{got} khung thay vì {n24}"
            except Exception as e:             # timeout: fall through to the plain filter
                err = f"{type(e).__name__}: {e}"
        raise RuntimeError(f"không ghi được clip 24 khung/giây {path.name}: {err}")

    def _wan14_part(s, k, path, start, emb, mode):
        import time as _t
        steps = SPEED_MODES[mode][0]
        w_px, h_px = canvas_of(mode)
        n24 = s["parts"][k]
        pipe = load_wan14()
        t0 = _t.perf_counter()
        for attempt in (0, 1):
            try:
                with GpuSampler() as gs, torch.inference_mode():
                    frames = pipe(image=start, prompt_embeds=emb[video_prompt(s, k)].to("cuda", torch.bfloat16),
                                  negative_prompt_embeds=emb[NEGATIVE].to("cuda", torch.bfloat16),
                                  height=h_px, width=w_px, num_frames=_wan14_frames(n24),
                                  num_inference_steps=steps, guidance_scale=1.0, guidance_scale_2=1.0,
                                  generator=torch.Generator("cuda").manual_seed(clip_seed(s) + k),
                                  output_type="np").frames[0]
                break
            except torch.cuda.OutOfMemoryError:
                if attempt:
                    raise
                free_gpu("none")                  # drop cached blocks and try once more
        wall = _t.perf_counter() - t0
        u8 = [(np.clip(f, 0, 1) * 255).round().astype("uint8") for f in frames]
        if k + 1 < len(s["parts"]):
            STORE.setdefault("last_frames", {})[str(path)] = u8[-1]
        pool = _writer()
        # interpolation runs on the CPU behind the GPU: never let more than three finished clips wait in memory
        waiting = [f for f in STORE["pending"] if not f.done()]
        if len(waiting) >= 3:
            waiting[0].result()
        STORE["pending"].append(pool.submit(write_mp4_24, u8, path, n24))
        return path, wall, gs.util(), ""

    def make_clip_part(s, k, still_file, mode, emb):
        """Generate part k of shot s (part 0 from the start frame, later parts from the previous part's last
        frame). The MP4 is written on a background thread so the GPU starts the next clip at once.
        Returns (path, seconds of generation, average GPU use %, note)."""
        import time as _t
        steps, fbc, cfg_share, model = SPEED_MODES[mode][:4]
        path = part_path(s, k, still_file, mode)
        if path.exists():
            return path, 0.0, None, ""
        last = STORE.setdefault("last_frames", {})
        if k == 0:
            start = Image.open(still_file).convert("RGB")
        else:
            prev = part_path(s, k - 1, still_file, mode)
            if str(prev) not in last and not prev.exists():
                make_clip_part(s, k - 1, still_file, mode, emb)
            if str(prev) not in last:
                flush_writes()
                last[str(prev)] = read_frames(prev)[-1]
            start = Image.fromarray(last[str(prev)])
        if model == "wan14":
            return _wan14_part(s, k, path, ImageOps.fit(start, canvas_of(mode), Image.LANCZOS), emb, mode)
        start = ImageOps.fit(start, (CLIP_W, CLIP_H), Image.LANCZOS)
        pipe = load_video_pipe()
        note = set_cache(use_transformer(pipe, model), fbc)
        guidance = GUIDANCE if cfg_share > 0 else 1.0       # Turbo is CFG-distilled: one pass per step
        cut = max(1, int(round(steps * cfg_share))) if cfg_share > 0 else steps

        def _cfg_cut(p, i, t, kw):
            if i + 1 >= cut:
                p._guidance_scale = 1.0          # drop the unconditional pass for the remaining steps
            return kw

        t0 = _t.perf_counter()
        with GpuSampler() as gs, torch.inference_mode():
            frames = pipe(image=start, prompt_embeds=emb[video_prompt(s, k)].to("cuda", torch.bfloat16),
                          negative_prompt_embeds=emb[NEGATIVE].to("cuda", torch.bfloat16),
                          height=CLIP_H, width=CLIP_W, num_frames=s["parts"][k], num_inference_steps=steps,
                          guidance_scale=guidance, generator=torch.Generator("cuda").manual_seed(clip_seed(s) + k),
                          callback_on_step_end=_cfg_cut if cut < steps else None,
                          output_type="np").frames[0]
        wall = _t.perf_counter() - t0
        u8 = [(np.clip(f, 0, 1) * 255).round().astype("uint8") for f in frames]
        if k + 1 < len(s["parts"]):
            last[str(path)] = u8[-1]
        STORE["pending"].append(_writer().submit(write_mp4, u8, path, CLIP_FPS))
        return path, wall, gs.util(), note

    def shot_parts_on_disk(s, still_file, mode):
        return [part_path(s, k, still_file, mode) for k in range(len(parts_of(s, mode)))]

    # ---- MiniMax-H3 / Pika H3 Flex, in two phases because the 62 GB Qwen3-VL conditioner and the 62 GB
    # transformer do not fit the 96 GB card together and the machine has only 32 GB of RAM:
    #   A. conditioner alone on the GPU: encode every (prompt, start frame) once, keep the embeddings on disk;
    #   B. conditioner freed, transformer + VAEs on the GPU: generate the clips (video + synchronized audio).
    def _h3_split(model):
        import copy
        from diffusers import ModularPipeline
        from diffusers.modular_pipelines import SequentialPipelineBlocks
        repo, rev = MODELS[model]
        full = ModularPipeline.from_pretrained(repo, revision=rev, cache_dir=str(HF_CACHE),
                                               workflow="ref2va" if model == "pika_ref" else "fl2va")
        sub = full.blocks.sub_blocks
        heads = [k.split(".")[0] for k in sub]
        if "text_encoder" not in heads:
            raise RuntimeError(f"Không thấy bước text_encoder trong H3 ({list(sub)}); diffusers đã đổi cấu trúc.")
        enc = {k: copy.deepcopy(v) for k, v in sub.items() if k.split(".")[0] in ("before_encode", "text_encoder")}
        gen = {k: copy.deepcopy(v) for k, v in sub.items() if k.split(".")[0] != "text_encoder"}
        return (type(full), SequentialPipelineBlocks.from_blocks_dict(enc),
                SequentialPipelineBlocks.from_blocks_dict(gen), list(sub))

    def _h3_load(cls, blocks, model, names, dtype):
        repo, rev = MODELS[model]
        import io as _lio
        import logging as _lg
        from diffusers.utils import logging as _dlog
        p = cls(blocks=blocks, pretrained_model_name_or_path=repo, revision=rev, cache_dir=str(HF_CACHE))
        # load_components only logs a warning when a component fails: keep that warning for the error report
        _buf = _lio.StringIO()
        _hnd = _lg.StreamHandler(_buf)
        _hnd.setLevel(_lg.WARNING)
        _dlog.get_logger("diffusers").addHandler(_hnd)
        try:
            # device_map="cuda" streams each weight file straight to the GPU (never through the 32 GB of RAM)
            p.load_components(dtype=dtype, device_map={n: "cuda" for n in names}, revision=rev,
                              cache_dir=str(HF_CACHE))
        finally:
            _dlog.get_logger("diffusers").removeHandler(_hnd)
        missing = [n for n in names if getattr(p, n, None) is None]
        if missing:
            raise RuntimeError(f"H3: không nạp được {missing}. Cảnh báo của diffusers:\n{_buf.getvalue()[-4000:]}")
        return p

    def _h3_emb_path(s, still_file, mode):
        model = SPEED_MODES[mode][3]
        k = key_of(str(still_file.name), _prompt_of(s, mode), MODELS[model][1], canvas_of(mode), "emb2",
                   *_ref_sig(s, mode))
        return CACHE / "h3emb" / f"{s['id']}_{model}_{k}.pt"

    def _h3_image(still_file, mode):
        return ImageOps.fit(Image.open(still_file).convert("RGB"), canvas_of(mode), Image.LANCZOS)

    def _h3_source(s, still_file, mode):
        """What the clip starts from. fl2va: the start frame as a hard first frame. ref2va: the start frame and the
        character sheets as reference images (same pictures, same order, in both phases)."""
        if SPEED_MODES[mode][3] != "pika_ref":
            return {"image": _h3_image(still_file, mode)}
        from diffusers.modular_pipelines.pika_h3_flex import PikaH3FlexImageReference
        return {"references": [PikaH3FlexImageReference(image=_h3_image(still_file, mode))]
                + [PikaH3FlexImageReference(image=Image.open(f).convert("RGB")) for _c, _n, f in ref_sheets(s, mode)]}

    def _direct(enc, s, still):
        """One directed prompt from the Qwen3-VL-32B conditioner looking at the start frame (greedy decoding)."""
        tv, proc = enc.text_encoder, enc.processor
        img = ImageOps.fit(Image.open(still).convert("RGB"), (896, 504), Image.LANCZOS)
        msgs = [{"role": "user", "content": [{"type": "image", "image": img},
                                             {"type": "text", "text": director_brief(s)}]}]
        inp = proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True, return_dict=True,
                                       return_tensors="pt")
        inp = {k: (v.to(tv.device, tv.dtype) if k.startswith("pixel_") else v.to(tv.device)) if hasattr(v, "to")
               else v for k, v in inp.items()}
        n_shots = len(s.get("members") or [0])
        out = tv.generate(**inp, max_new_tokens=380 + 170 * (n_shots - 1), do_sample=False,
                          repetition_penalty=1.05)
        return proc.batch_decode(out[:, inp["input_ids"].shape[1]:], skip_special_tokens=True)[0]

    def h3_run(todo, still_file_of, mode, progress=None, deadline=None, on_clip=None, direct=True, status=None):
        """Make the H3 clips of the units in `todo` (skips those on disk). Returns (made, note).
        With `direct`, units without a written prompt first get one from the conditioner (saved to
        avp_full/h3_prompts.json; its "visual" and "sound" can be edited by hand and are then used as they are)."""
        import time as _clock
        model = SPEED_MODES[mode][3]
        steps = SPEED_MODES[mode][0]
        w_px, h_px = canvas_of(mode)
        prompts = dict(stored_prompts())
        need_dir = [s for s in todo if direct and (prompts.get(s["id"], {}).get("src") != _director_src(s))]
        todo = [s for s in todo if s in need_dir or not part_path(s, 0, still_file_of(s), mode).exists()]
        if not todo:
            return 0, ""
        ref = model == "pika_ref"
        if ref and not any(sheet_path(c).exists() for c in CHARACTERS):
            STORE["h3_note"] = ("Chưa có bảng nhân vật (bước 3b): chế độ THAM CHIẾU lần này chỉ dùng tranh khởi "
                                "đầu, nhân vật không được khóa. ")
        free_gpu("video", "video14", "video_tr", "zimage", "tts", "vox", "embeds", "embeds14")
        t0 = _clock.perf_counter()
        if status:
            status(f"Tải model {MODELS[model][0]} (lần đầu khoảng 150 GB)...")
        snap(model)                                   # about 150 GB the first time (a few minutes on molab)
        dl_s = _clock.perf_counter() - t0
        cls, enc_b, gen_b, names = _h3_split(model)
        (CACHE / "h3emb").mkdir(parents=True, exist_ok=True)

        # phase A: direct, then encode
        need_emb = [s for s in todo if s in need_dir or not _h3_emb_path(s, still_file_of(s), mode).exists()]
        n_dir, n_bad = 0, 0
        if need_emb:
            free_gpu("h3_gen", "h3_gen_model")
            enc = _h3_load(cls, enc_b, model, ["text_encoder"], torch.bfloat16)
            with torch.inference_mode():
                for k, s in enumerate(need_dir):
                    if deadline and _clock.time() > deadline:
                        # out of time while writing prompts: the units not reached wait for the next run
                        late = {x["id"] for x in need_dir[k:]}
                        todo = [x for x in todo if x["id"] not in late]
                        break
                    if status:
                        status(f"Đạo diễn viết kịch bản {s['id']} ({k + 1}/{len(need_dir)})...")
                    try:
                        raw = _direct(enc, s, still_file_of(s))
                    except Exception as e:            # e.g. the encoder was loaded without its generation head
                        raw = f"(director failed: {type(e).__name__}: {e})"
                        STORE["h3_note"] = "Đạo diễn AI không chạy được (xem `raw` trong h3_prompts.json). "
                    fields = parse_director(raw, bool(s.get("members")))
                    n_dir += 1
                    n_bad += fields is None
                    prompts[s["id"]] = {"src": _director_src(s), "by": "director" if fields else "script",
                                        **(fields or template_fields(s)), "raw": raw}
                    (WORK / "h3_prompts.json").write_text(json.dumps(prompts, ensure_ascii=False, indent=1),
                                                          encoding="utf-8")
                need_emb = [s for s in todo if not _h3_emb_path(s, still_file_of(s), mode).exists()]
                for k, s in enumerate(need_emb):
                    if status:
                        status(f"Mã hóa kịch bản + tranh {s['id']} ({k + 1}/{len(need_emb)})...")
                    # ref2va needs num_frames already here (its setup step has no default)
                    o = enc(prompt=_prompt_of(s, mode), height=h_px, width=w_px,
                            output=["prompt_embeds", "text_token_tags"], **_h3_source(s, still_file_of(s), mode),
                            **({"num_frames": min(parts_of(s, mode)[0], 360)} if ref else {}))
                    torch.save({k2: v.detach().to("cpu") for k2, v in o.items()},
                               _h3_emb_path(s, still_file_of(s), mode))
            del enc
            free_gpu("none")
        todo = [s for s in todo if not part_path(s, 0, still_file_of(s), mode).exists()]
        if status:
            status(f"Nạp model video {MODELS[model][0]}..." if todo else "Xong.")
        note_dir = ""
        if n_dir:
            note_dir = f"Đạo diễn đã viết {n_dir} kịch bản" + (f" ({n_bad} không dùng được, lấy theo kịch bản gốc)"
                                                               if n_bad else "") + ". "

        # phase B
        if not todo:
            return 0, note_dir + STORE.pop("h3_note", "")
        if STORE.get("h3_gen_model") != model or "h3_gen" not in STORE:
            free_gpu("h3_gen")
            gen = _h3_load(cls, gen_b, model, ["transformer_ref" if ref else "transformer", "vae", "audio_vae"],
                           {"vae": torch.float32, "audio_vae": torch.float32, "default": torch.bfloat16})
            if model != "h3":
                repo, rev = MODELS[model]
                # with only transformer_ref loaded the ref2va adapter goes there; the flag makes a wrong setup fail
                # loudly instead of loading into the wrong transformer
                gen.load_lora_weights(repo, weight_name=("ref2va" if ref else "fl2va") + "/adapter.safetensors",
                                      revision=rev, cache_dir=str(HF_CACHE),
                                      **({"load_into_transformer_ref": True} if ref else {}))
            STORE["h3_gen"], STORE["h3_gen_model"] = gen, model
        gen = STORE["h3_gen"]
        made = 0
        for s in todo:
            if deadline and _clock.time() > deadline:
                flush_writes()
                return made, note_dir + "Hết thời gian của lần chạy này: bấm lại để làm tiếp (clip đã xong được giữ)."
            still = still_file_of(s)
            path = part_path(s, 0, still, mode)
            nf = parts_of(s, mode)[0]
            e = torch.load(_h3_emb_path(s, still, mode))
            extra = {"num_inference_steps": steps} if model == "h3" else {}
            torch.cuda.reset_peak_memory_stats()
            t1 = _clock.perf_counter()
            for attempt in (0, 1):
                try:
                    with GpuSampler() as gs, torch.inference_mode():
                        # num_frames: the pipeline accepts 120-360 and snaps up to 17n+5 (360 -> 362).
                        # text_token_tags stays on the CPU: the layout step builds its index tensors there.
                        r = gen(**_h3_source(s, still, mode), height=h_px, width=w_px, num_frames=min(nf, 360),
                                prompt_embeds=e["prompt_embeds"].to("cuda"),
                                text_token_tags=e["text_token_tags"].to("cpu"),
                                generator=torch.Generator("cuda").manual_seed(clip_seed(s)), output_type="np",
                                output=["videos", "audio", "sampling_rate"], **extra)
                    break
                except torch.OutOfMemoryError:
                    if attempt:
                        raise
                    free_gpu("none")                  # drop cached blocks and try once more
                    STORE["h3_note"] = "Một clip thiếu VRAM ở lần thử đầu, đã thử lại. "
            wall = _clock.perf_counter() - t1
            v = r["videos"][0] if isinstance(r["videos"], (list, tuple)) else r["videos"]
            if hasattr(v, "detach"):
                v = v.detach().float().cpu().numpy()
            v = np.asarray(v)
            if v.ndim == 5:
                v = v[0]
            if v.dtype != np.uint8:
                v = (np.clip(v, 0, 1) * 255).round().astype("uint8")
            u8 = list(v)
            a = r.get("audio")
            if a is not None:
                a = a.detach().float().cpu().numpy() if hasattr(a, "detach") else np.asarray(a)
                a = a.reshape(-1, a.shape[-1]).T if a.ndim >= 2 else a        # (1, 2, n) -> (samples, channels)
                sf.write(path.with_suffix(".wav"), np.clip(a, -1, 1), int(r.get("sampling_rate") or 32000),
                         subtype="FLOAT")
            STORE["pending"].append(_writer().submit(write_mp4, u8, path, 24))
            made += 1
            if on_clip:
                on_clip(s, nf, wall, gs.util(), torch.cuda.max_memory_allocated() / 2**30)
            if progress:
                progress.update()
        flush_writes()
        return made, (f"Tải model mất {dl_s:.0f} s. " if dl_s > 30 else "") + note_dir + STORE.pop("h3_note", "")

    def clip_in_use(s, still_file, modes=None):
        """The clip the film uses for a unit: (part files, model, its soundtrack or None), or None when there is
        none. `modes`: speed modes in order of preference. A clip made in this session and one brought back from
        an earlier session (step 0e) can both exist: the newer file wins."""
        made = None
        for m in (modes or list(SPEED_MODES)):
            ps = shot_parts_on_disk(s, still_file, m)
            if all(f.exists() for f in ps):
                w = ps[0].with_suffix(".wav")
                made = (ps, SPEED_MODES[m][3], w if SPEED_MODES[m][3] in H3_MODELS and w.exists() else None)
                break
        lib = lib_clip(s["id"])
        if lib and (made is None or lib[0].stat().st_mtime > max(f.stat().st_mtime for f in made[0])):
            return [lib[0]], lib[2].get("model") or "earlier", lib[1]
        return made

    def clip_audio_files(s, still_file):
        """The scene sound of a unit's clip, if the clip in use has one (H3 clips come with sound)."""
        got = clip_in_use(s, still_file)
        return got[2] if got else None

    _writer()
    return (clip_audio_files, clip_in_use, clip_seed, encode_prompts, flush_writes, h3_fields, h3_prompt, h3_run,
            make_clip_part, parts_of, read_frames, shot_parts_on_disk, video_prompt)


@app.cell
def _(budget_in, CLIP_FPS, CLIPS, clips_btn, director_cb, encode_prompts, error_report, fe_clip_btn, FILM,
      flush_writes, FRONTEND_CFG, gpu_line, h3_fields, H3_MODELS, h3_run, json, lib_clip, log_event, make_clip_part,
      mo, parts_of, read_json, redo_btn, redo_in, scene_pick, shot_parts_on_disk, shots, SPEED_MODES, steps_pick,
      still_path, test_btn, time, torch, units, UPLOAD, video_prompt, WORK):
    # ---------------------------------------------------------------- 5. clips
    _by = {s["id"]: s for s in shots}              # start frames are always looked up by shot
    _steps = steps_pick.value                      # speed-mode name
    _is_h3 = SPEED_MODES[_steps][3] in H3_MODELS
    # what the run log stores as "mode" (JSON turns tuples into lists; the Wan entries keep their old 4 values)
    _cfg = list(SPEED_MODES[_steps][:4]) + ([list(SPEED_MODES[_steps][4])] if _is_h3 else [])

    def _units_of(ids):
        """Units named directly, or containing a shot with that id (L08 -> the sequence that holds L08)."""
        return [u for u in units if u["id"] in ids or any(m["id"] in ids for m in u.get("members", []))]

    def _still_file(s):
        return still_path(_by, s["still_id"])

    def _done(s):
        # made in this session in the selected mode, or brought back from an earlier session (step 0e)
        return _still_file(s).exists() and (all(p.exists() for p in shot_parts_on_disk(s, _still_file(s), _steps))
                                            or lib_clip(s["id"]) is not None)

    _msg, _rows, _prev = "", [], []
    if redo_btn.value and redo_in.value.strip():
        _ids = [x.strip().upper() for x in redo_in.value.replace(";", ",").split(",") if x.strip()]
        _ids = [u["id"] for u in _units_of({i if i[:1] in "LS" else "L" + i for i in _ids})]
        _c = read_json(WORK / "clip_redo.json", {})
        for _i in _ids:
            _c[_i] = int(_c.get(_i, 0)) + 1
        (WORK / "clip_redo.json").write_text(json.dumps(_c), encoding="utf-8")
        _msg = (f"Đã đổi seed cho {', '.join(_ids)}: bấm 5b để tạo lại." if _ids
                else "Không tìm thấy mã cảnh nào trong ô vừa gõ.")

    _run = None
    if fe_clip_btn.value:
        _fp = FRONTEND_CFG["plan"]
        _dir_targets = set(_fp["director_ids"])
        if _dir_targets and (WORK / "h3_prompts.json").exists():
            _hp = read_json(WORK / "h3_prompts.json", {})
            for _u in _units_of(_dir_targets):
                _hp.pop(_u["id"], None)
            (WORK / "h3_prompts.json").write_text(json.dumps(_hp, ensure_ascii=False, indent=1), encoding="utf-8")
        _want_ids = set(_fp["clip_ids"]) | _dir_targets
        if _fp["want_all_clips"]:
            _run = [s for s in units if not _done(s)]
        elif _want_ids:
            _run = _units_of(_want_ids)
        else:
            _run = (_units_of(set(FILM["test_ids"])) or units[:3])[:3]
    elif test_btn.value:
        _run = (_units_of(set(FILM["test_ids"])) or units[:3])[:3]
    elif clips_btn.value:
        _run = [s for s in units if not _done(s)]
    if _run is not None:
        _missing_stills = [s["id"] for s in _run if not _still_file(s).exists()]
        mo.stop(bool(_missing_stills), mo.md(f"**Thiếu tranh khởi đầu cho:** {', '.join(_missing_stills)}. "
                                             "Làm bước 3 trước."))
        _deadline = time.time() + 60 * float(budget_in.value)

        def _on_clip(s, nf, wall, util, vram):
            log_event(stage="clip", shot=s["id"], part=0, frames=nf, mode=_cfg, wall_s=round(wall, 1),
                      peak_vram_gib=round(vram, 1), gpu_util=util)
            _rows.append(f"| {s['id']} | {nf} | {wall:.0f} s | {vram:.1f} GiB | "
                         f"{'' if util is None else str(util) + ' %'} |")
            _prev.append(s)

        try:
            if _is_h3:
                with mo.status.progress_bar(total=len(_run), title="Đang tạo clip H3", show_eta=True,
                                            show_rate=True) as _bar:
                    _n, _note = h3_run(_run, _still_file, _steps, progress=_bar, deadline=_deadline,
                                       on_clip=_on_clip, direct=director_cb.value,
                                       status=lambda t: _bar.update(increment=0, subtitle=t))
                _msg += _note
            else:
                _emb = encode_prompts([video_prompt(s, _k) for s in _run for _k in range(len(s["parts"]))],
                                      SPEED_MODES[_steps][3])
                with mo.status.progress_bar(total=sum(len(s["parts"]) for s in _run), title="Đang tạo clip",
                                            show_eta=True, show_rate=True) as _bar:
                    for _s in _run:
                        if time.time() > _deadline:
                            _msg = "Hết thời gian của lần chạy này: bấm 5b lần nữa để làm tiếp (clip đã xong được giữ)."
                            break
                        for _k in range(len(_s["parts"])):
                            torch.cuda.reset_peak_memory_stats()
                            _p, _wall, _util, _note = make_clip_part(_s, _k, _still_file(_s), _steps, _emb)
                            if _note and _note not in _msg:
                                _msg += _note + " "
                            if _wall:
                                _vram = torch.cuda.max_memory_allocated() / 2**30
                                log_event(stage="clip", shot=_s["id"], part=_k, frames=_s["parts"][_k], mode=_cfg,
                                          wall_s=round(_wall, 1), peak_vram_gib=round(_vram, 1), gpu_util=_util)
                                _rows.append(f"| {_s['id']} p{_k} | {_s['parts'][_k]} | {_wall:.0f} s | {_vram:.1f} GiB "
                                             f"| {'' if _util is None else str(_util) + ' %'} |")
                            _bar.update()
                        _prev.append(_s)
                flush_writes()
        except Exception:
            mo.stop(True, error_report("clips"))

    # measured speed -> projection for everything still missing
    _log = [r for r in (json.loads(x) for x in (WORK / "run_log.jsonl").read_text(encoding="utf-8").splitlines()
                        if x.strip()) if r.get("stage") == "clip" and r.get("mode") == _cfg] \
        if (WORK / "run_log.jsonl").exists() else []
    _spf = (sum(r["wall_s"] for r in _log) / sum(r["frames"] for r in _log)) if _log else None
    _utils = [r["gpu_util"] for r in _log if r.get("gpu_util") is not None]
    _left = [s for s in units if not _done(s)]
    _left_frames = sum(sum(parts_of(s, _steps)) for s in _left)
    if _spf:
        _u = f", GPU bận trung bình **{sum(_utils) / len(_utils):.0f} %**" if _utils else ""
        _proj = (f"Chế độ *{_steps}*: đo được **{_spf:.2f} giây cho mỗi khung hình** ({_spf * 121 / 60:.1f} phút cho "
                 f"một clip 5 giây){_u}. Còn {len(_left)} cảnh / {_left_frames} khung: ước tính "
                 f"**{_spf * _left_frames / 3600:.1f} giờ GPU**.")
    else:
        _proj = "Chưa có số đo cho chế độ này: bấm **5a** trước."
    _vids = []
    _show = (_prev or (_units_of(set(FILM["test_ids"])) or units[:3]))[-3:]
    for _s in _show:
        _f = shot_parts_on_disk(_s, _still_file(_s), _steps)[0]
        if _f.exists():
            _items = [mo.md(f"**{_s['id']}**"), mo.video(src=_f.read_bytes(), controls=True, loop=True, width=420)]
            if _f.with_suffix(".wav").exists():
                _items.append(mo.audio(src=_f.with_suffix(".wav").read_bytes()))
            if _is_h3:
                _fd = h3_fields(_s)
                _items.append(mo.accordion({
                    f"Kịch bản ({'đạo diễn AI' if _fd.get('by') == 'director' else 'theo kịch bản gốc'})":
                        mo.md(f"```text\n{_fd['visual']}\n\nSOUND: {_fd['sound']}\n```")}))
            _vids.append(mo.vstack(_items))
    _ = (CLIPS, CLIP_FPS, UPLOAD)
    mo.vstack([
        mo.md("## 5. Clip chuyển động\n\nMặc định là **H3 PIKA 6 bước, 768p** (MiniMax-H3 + Pika H3 Flex: hình "
              "1344×768, 24 khung/giây, kèm âm thanh khớp hình). Lần đầu tự tải khoảng 150 GB, rồi **đạo diễn AI** "
              "(Qwen3-VL-32B) nhìn từng tranh và viết kịch bản hành động theo từng giây, góc máy và âm thanh; kịch "
              "bản lưu ở `avp_full/h3_prompts.json`, sửa tay hai mục `visual` và `sound` được (bản sửa được dùng "
              "nguyên văn).\n\n**Cách thử nhanh nhất:** chọn *NHÁP 480p*, bấm **5a** để xem chuyển động và nghe "
              "tiếng của 3 cảnh khó (Thủy Tinh trong bão, lũ tràn đồng, Sơn Tinh nâng núi). Thử cả hai *cách dựng*: "
              "*từng cảnh* (mỗi cảnh neo vào tranh đã duyệt) và *phân đoạn liền mạch* (nhiều cảnh trong một clip, "
              "nhân vật và tiếng nối liền qua các lần cắt, nhưng các cảnh sau cảnh đầu do H3 tự vẽ theo mô tả). "
              "Ưng cách nào thì đổi sang *768p* và bấm **5b**; mỗi lần bấm chạy tối đa số phút đã chọn, rồi bấm "
              "lại để làm tiếp. Clip xong được lưu ngay, không mất khi ô bị dừng."),
        mo.hstack([steps_pick, budget_in]), scene_pick, director_cb,
        mo.hstack([fe_clip_btn, test_btn, clips_btn] if FRONTEND_CFG["active"] else [test_btn, clips_btn], wrap=True),
        mo.hstack([redo_in, redo_btn]),
        mo.md(_msg), mo.md(_proj),
        mo.md(f"Đã xong **{len(units) - len(_left)}/{len(units)}** clip ({len(shots)} cảnh). GPU: `{gpu_line()}`"),
        mo.md("| Clip | Khung | Thời gian | VRAM đỉnh | GPU bận |\n|---|---|---|---|---|\n" + "\n".join(_rows))
        if _rows else mo.md(""),
        mo.hstack(_vids, wrap=True) if _vids else mo.md(""),
        mo.md("Khi xem: nét tranh có còn là tranh vẽ (không thành phim 3D), mặt/tay/con vật có méo không, chuyển động "
              "có đúng câu chuyện không. Cảnh nào hỏng thì gõ mã vào ô *Làm lại clip*."),
    ])
    return


@app.cell
def _(np):
    # ---------------------------------------------------------------- sound synthesis (numpy only, own work)
    SR = 48000

    def _rng(seed):
        return np.random.default_rng(seed)

    def noise(n, seed, shape):
        x = _rng(seed).standard_normal(n)
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(n, 1.0 / SR)
        y = np.fft.irfft(X * shape(f), n)
        return (y / (np.max(np.abs(y)) + 1e-9)).astype(np.float32)

    def band(lo, hi, slope=2.0):
        def g(f):
            f = np.maximum(f, 1e-3)
            return 1.0 / np.sqrt(1.0 + (lo / f) ** (2 * slope)) / np.sqrt(1.0 + (f / hi) ** (2 * slope))
        return g

    def pink_band(lo, hi):
        b = band(lo, hi)
        return lambda f: b(f) / np.sqrt(np.maximum(f, 20.0))

    def lfo(n, rate_hz, seed, depth=0.5):
        m = noise(n, seed, band(rate_hz / 4, rate_hz, 1.0))
        m = (m - m.min()) / (m.max() - m.min() + 1e-9)
        return (1.0 - depth + depth * m).astype(np.float32)

    def env(n, attack, release):
        a, r = min(int(attack * SR), n), int(release * SR)
        e = np.ones(n, np.float32)
        e[:a] = np.linspace(0, 1, a, dtype=np.float32) ** 2
        r = min(r, n - a)
        if r > 0:
            e[-r:] *= np.linspace(1, 0, r, dtype=np.float32) ** 2
        return e

    def stereo(left, right=None):
        return np.stack([left, left if right is None else right], axis=1).astype(np.float32)

    def place(dst, src, at_s, gain=1.0, pan=0.0):
        i = int(at_s * SR)
        if i >= len(dst) or i < 0:
            return
        m = min(len(src), len(dst) - i)
        if src.ndim == 1:
            dst[i:i + m, 0] += src[:m] * gain * (1 - max(0.0, pan))
            dst[i:i + m, 1] += src[:m] * gain * (1 + min(0.0, pan))
        else:
            dst[i:i + m] += src[:m] * gain

    def lowpass(x, cut=1800.0):
        X = np.fft.rfft(x, axis=0)
        f = np.fft.rfftfreq(len(x), 1.0 / SR)
        return np.fft.irfft(X / np.sqrt(1.0 + (f / cut) ** 8)[:, None], len(x), axis=0).astype(np.float32)

    # ---- music
    PENTA = [0, 3, 5, 7, 10]

    def hz(root, step):
        return root * 2.0 ** (step / 12.0)

    def pluck(freq, seconds, seed, bright=0.5):
        n = int(seconds * SR)
        t = np.arange(n) / SR
        ph = _rng(seed).uniform(0, 2 * np.pi, 6)
        x = np.zeros(n)
        for k in range(1, 6):
            if freq * k > 1800:
                break
            x += (bright ** (k - 1)) / k * np.sin(2 * np.pi * freq * k * t + ph[k]) * np.exp(-t * (0.55 + 0.45 * k))
        return (x * env(n, 0.006, min(1.0, seconds / 3))).astype(np.float32)

    def flute(freq, seconds, seed, glide=0.0):
        """Soft flute-like tone; glide > 0 bends into the note from below (like a monochord slide)."""
        n = int(seconds * SR)
        t = np.arange(n) / SR
        bend = 1.0 - glide * np.exp(-t * 3.0)
        vib = 1.0 + 0.0035 * np.sin(2 * np.pi * 4.6 * t) * np.clip(t / 1.2, 0, 1)
        ph = 2 * np.pi * np.cumsum(freq * vib * bend) / SR
        tone = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph)
        breath = noise(n, seed, band(freq * 1.2, min(1800.0, freq * 3), 1.0)) * 0.05
        return ((tone + breath) * env(n, min(0.9, seconds / 3), min(1.6, seconds / 2))).astype(np.float32)

    def drone(freqs, seconds, seed):
        n = int(seconds * SR)
        t = np.arange(n) / SR
        x = np.zeros(n, np.float32)
        for k, f in enumerate(freqs):
            for d in (-0.35, 0.0, 0.4):
                x += (np.sin(2 * np.pi * (f + d) * t + k) * (0.5 + 0.5 * np.sin(2 * np.pi * (0.03 + 0.01 * k) * t + d))
                      ).astype(np.float32) * (0.35, 1.0, 0.6)[k % 3]
        return x * lfo(n, 0.1, seed, 0.3)

    def low_drum(seconds=1.6, f0=62.0, seed=1):
        n = int(seconds * SR)
        t = np.arange(n) / SR
        sweep = f0 * (1.0 + 0.9 * np.exp(-t * 28))
        body = np.sin(2 * np.pi * np.cumsum(sweep) / SR) * np.exp(-t * 4.2)
        skin = noise(n, seed, band(90, 900, 1.0)) * np.exp(-t * 30) * 0.5
        return (body + skin).astype(np.float32)

    # section -> root Hz, octave of the melody tones, colour, (min, max) seconds between tones, drum period (0=none)
    SECTION_MUSIC = {1: (110.00, 1, "flute", (7.0, 11.0), 3.2), 2: (146.83, 1, "flute", (5.5, 9.0), 0.0),
                     3: (164.81, 1, "pluck", (3.0, 5.0), 0.0), 4: (110.00, 1, "flute", (6.0, 9.0), 1.6),
                     5: (130.81, 2, "pluck", (6.0, 10.0), 0.0), 6: (174.61, 1, "pluck", (4.0, 7.0), 0.0),
                     7: (146.83, 0, "flute", (7.0, 11.0), 3.6)}

    def music_bed(section, seconds):
        root, octave, colour, (g_lo, g_hi), drum = (SECTION_MUSIC.get(section)
                                                    or SECTION_MUSIC[(section - 1) % len(SECTION_MUSIC) + 1])
        r = _rng(1000 + section)
        n = int(seconds * SR)
        out = np.zeros((n, 2), np.float32)
        d = drone([root / 2, root, root * 1.5], seconds, 2000 + section)
        out += stereo(d, np.roll(d, 480)) * (0.42 if drum else 0.34)
        t, last = 2.0, None
        while t < seconds - 4:
            step = int(r.choice([x for x in PENTA if x != last]))
            last = step
            f = hz(root * 2 ** octave, step)
            if colour == "flute":
                place(out, flute(f, float(r.uniform(4.5, 7.0)), int(r.integers(1, 10**6)), glide=0.03), t, 0.20,
                      float(r.uniform(-0.25, 0.25)))
            else:
                place(out, pluck(f, 6.0, int(r.integers(1, 10**6)), 0.45), t, 0.42, float(r.uniform(-0.3, 0.3)))
            t += float(r.uniform(g_lo, g_hi))
        if drum:
            t, k = 0.5, 0
            while t < seconds - 2:
                place(out, low_drum(1.6, 58.0, 30 + k), t, (0.36 if k % 2 == 0 else 0.22) * (1.15 if drum < 2 else 0.8))
                t += drum
                k += 1
        return lowpass(out) * env(n, 2.0, 2.0)[:, None]

    # ---- ambience and effects
    def crackle(n, seed, per_s=9.0):
        """A wood fire: sparse sharp ticks of different sizes over a soft low roar."""
        r = _rng(seed)
        x = np.zeros(n, np.float32)
        k = max(1, int(n / SR * per_s))
        at = r.integers(0, max(1, n - 400), k)
        x[at] = (r.uniform(0.15, 1.0, k) ** 3 * r.choice([-1.0, 1.0], k)).astype(np.float32)
        t = np.arange(360) / SR
        tick = (np.exp(-t * 900.0) * np.sin(2 * np.pi * 2600.0 * t)).astype(np.float32)
        y = np.convolve(x, tick)[:n]
        y = y / (np.max(np.abs(y)) + 1e-9)
        roar = noise(n, seed + 3, pink_band(90, 700)) * lfo(n, 0.7, seed + 5, 0.5)
        return (0.8 * y + 0.35 * roar).astype(np.float32)

    def drips(n, seed, every_s=2.6):
        """Single drops of water in a large stone room, each with a short ringing tail."""
        r = _rng(seed)
        out = np.zeros(n, np.float32)
        m = int(0.5 * SR)
        t = np.arange(m) / SR
        at = r.uniform(0.5, every_s * 1.6)
        while at * SR < n - m:
            f = r.uniform(900.0, 1700.0)
            d = (np.sin(2 * np.pi * (f + 500.0 * np.exp(-t * 60.0)) * t) * np.exp(-t * 14.0)).astype(np.float32)
            i = int(at * SR)
            out[i:i + m] += d * r.uniform(0.3, 1.0)
            at += r.uniform(every_s * 0.5, every_s * 1.7)
        return out

    def surf(n, seed):
        """Waves on a shore: a slow swell of broad noise (one wave every 7 s or so) over a steady low wash."""
        t = np.arange(n) / SR
        ph = _rng(seed).uniform(0, 2 * np.pi)
        swell_ = (0.5 - 0.5 * np.cos(2 * np.pi * t / 7.3 + ph)) ** 2.2
        wash = noise(n, seed + 1, band(250, 5200, 1.0)) * (0.12 + 0.88 * swell_)
        low = noise(n, seed + 2, pink_band(40, 420)) * lfo(n, 0.15, seed + 4, 0.5)
        return (0.75 * wash + 0.55 * low).astype(np.float32)

    def ambience_bed(seconds, kind, seed):
        """Background sound of a section. kind: "rain" (river, wind and rain), "outdoor" (river and wind),
        "wind", "indoor" (a faint low room tone), "cave" (room tone, dripping water, a fire), "sea" (waves and
        wind), "hall" (room tone and a hearth) or "none" (silence)."""
        n = int(seconds * SR)
        if kind == "none":
            return np.zeros((n, 2), np.float32)
        if kind in ("cave", "sea", "hall"):
            out = []
            for ch in (0, 1):
                tone = 0.25 * noise(n, seed + 60 + ch, pink_band(35, 320)) * lfo(n, 0.05, seed + 70 + ch, 0.2)
                if kind == "cave":
                    x = tone + 0.22 * drips(n, seed + 100 + ch) + 0.16 * crackle(n, seed + 110 + ch, 6.0)
                elif kind == "hall":
                    x = 0.8 * tone + 0.3 * crackle(n, seed + 120 + ch, 10.0)
                else:
                    wind_ = noise(n, seed + 20 + ch, band(350, 2600, 1.0)) * lfo(n, 0.12, seed + 30 + ch, 0.8) ** 2
                    x = 0.9 * surf(n, seed + 130 + ch) + 0.25 * wind_
                out.append(x)
            return stereo(out[0], out[1]) * env(n, 1.5, 1.5)[:, None]
        out = []
        for ch in (0, 1):
            river = noise(n, seed + ch, pink_band(60, 900)) * lfo(n, 0.25, seed + 10 + ch, 0.35)
            wind = noise(n, seed + 20 + ch, band(350, 2600, 1.0)) * lfo(n, 0.12, seed + 30 + ch, 0.8) ** 2
            if kind == "indoor":
                x = 0.25 * noise(n, seed + 60 + ch, pink_band(40, 400)) * lfo(n, 0.05, seed + 70 + ch, 0.15)
            elif kind == "wind":
                x = 0.9 * wind + 0.2 * noise(n, seed + 80 + ch, pink_band(80, 500)) * lfo(n, 0.07, seed + 90 + ch, 0.6)
            else:
                x = 0.9 * river + 0.35 * wind
            if kind == "rain":
                x = x + 0.75 * noise(n, seed + 40 + ch, pink_band(900, 6500)) * lfo(n, 0.5, seed + 50 + ch, 0.3)
            out.append(x)
        return stereo(out[0], out[1]) * env(n, 1.5, 1.5)[:, None]

    def thunder(seconds=4.5, seed=7, distant=False):
        n = int(seconds * SR)
        t = np.arange(n) / SR
        out = []
        for ch in (0, 1):
            x = noise(n, seed + ch, pink_band(35, 320 if distant else 420))
            x = x * np.exp(-t * (0.9 if distant else 1.1)) * (1.0 + 0.6 * np.sin(2 * np.pi * 1.7 * t + ch) * np.exp(-t * 0.7))
            if not distant:
                x = x + noise(n, seed + 10 + ch, band(180, 3200, 1.0)) * np.exp(-t * 9.0) * 0.55
            out.append(x * env(n, 0.15 if distant else 0.01, 0.8))
        return stereo(out[0], out[1])

    def rain(seconds=4.0, seed=21):
        n = int(seconds * SR)
        out = []
        for ch in (0, 1):
            hiss = noise(n, seed + ch, pink_band(900, 6500)) * lfo(n, 2.0, seed + 5 + ch, 0.25)
            patter = noise(n, seed + 9 + ch, band(400, 2400, 1.0)) * lfo(n, 6.0, seed + 12 + ch, 0.6) ** 2
            out.append((0.7 * hiss + 0.5 * patter) * env(n, seconds * 0.3, seconds * 0.5))
        return stereo(out[0], out[1])

    def wind(seconds=4.0, seed=31):
        n = int(seconds * SR)
        t = np.arange(n) / SR
        out = []
        for ch in (0, 1):
            a = noise(n, seed + ch, band(250, 900, 1.5))
            b = noise(n, seed + 3 + ch, band(700, 2400, 1.5))
            sweep = 0.5 - 0.5 * np.cos(2 * np.pi * t / seconds)
            out.append(((1 - sweep) * a + sweep * b) * sweep ** 1.5)
        return stereo(out[0], out[1])

    def water(seconds=4.0, seed=41, receding=False):
        n = int(seconds * SR)
        t = np.arange(n) / SR
        out = []
        for ch in (0, 1):
            low = noise(n, seed + ch, pink_band(40, 500)) * lfo(n, 1.2, seed + 4 + ch, 0.5)
            wash = noise(n, seed + 8 + ch, band(600, 5000, 1.0)) * lfo(n, 0.9, seed + 11 + ch, 0.8) ** 2
            shape = np.exp(-t * 0.8) if receding else np.sin(np.pi * np.clip(t / seconds, 0, 1)) ** 1.3
            out.append((low + 0.45 * wash) * shape * env(n, 0.3, 0.8))
        return stereo(out[0], out[1])

    def bronze_drum(seconds=3.0, seed=51, hits=(0.0,)):
        n = int(seconds * SR)
        out = np.zeros((n, 2), np.float32)
        one_n = int(2.6 * SR)
        t = np.arange(one_n) / SR
        parts = [(98.0, 0.7, 2.2), (151.0, 0.7, 2.8), (233.0, 0.6, 3.4), (347.0, 0.45, 4.2), (512.0, 0.3, 5.5),
                 (771.0, 0.15, 7.0)]
        one = sum(a * np.sin(2 * np.pi * f * t + i) * np.exp(-t * d) for i, (f, a, d) in enumerate(parts))
        one = one + noise(one_n, seed, band(80, 1500, 1.0)) * np.exp(-t * 40) * 0.6
        one = (one * env(one_n, 0.001, 0.3)).astype(np.float32)
        for k, h in enumerate(hits):
            place(out, one, h, 1.0 if k == 0 else 0.75, 0.15 * (-1) ** k)
        return out

    def swell(seconds=2.6, root=146.83, seed=61):
        n = int(seconds * SR)
        t = np.arange(n) / SR
        x = np.zeros(n, np.float32)
        for k, (st, a) in enumerate([(0, 0.6), (7, 0.8), (12, 0.7), (19, 0.35)]):
            f = hz(root, st)
            x += (a * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * (f * 2.003) * t + k))).astype(np.float32)
        x += noise(n, seed, band(2500, 8000, 1.0)) * 0.10
        y = x * np.sin(np.pi * np.clip(t / seconds, 0, 1) ** 0.8) ** 2
        return stereo(y, np.roll(y, 300))

    def impact(seconds=1.6, seed=81, low=52.0, grit=0.5):
        """A heavy blow: a low thump that drops in pitch, with a short burst of debris."""
        n = int(seconds * SR)
        t = np.arange(n) / SR
        out = []
        for ch in (0, 1):
            thump = np.sin(2 * np.pi * (low + 40.0 * np.exp(-t * 18.0)) * t + ch) * np.exp(-t * 5.5)
            deb = noise(n, seed + ch, band(180, 3800, 1.0)) * np.exp(-t * 11.0) * grit
            out.append((thump + deb) * env(n, 0.002, min(0.6, seconds / 2)))
        return stereo(out[0], out[1])

    def stone_grind(seconds=3.6, seed=83):
        """A great slab of rock dragged over rock: a low rumble with a slow gritty scrape."""
        n = int(seconds * SR)
        out = []
        for ch in (0, 1):
            rum = noise(n, seed + ch, pink_band(28, 240))
            scrape = noise(n, seed + 5 + ch, band(250, 1700, 1.0)) * lfo(n, 11.0, seed + 9 + ch, 0.85)
            out.append((rum + 0.45 * scrape) * env(n, 0.5, 0.9))
        return stereo(out[0], out[1])

    def hiss(seconds=2.4, seed=85):
        """Something hot plunged into water: a bright hiss that dies away."""
        n = int(seconds * SR)
        t = np.arange(n) / SR
        out = [noise(n, seed + ch, band(2600, 11000, 1.0)) * np.exp(-t * 1.9) * env(n, 0.01, 0.6) for ch in (0, 1)]
        return stereo(out[0], out[1])

    def fire(seconds=4.5, seed=87):
        n = int(seconds * SR)
        return stereo(crackle(n, seed, 14.0), crackle(n, seed + 1, 14.0)) * env(n, 0.4, 1.2)[:, None]

    def low_pulse(seconds=2.6, seed=89):
        """Two slow, very low hits, like a heartbeat in a large room: tension without music."""
        n = int(seconds * SR)
        out = np.zeros((n, 2), np.float32)
        one = impact(1.3, seed, low=38.0, grit=0.05)
        place(out, one, 0.0, 1.0)
        place(out, one, 0.42, 0.7)
        return out

    def mixdown(*parts):
        n = max(int(at * SR) + len(x) for x, at, g in parts)
        out = np.zeros((n, 2), np.float32)
        for x, at, g in parts:
            i = int(at * SR)
            out[i:i + len(x)] += x * g
        return out

    def _peak(x, p=0.9):
        return (x / (np.max(np.abs(x)) + 1e-9) * p).astype(np.float32)

    # name -> (builder, gain dB relative to the effects bus, offset s)
    SFX = {
        "thunder_close": (lambda: _peak(thunder(4.5, 7)), 0.0, 0.05),
        "thunder_distant": (lambda: _peak(thunder(4.0, 17, distant=True)), -3.0, 0.05),
        "thunder_rain": (lambda: _peak(mixdown((thunder(4.5, 27), 0.0, 1.0), (rain(4.5, 23), 0.4, 0.45))), -1.0, 0.0),
        "rain_burst": (lambda: _peak(rain(3.5, 21)), -5.0, 0.0),
        "wind_rain": (lambda: _peak(mixdown((wind(3.5, 31), 0.0, 1.0), (rain(3.5, 25), 0.3, 0.35))), -3.0, 0.0),
        "flood_surge": (lambda: _peak(water(3.5, 41)), -2.0, 0.0),
        "water_recede": (lambda: _peak(water(3.5, 45, receding=True)), -4.0, 0.0),
        "bronze_drum": (lambda: _peak(bronze_drum(3.0, 51)), -1.0, 0.1),
        "drums_distant": (lambda: _peak(bronze_drum(4.2, 53, hits=(0.0, 0.7, 1.4))), -5.0, 0.0),
        "rumble": (lambda: _peak(lowpass(thunder(4.0, 71, distant=True), 400.0)), -2.0, 0.0),
        "swell_title": (lambda: _peak(swell(3.4, 146.83, 61)), -6.0, 0.0),
        "swell_short": (lambda: _peak(swell(1.9, 146.83, 63)), -8.0, 0.0),
        "swell_low": (lambda: _peak(swell(2.2, 110.0, 65)), -8.0, -0.4),
        # effects for stories set in caves, on ships and at sea
        "fire_crackle": (lambda: _peak(fire(4.5, 87)), -9.0, 0.0),
        "stone_grind": (lambda: _peak(stone_grind(3.6, 83)), -2.0, 0.0),
        "heavy_thud": (lambda: _peak(impact(1.6, 81)), -1.0, 0.05),
        "wood_crash": (lambda: _peak(mixdown((impact(1.2, 91, low=70.0, grit=0.9), 0.0, 1.0),
                                             (impact(0.9, 93, low=95.0, grit=1.0), 0.22, 0.7),
                                             (impact(0.8, 95, low=120.0, grit=1.0), 0.41, 0.5))), -2.0, 0.0),
        "steam_hiss": (lambda: _peak(hiss(2.4, 85)), -4.0, 0.0),
        "wave_crash": (lambda: _peak(mixdown((impact(1.8, 97, low=44.0, grit=0.2), 0.0, 0.8),
                                             (water(4.2, 99), 0.05, 1.0))), -2.0, 0.0),
        "sea_wash": (lambda: _peak(water(4.5, 101, receding=True)), -6.0, 0.0),
        "wind_gust": (lambda: _peak(wind(4.0, 33)), -5.0, 0.0),
        "low_pulse": (lambda: _peak(low_pulse(2.6, 89)), -3.0, 0.0),
    }
    return SFX, SR, ambience_bed, music_bed, stereo


@app.cell
def _(AUDIO, FILM, free_gpu, HF_CACHE, key_of, lib_score, LINES, MODELS, np, read_json, run_ffmpeg, sf, snap, torch):
    # ---------------------------------------------------------------- score functions (MiniMax Music 3)
    # One instrumental cue per section of the film, written from a brief of its mood. The model has no
    # "instrumental" switch and refuses empty lyrics: the documented way is lyrics made of structure tags only plus
    # "instrumental, no vocals" in the description. Whether that always avoids singing is not verified: listen to
    # every cue (step 6a plays them) and re-compose a section that has a voice in it.
    SCORE = AUDIO / "score"
    SCORE.mkdir(parents=True, exist_ok=True)
    SCORE_LYRICS = "[intro]\n[instrumental]\n[outro]"
    SCORE_STYLE = ("Instrumental film score, no vocals, no singing, no choir, no spoken words. Vietnamese traditional "
                   "instruments with a small orchestra: dan bau monochord, dan tranh zither, bamboo flute, bronze "
                   "gongs and deep frame drums over low strings. Cinematic, recorded in a large hall, wide stereo.")
    SCORE_BRIEF = {
        1: "Slow and ominous. A low drone, sparse bending monochord notes, distant bronze drum hits in the rain; "
           "something is coming up the river. About 60 BPM, minor key.",
        2: "Stately court music: plucked zither and soft gongs in a measured ceremonial pulse, curious and slightly "
           "tense as two rivals arrive. About 76 BPM.",
        3: "Urgent and bright: a fast plucked zither ostinato, a bamboo flute melody, hand drums driving forward like "
           "a procession hurrying at dawn. About 120 BPM.",
        4: "Epic battle: pounding war drums and bronze gongs, low strings swelling in waves, flute cries over the "
           "storm; relentless, then exhausted and falling away at the end. About 132 BPM, minor key.",
        5: "Quiet and reflective: a solo monochord over a soft string pad, like an old scholar remembering; unhurried "
           "and intimate. About 66 BPM.",
        6: "Warm and resolute: a simple rising theme on zither and strings over steady work-song drums, the patience "
           "of people rebuilding their dikes every year; hopeful without triumph. About 84 BPM, major key.",
        7: "The opening returns: the low drone and sparse monochord in the rain, now with the warm theme faintly "
           "underneath; it ends on one bronze drum hit that rings out. About 60 BPM.",
    }

    if FILM["score_style"]:
        SCORE_STYLE = FILM["score_style"]
    if FILM["score_brief"] or not FILM["is_base"]:        # another film never borrows this film's music briefs
        SCORE_BRIEF = dict(FILM["score_brief"])

    def section_spans(narration):
        tl = narration["timeline"]
        spans, total = [], narration["total_s"]
        for sec in sorted({ln["sec"] for ln in LINES}):
            idx = [i for i, ln in enumerate(LINES) if ln["sec"] == sec]
            a = 0.0 if idx[0] == 0 else tl[idx[0]]["start"] - 0.8
            b = total if idx[-1] == len(LINES) - 1 else tl[idx[-1] + 1]["start"] - 0.8
            spans.append((sec, a, b))
        return spans

    def _score_seed(sec):
        return 7000 + sec + 1009 * int(read_json(SCORE / "redo.json", {}).get(str(sec), 0))

    def score_path(sec, seconds):
        # the length is rounded to 5 s so that a small change of the narration does not throw the music away
        k = key_of(SCORE_STYLE, SCORE_BRIEF.get(sec, ""), SCORE_LYRICS, 5 * round(seconds / 5), _score_seed(sec),
                   MODELS["music3"][1])
        return SCORE / f"sec{sec}_{k}.wav"

    def score_files(narration):
        """{section: (file, its length in s, the length the section needs)} for the cues that exist."""
        out = {}
        for sec, a, b in section_spans(narration):
            f = score_path(sec, b - a + 2.0)
            if not f.exists():
                f = lib_score(sec)              # composed in an earlier session and brought back (step 0e)
            if f is not None and f.exists():
                out[sec] = (f, sf.info(str(f)).duration, b - a + 2.0)
        return out

    def make_score(narration, only=None):
        # `only`: sections asked for by number are composed again; otherwise only sections that have no cue at all
        todo = [(sec, b - a + 2.0) for sec, a, b in section_spans(narration)
                if sec in SCORE_BRIEF and (only is None or sec in only) and not score_path(sec, b - a + 2.0).exists()
                and (only is not None or lib_score(sec) is None)]
        if not todo:
            return 0
        free_gpu("video", "video14", "video_tr", "zimage", "tts", "vox", "embeds", "embeds14", "h3_gen", "h3_gen_model")
        from diffusers import ModularPipeline
        repo, rev = MODELS["music3"]
        snap("music3")
        pipe = ModularPipeline.from_pretrained(repo, revision=rev, cache_dir=str(HF_CACHE))
        # one component at a time, each moved to the GPU before the next is read: the 17 GB language model and the
        # 10 GB transformer never sit in the 32 GB of RAM together
        for name in list(pipe.pretrained_component_names):
            pipe.load_components(names=[name], dtype=torch.bfloat16, revision=rev, cache_dir=str(HF_CACHE))
            part = getattr(pipe, name, None)
            if isinstance(part, torch.nn.Module):
                part.to("cuda")
        missing = [x for x in ("language_model", "rvq_depth_decoder", "condition_encoder", "transformer", "vocoder")
                   if getattr(pipe, x, None) is None]
        if missing:         # load_components only logs a warning when a component fails
            raise RuntimeError(f"Music 3: không nạp được {missing} (xem log ở trên ô).")
        try:
            for sec, seconds in todo:
                with torch.inference_mode():
                    audio = pipe(prompt=f"{SCORE_STYLE} {SCORE_BRIEF[sec]}", lyrics=SCORE_LYRICS,
                                 audio_duration=float(min(360.0, seconds)),
                                 generator=torch.Generator("cuda").manual_seed(_score_seed(sec)), output="audios")
                a = audio.detach().float().cpu().numpy() if hasattr(audio, "detach") else np.asarray(audio, np.float32)
                a = a.reshape(-1, a.shape[-1]).T                      # (batch, channels, samples) -> (samples, ch)
                f = score_path(sec, seconds)
                sf.write(f, np.clip(a, -1, 1), int(pipe.sampling_rate), subtype="PCM_24")
                # a small file for the listening check in the notebook
                run_ffmpeg(["-i", f, "-ac", 1, "-ar", 16000, "-c:a", "pcm_s16le", f.with_suffix(".preview.wav")])
        finally:
            del pipe
            free_gpu("none")
        return len(todo)

    return SCORE, make_score, score_files, section_spans


@app.cell
def _(AUDIO, FFMPEG, FILM, LINES, MUSIC_UPLOAD, SFX, SR, ambience_bed, json, loudness, music_bed, np, run_ffmpeg,
      section_spans, sf, shots, stereo, subprocess):
    # ---------------------------------------------------------------- mixing functions
    def _decode(path):
        """Any audio file -> 48 kHz stereo float32 (ffmpeg's resampler)."""
        r = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                           capture_output=True)
        return np.frombuffer(r.stdout, np.float32).reshape(-1, 2)

    def _read_any(path, seconds):
        """Decode an uploaded music file to 48 kHz stereo float32 and loop it to `seconds`."""
        x = _decode(path)
        if len(x) == 0:
            raise RuntimeError(f"could not decode {path.name}")
        n = int(seconds * SR)
        reps = int(np.ceil(n / len(x)))
        return np.tile(x, (reps, 1))[:n].copy()

    def _fade(x, sec_in, sec_out):
        n = len(x)
        e = np.ones(n, np.float32)
        a, b = min(n, int(sec_in * SR)), min(n, int(sec_out * SR))
        if a:
            e[:a] = np.linspace(0, 1, a)
        if b:
            e[-b:] *= np.linspace(1, 0, b)
        return x * e[:, None]

    def _lufs(x, name):
        p = AUDIO / f"_{name}.wav"
        sf.write(p, np.clip(x, -1, 1), SR, subtype="FLOAT")
        return loudness(p)["I"]

    def _set_level(x, name, target):
        """Bring a bus to `target` LUFS. A silent bus (a film without effects, a section without background sound)
        stays silent instead of being divided by nothing."""
        if float(np.max(np.abs(x))) < 1e-6:
            return x
        now = _lufs(x, name)
        if not np.isfinite(now) or now < -69.0:
            return x
        return x * 10 ** ((target - now) / 20)

    def _own_effect(name):
        """An effect file of this film's own -> (stereo float32 at most 15 s long peaking at 0.9, level dB, offset s)."""
        e = FILM["sfx"].get(name)
        if not e or not e["file"]:
            return None
        x = _decode(e["file"])[: 15 * SR].copy()
        if len(x) < SR // 20:
            return None
        return (x / (float(np.max(np.abs(x))) + 1e-9) * 0.9).astype(np.float32), e["gain"], e["offset"]

    def h3_bed(n, clip_audio):
        """The H3 soundtracks laid on the timeline. Each clip's sound starts with its picture and runs half a
        second past the cut while fading out, under the fade-in of the next one, so the scene sound never drops
        to silence at a cut. The model's output level varies from clip to clip, so every clip is brought to a
        level set by the story intensity of its shot (1 = quiet, 5 = loud; 2 dB per step)."""
        bed = np.zeros((n, 2), np.float32)
        used = 0
        for start_s, dur_s, wav, inten in clip_audio:
            x = _decode(wav)[: int((dur_s + 0.5) * SR)].copy()
            if len(x) < SR // 4:
                continue
            rms = float(np.sqrt(np.mean(x ** 2)))
            if rms > 1e-5:
                x *= min(8.0, 0.05 * 10 ** ((inten - 3) * 2.0 / 20) / rms)        # at most +18 dB
            a, r = min(len(x) // 3, int(0.12 * SR)), min(len(x) // 2, int(0.5 * SR))
            x[:a] *= np.linspace(0, 1, a, dtype=np.float32)[:, None]
            x[-r:] *= np.linspace(1, 0, r, dtype=np.float32)[:, None] ** 2
            i0 = int(max(0.0, start_s) * SR)
            m = max(0, min(len(x), n - i0))
            bed[i0:i0 + m] += x[:m]
            used += 1
        return bed, used

    def build_mix(narration, amb_mode="synth", clip_audio=(), score=None):
        """`score`: {section: music file} composed by the music model; your own uploads come first, sections without
        either get the synthesised bed."""
        total = narration["total_s"]
        n = int(np.ceil(total * SR))
        voice = sf.read(narration["wav"], dtype="float32")[0]
        voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
        v2 = stereo(voice)
        spans = section_spans(narration)
        uploads = sorted([p for p in MUSIC_UPLOAD.iterdir() if p.suffix.lower() in (".wav", ".mp3", ".flac", ".ogg",
                                                                                     ".m4a")])
        by_sec = {int(p.stem[3:]): p for p in uploads if p.stem.lower().startswith("sec") and p.stem[3:].isdigit()}
        music = np.zeros((n, 2), np.float32)
        amb = np.zeros((n, 2), np.float32)
        music_src = "tự tổng hợp"
        whole = bool(uploads and not by_sec)
        score = {} if whole else dict(score or {})
        n_up = n_score = 0
        if whole:                           # one file for the whole episode
            music = _fade(_read_any(uploads[0], total), 2.0, 4.0)
            music_src = f"file tải lên: {uploads[0].name}"
        for sec, a, b in spans:
            seg_n = int((b - a + 2.0) * SR)
            i0 = int(max(0.0, a - 1.0) * SR)
            if not whole:
                src = by_sec.get(sec) or score.get(sec)
                bed = _read_any(src, b - a + 2.0) if src else music_bed(sec, b - a + 2.0)
                bed = _fade(bed[:seg_n], 2.0, 2.0)
                m = min(seg_n, n - i0)
                music[i0:i0 + m] += bed[:m]
                n_up += sec in by_sec
                n_score += sec not in by_sec and sec in score
            amb_seg = ambience_bed(b - a + 2.0, FILM["ambience"].get(sec, "none"), 300 + sec * 7)[:seg_n]
            m = min(seg_n, n - i0)
            amb[i0:i0 + m] += amb_seg[:m]
        if n_up or n_score:
            music_src = ", ".join(x for x in (f"file tải lên ({n_up} phần)" if n_up else "",
                                              f"MiniMax Music 3 ({n_score} phần)" if n_score else "",
                                              "tự tổng hợp cho phần còn lại" if n_up + n_score < len(spans) else "")
                                  if x)
        # effects at the start of their lines; a title swell on the title card
        fx = np.zeros((n, 2), np.float32)
        placed, unknown = [], []
        tl = narration["timeline"]
        last_at = -9.0
        for i, ln in enumerate(LINES):
            for name in ln["sfx"]:
                if name in SFX:
                    build, gain_db, off = SFX[name]
                else:
                    own = _own_effect(name)
                    if own is None:             # a name this notebook cannot make and the film sent no file for
                        unknown.append(name)
                        continue
                    build, gain_db, off = (lambda x=own[0]: x), own[1], own[2]
                at = (0.15 if i == 0 else tl[i]["start"] + off)
                if name.startswith("swell_title"):
                    at = tl[i]["end"] + 0.1
                if name.startswith("swell_low") or name.startswith("swell_short"):
                    at = max(0.0, tl[i]["start"] - 0.9)
                if at - last_at < 1.2 and not name.startswith("swell"):
                    at = last_at + 1.2
                x = build() * 10 ** (gain_db / 20)
                i0 = int(at * SR)
                m = max(0, min(len(x), n - i0))
                fx[i0:i0 + m] += x[:m]
                placed.append((round(at, 2), name))
                last_at = at
        # levels relative to the voice (EBU R128): music 20 LU under, ambience 31 LU under, effects 9 LU under
        lv = _lufs(v2, "voice")
        music = _set_level(music, "music", lv - min(30.0, max(12.0, FILM.get("music_lu", 20.0))))
        amb = _set_level(amb, "amb", lv - min(40.0, max(12.0, FILM["amb_lu"])))
        fx = _set_level(fx, "fx", lv - 9.0)
        # H3's own synchronized soundtrack (rain on the roofs in the shot, the drums being struck, the flood...):
        # 17 LU under the voice and ducked with the music; in "h3" mode it replaces the synthetic ambience and
        # effects, in "both" mode those stay but quieter
        h3, h3_used = (h3_bed(n, clip_audio) if amb_mode in ("both", "h3") and clip_audio
                       else (np.zeros((n, 2), np.float32), 0))
        if h3_used:
            h3 = _set_level(h3, "h3", lv - 17.0)
            if amb_mode == "h3":
                amb *= 0.0
                fx *= 0.0
            else:
                amb *= 10 ** (-6 / 20)
                fx *= 10 ** (-5 / 20)
        # ducking: music and ambience dip 7 dB while the voice speaks (80 ms attack, 600 ms release)
        hop = int(0.01 * SR)
        e = np.sqrt(np.convolve(voice ** 2, np.ones(hop * 3) / (hop * 3), mode="same"))[::hop]
        active = (e > 10 ** (-38 / 20)).astype(np.float32)
        g = np.ones_like(active)
        cur = 1.0
        duck = 10 ** (-7 / 20)
        for k, a_ in enumerate(active):
            target = duck if a_ else 1.0
            coef = 0.12 if target < cur else 0.016
            cur = cur + (target - cur) * coef
            g[k] = cur
        g = np.interp(np.arange(n) / hop, np.arange(len(g)), g).astype(np.float32)[:, None]
        mix = v2 + (music + amb) * g + fx + h3 * np.sqrt(g)       # the scene sound dips less than the music
        # stems, taken before the final loudness pass: for vertical cut-downs, dubbed versions and remixes
        _st = AUDIO / "stems"
        _st.mkdir(exist_ok=True)
        # "effects" is the background sound and the placed effects; "scene" is the sound that came with the clips,
        # kept apart so the studio can rebuild it when clips change
        _fxs, _scene = amb * g + fx, h3 * np.sqrt(g)
        for _name, _x in (("voice", v2), ("music", music * g), ("effects", _fxs), ("scene", _scene),
                          ("mix_no_music", v2 + _fxs + _scene)):
            sf.write(_st / f"{_name}.wav", np.clip(_x, -1, 1), SR, subtype="PCM_24")
        mix_path = AUDIO / "mix_float.wav"
        sf.write(mix_path, mix, SR, subtype="FLOAT")
        m = loudness(mix_path)
        dst = AUDIO / "mix.wav"
        af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['I']}:measured_TP={m['TP']}:measured_LRA={m['LRA']}:"
              f"measured_thresh={m['thresh']}:offset={m['offset']}:linear=true,"
              "aresample=192000,alimiter=limit=0.71:attack=1:release=60:level=false,aresample=48000")
        run_ffmpeg(["-i", mix_path, "-af", af, "-ar", SR, "-ac", 2, "-c:a", "pcm_s24le", dst])
        after = loudness(dst)
        info = {"mix": str(dst), "loudness": after, "music": music_src, "sfx": placed,
                "sfx_unknown": sorted(set(unknown)), "ambience": {str(k): v for k, v in FILM["ambience"].items()},
                "voice_lufs": lv, "sections": spans, "h3_sound_shots": h3_used, "amb_mode": amb_mode,
                "narr_wav": narration["wav"], "narr_total": round(total, 3)}
        (AUDIO / "mix.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        return info

    _ = shots
    return (build_mix,)


@app.cell
def _(AUDIO, MUSIC_UPLOAD, SCORE, SECTION_NAMES, amb_pick, build_mix, clip_audio_files, error_report, json,
      make_score, mo, music_pick, narration, read_json, score_btn, score_files, score_redo_in, shots, sound_btn,
      still_path, time, units):
    # ---------------------------------------------------------------- 6. sound
    mo.stop(narration is None, mo.md("## 6. Âm thanh\n\n_Làm bước 1 trước._"))
    mix_info = None
    _by = {s["id"]: s for s in shots}
    _clip_audio = []
    for _s in units:
        _w = clip_audio_files(_s, still_path(_by, _s["still_id"]))
        if _w is not None:
            _clip_audio.append((_s["start"], _s["frames"] / 24.0, _w, _s["int"]))
    _score_msg = ""
    if score_btn.value:
        _redo = sorted({int(x) for x in score_redo_in.value.replace(";", ",").split(",") if x.strip().isdigit()})
        if _redo:
            _c = read_json(SCORE / "redo.json", {})
            for _i in _redo:
                _c[str(_i)] = int(_c.get(str(_i), 0)) + 1
            (SCORE / "redo.json").write_text(json.dumps(_c), encoding="utf-8")
        try:
            _t0 = time.perf_counter()
            with mo.status.spinner(title="Đang soạn nhạc từng phần (lần đầu tải khoảng 29 GB)..."):
                _n = make_score(narration, only=set(_redo) if _redo else None)
            _score_msg = f"Đã soạn {_n} phần nhạc trong {time.perf_counter() - _t0:.0f} s."
        except Exception:
            mo.stop(True, error_report("score"))
    _score = score_files(narration) if music_pick.value == "model" else {}
    if sound_btn.value:
        try:
            with mo.status.spinner(title="Đang tổng hợp nhạc, tiếng môi trường, hiệu ứng và trộn..."):
                mix_info = build_mix(narration, amb_pick.value, _clip_audio, {_k: _v[0] for _k, _v in _score.items()})
        except Exception:
            mo.stop(True, error_report("sound"))
    elif (AUDIO / "mix.json").exists():
        mix_info = read_json(AUDIO / "mix.json", None)
        # a mix made for the other narrator (or an older script) does not fit this timeline
        if mix_info and (mix_info.get("narr_wav") != narration["wav"]
                         or abs(mix_info.get("narr_total", -1) - narration["total_s"]) > 0.01):
            mix_info = None
    if mix_info:
        _l = mix_info["loudness"]
        _out = mo.vstack([
            mo.md(f"Trộn xong: **{_l['I']:.1f} LUFS**, đỉnh thật **{_l['TP']:.1f} dBTP**, LRA {_l['LRA']:.1f}. "
                  f"Nhạc: {mix_info['music']}. {len(mix_info['sfx'])} hiệu ứng tổng hợp, "
                  f"{mix_info.get('h3_sound_shots', 0)} cảnh dùng tiếng H3 khớp hình."),
            mo.audio(src=open(mix_info["mix"], "rb").read()),
        ])
    else:
        _out = mo.md("_Chưa trộn._")
    mo.vstack([
        mo.md("## 6. Âm thanh\n\nNhạc nền mỗi phần, tiếng sông/mưa, trống đồng, sấm, lũ… được tổng hợp bằng code "
              "(không bản quyền bên thứ ba). Nhạc tự tổng hợp nghe đơn giản; muốn nhạc hay hơn thì tải nhạc của bạn "
              f"vào `{MUSIC_UPLOAD.name}/`: một file cho cả tập, hoặc `sec1.mp3` … `sec7.mp3` cho từng phần (nhạc "
              "từ YouTube Audio Library được phép dùng trong video bật kiếm tiền). Giọng đọc luôn rõ: nhạc tự hạ "
              f"7 dB khi có lời.\n\nClip H3 có sẵn tiếng khớp hình (mưa, sấm, trống, nước lũ đúng lúc trong cảnh): "
              f"hiện có **{len(_clip_audio)}/{len(units)}** clip có tiếng H3. Mỗi clip được chỉnh về mức to theo "
              "độ căng của cảnh và nối chồng nửa giây qua chỗ cắt. Làm lại bước này sau khi tạo thêm clip."),
        mo.md("**6a. Nhạc nền bằng model (tùy chọn, thử nghiệm).** MiniMax Music 3 soạn một đoạn nhạc không lời "
              "cho từng phần theo tâm trạng của phần đó (nhạc cụ dân tộc Việt + dàn nhạc nhỏ). Model không có nút "
              "\"không lời\" riêng nên **hãy nghe từng đoạn**: đoạn nào có giọng hát thì gõ số phần để soạn lại. "
              "Đoạn ngắn hơn phần của nó sẽ được lặp lại. Phần chưa có nhạc model dùng nhạc tổng hợp."),
        music_pick, mo.hstack([score_redo_in, score_btn]), mo.md(_score_msg),
        mo.hstack([mo.vstack([
            mo.md(f"**Phần {_k}: {SECTION_NAMES.get(_k, '')}** · {_v[1]:.0f} s / cần {_v[2]:.0f} s"),
            mo.audio(src=open(_v[0].with_suffix(".preview.wav"), "rb").read())
            if _v[0].with_suffix(".preview.wav").exists() else mo.md("_(không có bản nghe thử)_")])
            for _k, _v in sorted(_score.items())], wrap=True) if _score else mo.md(""),
        amb_pick, sound_btn, _out,
    ])
    return (mix_info,)


@app.cell
def _(AI_DISCLOSURE, CLIP_FPS, CRF, cv2, FFMPEG, FILM, FONT_BOLD, FONT_SUB, FONT_TITLE, FPS, Image, ImageDraw,
      ImageEnhance, ImageFilter, ImageFont, json, LINES, np, OUT, PUNCT, read_frames, run_ffmpeg, SECTION_NAMES,
      SOURCES, subprocess, SUBTITLE, TITLE, TITLE_AFTER_LINE, torch, VID_H, VID_W, VIDEO_TITLE):
    # ---------------------------------------------------------------- subtitles, title, thumbnail, render functions
    import re as _re

    def wrap_cue(text, width=42):
        """A subtitle as at most two lines of `width` characters, broken after punctuation or before a joining
        word when one is near the middle (Netflix timed-text style guide: 42 characters per line, two lines)."""
        # A no-break space (U+00A0) inside the text joins words that must stay on one line (a Vietnamese compound
        # such as "đứa trẻ", a name): the text is only ever broken at ordinary spaces.
        if len(text) <= width:
            return text.replace("\u00a0", " ")
        words, best = [w for w in text.split(" ") if w], None
        joiners = ("and", "but", "or", "when", "where", "who", "that", "with", "to", "và", "nhưng", "khi", "mà", "rồi")
        # words that belong to what follows them: a line never ends on one of these
        clingy = ("a", "an", "the", "of", "in", "on", "at", "to", "for", "with", "from", "by", "into", "his", "her",
                  "its", "their", "my", "your", "our", "and", "or", "but", "is", "was", "are", "were", "it", "he",
                  "she", "they", "we", "i", "not", "no", "every", "that", "this", "as", "if", "would", "could",
                  "một", "các", "những", "của", "ở", "và", "là", "thì", "cho", "với", "từ", "trong", "trên", "dưới",
                  "không", "đã", "sẽ", "đang", "rất", "cái", "con", "người", "vào", "ra", "như", "mỗi", "ông", "gã")
        for i in range(1, len(words)):
            a, b = " ".join(words[:i]), " ".join(words[i:])
            over = max(0, len(a) - width) + max(0, len(b) - width)
            good = a[-1] in ",.:;!?" or words[i].lower() in joiners
            bad = a[-1] not in ",.:;!?" and words[i - 1].lower().strip("\"'“”‘’(") in clingy
            # a little longer on the second line reads better than the other way round
            score = (over * 100 + abs(len(a) - len(b)) + (1 if len(a) > len(b) else 0) - (12 if good else 0)
                     + (14 if bad else 0))
            if best is None or score < best[0]:
                best = (score, a + "\n" + b)
        return (best[1] if best else text).replace("\u00a0", " ")

    def _fits(text):
        return all(len(x) <= 42 for x in wrap_cue(text.strip()).split("\n"))

    def _halve(clause):
        """A clause too long for one subtitle, cut in two near its middle (before a joining word if possible)."""
        words = [w for w in clause.split(" ") if w]
        if len(words) < 4:
            return [clause]
        joiners = ("and", "but", "or", "when", "where", "who", "that", "with", "from", "of", "to", "và", "nhưng",
                   "khi", "mà", "của", "từ")
        i = min(range(2, len(words) - 1), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:])))
                - (10 if words[k].lower() in joiners else 0))
        return [" ".join(words[:i]) + " ", " ".join(words[i:]) + (" " if clause.endswith(" ") else "")]

    def build_cues(narration, texts=None):
        """`texts`: the same lines in another language, timed in proportion to the length of their own clauses."""
        cues = []
        for k, (ln, s) in enumerate(zip(LINES, narration["timeline"])):
            text = texts[k] if texts else ln["text"]
            clauses = [c for c in _re.findall(r"[^,.:;!?]+[,.:;!?]*\s*", text) if c.strip()]
            if not texts and len(s["marks"]) == len(clauses):
                ends = [t for _, t in s["marks"][:-1]] + [s["end"]]
            else:
                tot, acc, ends = sum(map(len, clauses)), 0, []
                for c in clauses:
                    acc += len(c)
                    ends.append(s["start"] + (s["end"] - s["start"]) * acc / tot)
            ends[-1] = s["end"]
            # a clause longer than one line may be cut in two, timed in proportion inside the clause's own span
            pieces, p_ends = [], []
            for c, t0, t1 in zip(clauses, [s["start"]] + ends[:-1], ends):
                hs = [c] if len(c.strip()) <= 42 else _halve(c)
                acc = 0
                for h in hs:
                    acc += len(h)
                    pieces.append(h)
                    p_ends.append(t0 + (t1 - t0) * acc / sum(map(len, hs)))
            clauses, ends = pieces, p_ends
            starts, n = [s["start"]] + ends[:-1], len(clauses)

            def cost(i, j, clauses=clauses, starts=starts, ends=ends, n=n):
                t = "".join(clauses[i:j]).strip()
                if j - i > 1 and not _fits(t):       # must fit two lines of 42 characters
                    return float("inf")
                c = (len(t) / 60.0) ** 2 + 0.35
                if j < n and t[-1:] not in ".!?:;":
                    c += 0.8
                if ends[j - 1] - starts[i] < 0.9:
                    c += 4.0
                return c

            best, back = [0.0] + [float("inf")] * n, [0] * (n + 1)
            for j in range(1, n + 1):
                for i in range(j):
                    c = best[i] + cost(i, j)
                    if c < best[j]:
                        best[j], back[j] = c, i
            groups, j = [], n
            while j > 0:
                groups.append(("".join(clauses[back[j]:j]).strip(), starts[back[j]], ends[j - 1]))
                j = back[j]
            cues += [{"text": t, "start": a, "end": max(b + 0.25, a + 21 / 24)} for t, a, b in reversed(groups)]
        for a, b in zip(cues, cues[1:]):
            a["end"] = min(a["end"], b["start"] - 2 / 24)          # at least two frames between subtitles
        return cues

    def write_srt(cues, path):
        def ts(t):
            ms = int(round(t * 1000))
            return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
        path.write_text("\n".join(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n{wrap_cue(c['text'])}\n"
                                  for i, c in enumerate(cues, 1)), encoding="utf-8")

    def _fit(d, path, text, size, max_w):
        while size > 12 and d.textlength(text, font=ImageFont.truetype(path, size)) > max_w:
            size -= 2
        return ImageFont.truetype(path, size)

    def title_overlay():
        """RGBA title card drawn over the moving picture (darkened band, title, red rule, subtitle)."""
        w, h = VID_W, VID_H
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        band = np.zeros((h, w), np.float32)
        yy = np.abs(np.arange(h) - h * 0.45) / (h * 0.28)
        band[:] = np.clip(1.0 - yy, 0, 1)[:, None] ** 1.5 * 150
        im.putalpha(Image.fromarray(band.astype(np.uint8)))
        ft = _fit(d, FONT_TITLE, TITLE, round(h * 0.11), w * 0.84)
        fs = _fit(d, FONT_SUB, SUBTITLE, round(h * 0.05), w * 0.8)
        cy = h * 0.46
        d.text((w / 2, cy - h * 0.03), TITLE, font=ft, fill=(240, 230, 210, 255), anchor="ms",
               stroke_width=2, stroke_fill=(20, 16, 12, 200))
        d.line(((w - w * 0.12) / 2, cy + h * 0.02, (w + w * 0.12) / 2, cy + h * 0.02), fill=(196, 62, 42, 255),
               width=max(2, round(h * 0.004)))
        d.text((w / 2, cy + h * 0.10), SUBTITLE, font=fs, fill=(222, 212, 192, 255), anchor="ms",
               stroke_width=1, stroke_fill=(20, 16, 12, 200))
        a = np.asarray(im).astype(np.float32) / 255.0
        return a[..., :3] * 255.0, a[..., 3:4]

    def make_thumbnail(still_file, path, line1=FILM["thumb_lines"][0], line2=FILM["thumb_lines"][1]):
        bg = Image.open(still_file).convert("RGB").resize((1280, 720), Image.LANCZOS)
        bg = ImageEnhance.Contrast(ImageEnhance.Color(bg).enhance(1.25)).enhance(1.15)
        shade = Image.new("L", (1280, 720), 0)
        sd = ImageDraw.Draw(shade)
        for x in range(1280):
            sd.line([(x, 0), (x, 720)], fill=int(max(0, 200 - x * 0.28)))
        bg = Image.composite(Image.new("RGB", (1280, 720), (8, 10, 16)), bg, shade.filter(ImageFilter.GaussianBlur(8)))
        if not (line1 or line2):            # the text-free variant: the picture alone, no dark panel
            ImageEnhance.Contrast(ImageEnhance.Color(Image.open(still_file).convert("RGB").resize(
                (1280, 720), Image.LANCZOS)).enhance(1.25)).enhance(1.1).save(path, "JPEG", quality=92)
            return
        d = ImageDraw.Draw(bg)
        f1 = _fit(d, FONT_BOLD, line1, 118, 640)
        f2 = _fit(d, FONT_BOLD, line2, 118, 640)
        d.text((52, 250), line1, font=f1, fill=(245, 238, 222), stroke_width=6, stroke_fill=(10, 10, 14))
        d.text((52, 380), line2, font=f2, fill=(232, 74, 52), stroke_width=6, stroke_fill=(10, 10, 14))
        bg.save(path, "JPEG", quality=92)

    def _fit_frame(f):
        """Clip frame (1280x704 Wan or 1344x768 H3) -> 1920x1080: scale to cover, centre-crop, light sharpening."""
        h, w = f.shape[:2]
        s = max(VID_H / h, VID_W / w)
        nw, nh = max(VID_W, int(round(w * s))), max(VID_H, int(round(h * s)))
        g = cv2.resize(f, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
        x0, y0 = (nw - VID_W) // 2, (nh - VID_H) // 2
        g = g[y0:y0 + VID_H, x0:x0 + VID_W]
        blur = cv2.GaussianBlur(g, (0, 0), 1.2)
        return cv2.addWeighted(g, 1.25, blur, -0.25, 0)

    def _fit_frames_gpu(frames, chunk=48):
        """Same as _fit_frame for a whole shot at once on the GPU (bicubic with antialias + unsharp mask).
        The 4-core CPU is the bottleneck of the render; the GPU is idle by then."""
        import torch.nn.functional as F
        h, w = frames[0].shape[:2]
        sc = max(VID_H / h, VID_W / w)
        nw, nh = max(VID_W, int(round(w * sc))), max(VID_H, int(round(h * sc)))
        x0, y0 = (nw - VID_W) // 2, (nh - VID_H) // 2
        r = torch.arange(-4, 5, dtype=torch.float32, device="cuda")
        g1 = torch.exp(-(r ** 2) / (2 * 1.2 ** 2))
        g1 = g1 / g1.sum()
        kx, ky = g1.view(1, 1, 1, 9).repeat(3, 1, 1, 1), g1.view(1, 1, 9, 1).repeat(3, 1, 1, 1)
        out = []
        with torch.inference_mode():
            for i in range(0, len(frames), chunk):
                x = torch.from_numpy(np.stack(frames[i:i + chunk])).to("cuda").permute(0, 3, 1, 2).float()
                x = F.interpolate(x, size=(nh, nw), mode="bicubic", antialias=True, align_corners=False)
                x = x[:, :, y0:y0 + VID_H, x0:x0 + VID_W]
                b = F.conv2d(F.pad(x, (4, 4, 0, 0), mode="reflect"), kx, groups=3)
                b = F.conv2d(F.pad(b, (0, 0, 4, 4), mode="reflect"), ky, groups=3)
                x = (1.25 * x - 0.25 * b).clamp_(0, 255).round_().to(torch.uint8).permute(0, 2, 3, 1).cpu().numpy()
                out += list(x)
        return out

    def _fit_all(frames):
        if frames and frames[0].shape[:2] == (VID_H, VID_W):
            return frames
        if torch.cuda.is_available():
            try:
                return _fit_frames_gpu(frames)
            except Exception:
                pass
        return [_fit_frame(f) for f in frames]

    def make_finish(look, w, h, seed=7):
        """A film finish for the final frames, or None. `look`: {"contrast", "tone", "vignette", "bloom", "grain"},
        each 0..1 (0 = off). One gentle curve (mid-tones and highlights a little brighter, the darkest tones a
        little deeper) with a warm-highlight / cool-shadow tint, a soft glow around the brightest lights, darker
        corners, and fine grain, which also keeps dark skies from banding once a video site compresses the film."""
        if not isinstance(look, dict):
            return None
        g = {k: min(1.0, max(0.0, float(look.get(k) or 0.0))) for k in ("contrast", "tone", "vignette", "bloom",
                                                                         "grain")}
        if not any(g.values()):
            return None
        x = np.arange(256, dtype=np.float32) / 255.0
        curve = x + g["contrast"] * 0.5 * x * (1 - x) * (x - 0.3)
        lut = np.zeros((256, 1, 3), np.uint8)                    # the frames are RGB
        warm, cool = (0.020, 0.006, -0.022), (-0.016, 0.002, 0.020)
        for c in range(3):
            tint = g["tone"] * (warm[c] * x ** 1.5 + cool[c] * (1 - x) ** 2.5)
            lut[:, 0, c] = np.clip((curve + tint) * 255.0 + 0.5, 0, 255).astype(np.uint8)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
        vig = (1.0 - g["vignette"] * 0.22 * np.clip(r2 / 2.0, 0, 1) ** 1.4).astype(np.float32)
        vig3 = np.repeat(vig[:, :, None], 3, axis=2)
        rng = np.random.default_rng(seed)
        bank = []
        if g["grain"]:
            for _ in range(8):
                n = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 0.7)
                n = n / n.std() * (g["grain"] * 5.0)
                bank.append(np.repeat(np.clip(n + 128.0, 0, 255).astype(np.uint8)[:, :, None], 3, axis=2))
        state = {"i": 0}

        def finish(f):
            f = cv2.LUT(np.ascontiguousarray(f), lut)
            if g["bloom"]:
                small = cv2.resize(f, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
                hot = cv2.subtract(small, np.full_like(small, 178))      # only what is brighter than about 70 %
                glow = cv2.resize(cv2.GaussianBlur(hot, (0, 0), 9), (w, h), interpolation=cv2.INTER_LINEAR)
                f = cv2.addWeighted(f, 1.0, glow, g["bloom"] * 0.9, 0)
            if g["vignette"]:
                f = cv2.multiply(f, vig3, dtype=cv2.CV_8U)
            if bank:
                k = state["i"]
                state["i"] = k + 1
                n = bank[(k * 5) % len(bank)]
                if (k // len(bank)) % 2:
                    n = n[:, ::-1]
                f = cv2.addWeighted(f, 1.0, np.ascontiguousarray(n), 1.0, -128.0)
            return f

        return finish

    def video_encoder():
        """h264_nvenc if this ffmpeg build and the driver support it (tested on a tiny clip), else libx264.
        YouTube re-encodes every upload, so a high-quality NVENC master looks the same after upload."""
        nv = ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "16", "-b:v", "0",
              "-maxrate", "60M", "-bufsize", "120M", "-spatial-aq", "1", "-temporal-aq", "1", "-bf", "3",
              "-profile:v", "high"]
        try:
            r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                                f"color=c=gray:s={VID_W}x{VID_H}:d=0.2", *nv, "-f", "null", "-"],
                               capture_output=True, timeout=60)
            if r.returncode == 0:
                return nv, "h264_nvenc (GPU)"
        except Exception:
            pass
        return ["-c:v", "libx264", "-preset", "medium", "-crf", str(CRF), "-threads", "0"], "libx264 (CPU)"

    def _still_motion(still_file, n):
        """Fallback when a clip is missing: slow push-in on the start frame (reported as a FAIL)."""
        img = np.asarray(Image.open(still_file).convert("RGB"))
        h, w = img.shape[:2]
        out = []
        for i in range(n):
            z = 1.0 + 0.06 * i / max(1, n - 1)
            cw, ch = int(w / z), int(h / z)
            x0, y0 = (w - cw) // 2, (h - ch) // 2
            out.append(cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (VID_W, VID_H), interpolation=cv2.INTER_LANCZOS4))
        return out

    def shot_frames(s, part_files, still_file):
        """Frames for one shot at FPS: clips joined (later parts drop their first frame), retimed 24 -> FPS."""
        if not all(p.exists() for p in part_files):
            return _still_motion(still_file, s["need"]), False
        src = []
        for k, p in enumerate(part_files):
            fr = read_frames(p)
            src += fr if k == 0 else fr[1:]
        idx = [min(len(src) - 1, int(round(i * CLIP_FPS / FPS))) for i in range(s["need"])]
        return _fit_all([src[i] for i in idx]), True

    def render(shots, narration, part_files_of, still_file_of, mix_path, out_path, disclosure):
        """`shots` are the units (one clip each); `disclosure` is called after the frames, when the models used
        are known, and returns the AI note stored in the file."""
        venc, venc_name = video_encoder()
        enc = subprocess.Popen(
            [FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{VID_W}x{VID_H}", "-r", str(FPS), "-i", "-", "-an", *venc,
             "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
             "-color_trc", "bt709", str(out_path.with_suffix(".video.mp4"))],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        total_frames = int(round(narration["total_s"] * FPS))
        t_rgb, t_a = title_overlay()
        fin = make_finish(FILM.get("finish_look"), VID_W, VID_H)
        tl = narration["timeline"]
        t_in = tl[TITLE_AFTER_LINE - 1]["end"] + 0.15
        t_out = tl[TITLE_AFTER_LINE]["start"] - 0.35
        written, moving, carry = 0, 0, []
        try:
            for i, s in enumerate(shots):
                frames, ok = shot_frames(s, part_files_of(s), still_file_of(s))
                moving += ok
                body = frames[:s["frames"]]
                xf = len(carry)
                for k, f in enumerate(body):
                    if k < xf:            # dissolve from the previous shot's extra frames
                        a = (k + 1) / (xf + 1)
                        f = (carry[k].astype(np.float32) * (1 - a) + f.astype(np.float32) * a).astype(np.uint8)
                    if fin is not None and f.shape[:2] == (VID_H, VID_W):
                        f = fin(f)
                    t = (written + 0.5) / FPS
                    if t_in - 0.6 < t < t_out + 0.6:
                        a = min(1.0, (t - (t_in - 0.6)) / 0.6, ((t_out + 0.6) - t) / 0.6)
                        f = (f.astype(np.float32) * (1 - t_a * a) + t_rgb * t_a * a).astype(np.uint8)
                    fade = min(1.0, t / 1.2, max(0.0, (narration["total_s"] - t) / 2.2))
                    if fade < 1.0:
                        f = (f.astype(np.float32) * fade).astype(np.uint8)
                    enc.stdin.write(np.ascontiguousarray(f).tobytes())
                    written += 1
                nxt = int(round(shots[i + 1]["xfade_in"] * FPS)) if i + 1 < len(shots) else 0
                carry = frames[s["frames"]:s["frames"] + nxt]
                if len(carry) < nxt:
                    carry = carry + [frames[-1]] * (nxt - len(carry))
            while written < total_frames:
                enc.stdin.write(np.zeros((VID_H, VID_W, 3), np.uint8).tobytes())
                written += 1
            enc.stdin.close()
            if enc.wait() != 0:
                raise RuntimeError(f"{venc_name} failed: " + enc.stderr.read().decode("utf-8", "replace")[-2000:])
        finally:
            if enc.poll() is None:
                enc.kill()
        video = out_path.with_suffix(".video.mp4")
        run_ffmpeg(["-i", video, "-i", mix_path, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-ar", 48000, "-shortest", "-movflags", "+faststart",
                    "-metadata", f"title={VIDEO_TITLE}", "-metadata", f"comment={disclosure()}", out_path])
        video.unlink(missing_ok=True)
        return {"frames": written, "moving_shots": moving, "shots": len(shots), "encoder": venc_name}

    def chapters(narration):
        tl = narration["timeline"]
        out, seen = [], set()
        for ln, s in zip(LINES, tl):
            if ln["sec"] not in seen:
                seen.add(ln["sec"])
                t = 0 if not out else max(0, int(s["start"] - 0.8))
                out.append(f"{t // 60}:{t % 60:02d} {SECTION_NAMES[ln['sec']]}")
        return out

    def youtube_notes(narration, path, checks_ok, disclosure_text, licence_notes=()):
        hook = " ".join(ln["text"] for ln in LINES[:3])
        cands = FILM["title_candidates"] or (["The God Who Lost a Bride", "Why Vietnam Fights the Same Flood Every Year",
                                               "The Flood God Who Never Gives Up"] if FILM["is_base"] else [])
        cand_text = chr(10).join("- " + c for c in list(cands) + [VIDEO_TITLE])
        thumb_letters = sum(c.isalpha() for c in "".join(FILM["thumb_lines"]))
        about = FILM["logline_en"] or (
            "The legend of Sơn Tinh, spirit of the mountain, and Thủy Tinh, lord of the waters: two gods, one "
            "princess, an impossible bride price, and a war that the people of the Red River delta say comes back "
            "every year." if FILM["is_base"] else "")
        tags = FILM["tags"] or (
            "Vietnamese legend, Son Tinh Thuy Tinh, Vietnamese mythology, Red River, Hung kings, folklore, mythology "
            "explained, Southeast Asian myths, flood myth, Vietnam history" if FILM["is_base"] else "(write the tags)")
        facts = FILM["fact_check"] or (
            "dates 1108 and 1248, the temple on Mount Ba Vì, what the old text says" if FILM["is_base"]
            else "every date, name and place in the script")
        total_s = narration["total_s"]
        text = f"""# YouTube upload notes - {FILM['code']}

    Status of the automatic checks: {"all passed" if checks_ok else "SOME FAILED - fix before uploading"}.

    ## Title
    Studies of large samples of YouTube videos (1of10, 2025; AIR, 2026) found titles of 30-50 characters and about
    five words doing best, question forms helping and all-capitals hurting. Candidates:
    {cand_text}

    ## Thumbnail
    Two files are made: thumbnail.jpg (with text) and thumbnail_no_text.jpg. In the same samples thumbnails with no
    text, or under 10 characters, and bright pictures did better than dark ones with a lot of text; the text version
    here has {thumb_letters} letters. Use YouTube's own "Test & compare" with three clearly different
    title/thumbnail variants: it picks the winner by share of watch time, and takes up to two weeks.

    ## Subtitles
    Upload both tracks: {FILM['stem']}.en.srt and {FILM['stem']}.vi.srt (the Vietnamese track is an AI-written
    translation: read it once before publishing).

    ## Description
    {hook}

    {about}

    Chapters
    {chr(10).join(chapters(narration))}

    Sources
    {chr(10).join("- " + s for s in SOURCES)}

    About this video
    {disclosure_text}

    ## Tags
    {tags}

    ## Upload settings to choose yourself
    - Subtitles: upload `{FILM['stem']}.en.srt` as English and `{FILM['stem']}.vi.srt` as Vietnamese.
    - Thumbnail: `thumbnail.jpg` or `thumbnail_no_text.jpg` (1280x720), see "Thumbnail" above.
    - Altered or synthetic content: YouTube asks for this when AI content looks realistic. If people or places
      in this film could be taken for real footage, answer yes; a clearly stylized painting or cartoon usually
      does not need it. Read YouTube's current rule. Saying "yes" does not limit monetization.
    - Audience ("made for kids"): your decision; it changes comments and ads.
    - Before publishing: a person must check the facts ({facts}) and should rewrite parts of the script in
      their own words.
    - Model licences to read before publishing: {"; ".join(licence_notes) or "all models used allow commercial use"}.

    ## What YouTube's monetization policy asks of an AI-made channel (Help pages read 13 Dec 2026)
    Allowed: original characters and stories visualised with AI. Not monetized: slideshows, templated storylines,
    stitched AI clips with no arc, readings of text you did not write. The judgement is made on the whole channel.
    So for every film: a different story, an adaptation in your own words, sources and credits in the description
    (they are above), and an upload pace one person could keep.

    ## After publishing: what to read in YouTube Studio
    - Viewers still watching at 0:30: 50% or more is the usual pass mark (a figure from an analytics vendor, not
      from YouTube).
    - Average percentage viewed, videos of 5-15 minutes: median 30%, top quarter 41% (AIR, 21,755 videos, 2025).
    - When the graph dips, look for the cause 10-15 seconds before the dip.
    - This film runs {int(total_s // 60)}:{int(total_s % 60):02d}; mid-roll ads need 8:00 or more.

    ## Vertical cuts
    - YouTube Shorts: up to 3:00, vertical; keep a Short with music that a third party could claim to 60 seconds
      or less; set its "related video" to this film. Cut one complete scene of 45-60 seconds, not a trailer.
    - The stems (voice, music, effects, mix without music) are in the clips zip, folder `stems`.
    """
        path.write_text(text.replace("\n    ", "\n"), encoding="utf-8")

    _ = (OUT, PUNCT, json, AI_DISCLOSURE)
    return build_cues, make_thumbnail, render, wrap_cue, write_srt, youtube_notes


@app.cell
def _(CLIP_FPS, MODELS, STORE, VID_H, VID_W, WORK, free_gpu, key_of, log_event, np, read_frames, snap, time, torch):
    # ---------------------------------------------------------------- 7a functions: model upscaling of the clips
    # Kandinsky 6.0 VSR 2.0 (MIT), the video super-resolution pipeline inside diffusers (Kandinsky6SRPipeline,
    # diffusers >= 0.42). Written from the pipeline source and the model card. NOT YET RUN:
    #   - it upscales by 2, 2.25 or 4 only, takes frame counts of the form 4k+1, and works on overlapping tiles;
    #   - 2 steps (the card: the pipeline's default of 4 is wrong for these distilled weights);
    #   - its attention has to run compiled (torch.compile); uncompiled it does not fit in memory. If compiling
    #     fails here the step stops, says why, and the render keeps using plain scaling;
    #   - it mixes noise into the picture and draws detail again, so on painted pictures it can invent texture:
    #     compare one clip with and without it before using it for a whole film.
    # Speed on this card is not measured. The authors give 53-85 s for 121 frames 864x480 -> 1728x960 on an H100.
    SR_DIR = WORK / "clips_sr"
    SR_DIR.mkdir(parents=True, exist_ok=True)

    def sr_file(clip_file, need=None):
        """Where the upscaled 1920x1080 copy of a clip file lives. The name changes when the clip file changes or
        when another number of its frames is needed."""
        st = clip_file.stat() if clip_file.exists() else None
        k = key_of(clip_file.name, st.st_size if st else 0, st.st_mtime_ns if st else 0, need, MODELS["k6sr"][1],
                   VID_W, VID_H, "sr1")
        return SR_DIR / f"{clip_file.stem[:60]}_{k}.mp4"

    def sr_parts(s, part_files):
        """(the upscaled files of a unit's clip, whether all of them exist)."""
        need = s["need"] if len(part_files) == 1 else None
        files = [sr_file(f, need) for f in part_files]
        return files, all(f.exists() for f in files)

    def _sr_pipe():
        if "sr" not in STORE:
            free_gpu("video", "video14", "video_tr", "zimage", "tts", "vox", "embeds", "embeds14", "h3_gen", "h3_gen_model")
            import torch._inductor.config as _ic
            from diffusers import Kandinsky6SRPipeline
            _ic.max_autotune = True                 # model card: required for the flex-attention kernels
            pipe = Kandinsky6SRPipeline.from_pretrained(snap("k6sr"), torch_dtype=torch.bfloat16).to("cuda")
            pipe.set_progress_bar_config(disable=True)
            pipe.transformer.set_attention_backend("flex")
            pipe.transformer.compile_repeated_blocks(fullgraph=True)
            STORE["sr"] = pipe
        return STORE["sr"]

    def upscale_clip(clip_file, need=None, seed=0):
        """One clip file -> its 1920x1080 copy. Returns (file, seconds, peak VRAM in GiB, frames)."""
        import imageio_ffmpeg
        import torch.nn.functional as F
        from PIL import Image
        dst = sr_file(clip_file, need)
        if dst.exists():
            return dst, 0.0, 0.0, 0
        frames = read_frames(clip_file)
        if not frames:
            raise RuntimeError(f"không đọc được khung hình của {clip_file.name}")
        frames = frames[:min(361, need or len(frames))]          # the model was trained on clips up to 361 frames
        n = len(frames)
        h, w = frames[0].shape[:2]
        h, w = h - h % 16, w - w % 16
        scale = 2 if h >= 700 else 2.25                # 1344x768 -> 2688x1536, 848x480 -> about 1904x1080
        video = [Image.fromarray(np.ascontiguousarray(f[:h, :w])) for f in frames + [frames[-1]] * ((1 - n) % 4)]
        pipe = _sr_pipe()
        cuda = torch.cuda.is_available()
        if cuda:
            torch.cuda.reset_peak_memory_stats()
        t0 = time.perf_counter()
        tmp = dst.with_suffix(".part.mp4")
        with torch.inference_mode():
            out = pipe(video=video, resolution_scale=scale, num_inference_steps=2, output_type="pt",
                       generator=torch.Generator("cuda" if cuda else "cpu").manual_seed(1137 + int(seed))).frames[0][:n]
            # (frames, channels, height, width) in 0..1 -> scaled to cover 1920x1080, centre crop
            oh, ow = out.shape[-2:]
            sc = max(VID_H / oh, VID_W / ow)
            nh, nw = max(VID_H, int(round(oh * sc))), max(VID_W, int(round(ow * sc)))
            y0, x0 = (nh - VID_H) // 2, (nw - VID_W) // 2
            gen = imageio_ffmpeg.write_frames(str(tmp), (VID_W, VID_H), fps=CLIP_FPS, codec="libx264",
                                              macro_block_size=1, output_params=["-crf", "12", "-preset", "medium"])
            gen.send(None)
            for i in range(0, n, 16):
                x = F.interpolate(out[i:i + 16].float(), size=(nh, nw), mode="bicubic", antialias=True,
                                  align_corners=False)
                x = (x[:, :, y0:y0 + VID_H, x0:x0 + VID_W].clamp(0, 1) * 255).round().to(torch.uint8)
                for f in x.permute(0, 2, 3, 1).cpu().numpy():
                    gen.send(np.ascontiguousarray(f))
            gen.close()
        del out
        tmp.replace(dst)                               # the file only appears when it is complete
        return dst, time.perf_counter() - t0, (torch.cuda.max_memory_allocated() / 2**30 if cuda else 0.0), n

    def upscale_units(todo, deadline=None, progress=None):
        """todo: [(unit, its clip files)]. Returns (units finished, a note for the page). It stops at the deadline,
        and it stops for good, with the reason, when the model cannot run in this environment."""
        done = 0
        for s, parts in todo:
            if deadline and time.time() > deadline:
                return done, "Hết thời gian cho phép của lần bấm này; bấm lại để làm tiếp phần còn thiếu."
            need = s["need"] if len(parts) == 1 else None
            for f in parts:
                if sr_file(f, need).exists():
                    continue
                try:
                    _dst, wall, vram, nf = upscale_clip(f, need, seed=int(s.get("seed", 0)) % 100000)
                except Exception as exc:
                    free_gpu("sr")
                    why = f"{type(exc).__name__}: {str(exc)[:400]}"
                    log_event(stage="upscale", shot=s["id"], error=why)
                    return done, ("**Model tăng nét không chạy được ở đây, đã dừng bước này.** Bản dựng sẽ dùng cách "
                                  f"phóng thường cho các clip chưa tăng nét. Lỗi: `{why}`")
                log_event(stage="upscale", shot=s["id"], frames=nf, wall_s=round(wall, 1),
                          peak_vram_gib=round(vram, 1))
            done += 1
            if progress:
                progress.update()
        return done, ""

    return sr_parts, upscale_units


@app.cell
def _(budget_in, clip_in_use, mo, narration, shots, SPEED_MODES, sr_btn, sr_cb, sr_parts, status_begin, status_end,
      steps_pick, still_path, time, units, upscale_units):
    # ---------------------------------------------------------------- 7a. model upscaling (optional)
    mo.stop(narration is None, mo.md("## 7a. Tăng nét clip bằng model (tùy chọn)\n\n_Làm bước 1 trước._"))
    _by = {s["id"]: s for s in shots}
    _modes = [steps_pick.value] + [m for m in SPEED_MODES if m != steps_pick.value]
    _have = []
    for _u in units:
        _got = clip_in_use(_u, still_path(_by, _u["still_id"]), _modes)
        if _got:
            _have.append((_u, _got[0]))
    _todo = [(u, ps) for u, ps in _have if not sr_parts(u, ps)[1]]
    _msg = ""
    if sr_btn.value and _todo:
        status_begin("upscale", len(_todo), "Tăng nét clip bằng model")
        with mo.status.progress_bar(total=len(_todo), title="Đang tăng nét clip (lần đầu tải 17 GB và biên dịch)",
                                    show_eta=True, show_rate=True) as _bar:
            _n, _note = upscale_units(_todo, time.time() + 60 * float(budget_in.value), _bar)
        status_end(_note or "Đã tăng nét xong", ok=not _note.startswith("**"))
        _msg = f"Đã tăng nét {_n}/{len(_todo)} clip. {_note}"
        _todo = [(u, ps) for u, ps in _have if not sr_parts(u, ps)[1]]
    mo.vstack([
        mo.md("## 7a. Tăng nét clip bằng model (tùy chọn, thử nghiệm)\n\n"
              "Mặc định bước 7 phóng clip lên 1080p bằng phép nội suy và làm nét nhẹ. Bước này dùng model Kandinsky 6 "
              "VSR 2.0 (giấy phép MIT) để vẽ lại chi tiết ở 1080p, từng clip một, và giữ kết quả trên đĩa của phiên. "
              "**Chưa chạy thử ở đây:** model có thể thêm chi tiết không có trong tranh vẽ, nên hãy tăng nét vài clip, "
              "dựng thử và so với bản thường trước khi làm cả phim. Lần đầu phải tải 17 GB và biên dịch vài phút; nếu "
              "môi trường không biên dịch được, bước này tự dừng và báo lý do.\n\n"
              f"Clip đang dùng: **{len(_have)}/{len(units)}** · đã có bản tăng nét: **{len(_have) - len(_todo)}** · "
              f"còn lại: **{len(_todo)}** (dừng sau số phút ở ô \"Chạy tối đa\" của bước 5, bấm lại để làm tiếp)."),
        sr_cb, sr_btn, mo.md(_msg),
    ])
    return


@app.cell
def _(AI_DISCLOSURE, build_cues, clip_in_use, FFMPEG, FILM, FONT_BOLD, FONT_SUB, FPS, free_gpu, Image, ImageDraw,
      ImageFont, json, LINES_VI, loudness, make_thumbnail, MODEL_LABEL, NONCOMMERCIAL, OUT, render, run_ffmpeg, shots,
      SPEED_MODES, sr_parts, still_path, subprocess, time, units, VID_H, VID_W, wrap_cue, write_srt, youtube_notes):
    def burn_subs(src, cues, dst, total_s):
        """A copy of the master with the English subtitles drawn on the picture, for TikTok and Reels where most
        people watch without sound. The words are the script's own (the same as the .srt), never speech recognition.
        Pillow draws each subtitle once as a transparent band; ffmpeg lays the bands over the video in one pass."""
        import shutil as _sh
        w, h = VID_W, VID_H
        band_h = round(h * 0.28)
        size = round(h * 0.046)                      # about 50 px on 1080p
        gap = round(size * 0.28)
        font = ImageFont.truetype(FONT_BOLD or FONT_SUB, size)
        stroke = max(2, round(size * 0.09))
        tmp = OUT / "_subs_burn"
        _sh.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        blank = tmp / "blank.png"
        Image.new("RGBA", (w, band_h), (0, 0, 0, 0)).save(blank)
        rows, t = [], 0.0
        for i, c in enumerate(cues):
            if c["start"] > t + 1e-3:
                rows.append((blank, c["start"] - t))
            img = Image.new("RGBA", (w, band_h), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            lines = wrap_cue(c["text"].strip()).split("\n")
            y = band_h - round(h * 0.07) - len(lines) * size - (len(lines) - 1) * gap
            for ln in lines:
                d.text((w // 2, y), ln, font=font, fill=(255, 255, 255, 255), anchor="ma",
                       stroke_width=stroke, stroke_fill=(0, 0, 0, 235))
                y += size + gap
            pth = tmp / f"c{i:04d}.png"
            img.save(pth)
            rows.append((pth, max(1 / FPS, c["end"] - max(c["start"], t))))
            t = max(t, c["end"])
        rows.append((blank, max(0.5, total_s - t + 0.5)))
        lst = tmp / "list.txt"
        lst.write_text("ffconcat version 1.0\n" + "".join(f"file '{pp.name}'\nduration {d:.3f}\n" for pp, d in rows)
                       + f"file '{rows[-1][0].name}'\n", encoding="utf-8")
        try:
            run_ffmpeg(["-i", src, "-f", "concat", "-safe", "0", "-i", lst, "-filter_complex",
                        f"[1:v]fps={FPS},format=rgba[s];[0:v][s]overlay=0:{h - band_h}:eof_action=pass[v]",
                        "-map", "[v]", "-map", "0:a", "-map_metadata", "0", "-c:v", "libx264", "-preset", "fast",
                        "-crf", 19, "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", "-movflags", "+faststart",
                        dst])
        finally:
            _sh.rmtree(tmp, ignore_errors=True)
        return len(cues)

    # ---------------------------------------------------------------- final render: one function for step 7 and the queue
    def make_final(narration, mix_info, steps, use_sr=False):
        """The 1080p master with its subtitles, thumbnails, upload notes, checks and a 540p preview.
        Returns the report (also written to out/checks.json)."""
        by = {s["id"]: s for s in shots}
        modes = [steps] + [m for m in SPEED_MODES if m != steps]
        final = OUT / f"{FILM['stem']}_clean.mp4"
        srt = OUT / f"{FILM['stem']}.en.srt"
        thumb_shot = by.get(FILM["thumb_shot"]) or shots[0]          # the frame the thumbnail is made from
        thumb_path = OUT / "thumbnail.jpg"
        used, sharp = {}, set()                    # unit id -> model of its clip; units shown from an upscaled copy

        def _still(s):
            return still_path(by, s["still_id"])

        def _parts(s):
            """The clip in use: of the selected speed mode, else of another mode, else brought back from an earlier
            session (step 0e). A unit without a clip gives a file that does not exist: the render then moves across
            the start frame and the checks report it."""
            got = clip_in_use(s, _still(s), modes)
            if got is None:
                return [OUT / f"no_clip_{s['id']}.mp4"]
            used[s["id"]] = got[1]
            if use_sr:
                files, ok = sr_parts(s, got[0])
                if ok:
                    sharp.add(s["id"])
                    return files
            return got[0]

        def _disclosure():
            video = ", ".join(sorted({MODEL_LABEL.get(m, "a video model used in an earlier session")
                                      for m in used.values()})) or "none"
            voice = "VoxCPM2" if narration.get("engine") == "voxcpm" else "Kokoro"
            music = ("Music was generated with an AI model (MiniMax-Music3)." if "Music 3" in mix_info.get("music", "")
                     else "Music was synthesised in code or supplied by the channel.")
            return (FILM["disclosure"] or AI_DISCLOSURE).format(video=video, voice=voice, music=music)

        def _checks(info):
            rows = []

            def add(name, ok, detail):
                rows.append((name, ok, detail))

            probe = subprocess.run([FFMPEG, "-hide_banner", "-i", str(final)], capture_output=True, text=True).stderr
            add("Hình 1920×1080, 24 fps, H.264", "1920x1080" in probe and "h264" in probe and " 24 fps" in probe,
                "; ".join(l.strip() for l in probe.splitlines() if "Stream" in l)[:220])
            add("Tiếng AAC stereo 48 kHz", "aac" in probe and "48000 Hz" in probe and "stereo" in probe, "")
            add("Mọi cảnh đều là clip chuyển động thật", info["moving_shots"] == info["shots"],
                f"{info['moving_shots']}/{info['shots']} clip có sẵn; chỗ thiếu clip đang dùng tranh lướt")
            if use_sr:
                add("Mọi clip đều dùng bản tăng nét bằng model", len(sharp) == info["moving_shots"],
                    f"{len(sharp)}/{info['moving_shots']} clip; phần còn lại phóng theo cách thường")
            add("Đủ khung hình", info["frames"] == int(round(narration["total_s"] * FPS)), f"{info['frames']} khung")
            l = loudness(final)
            add("Độ to −14 LUFS (±0,5)", abs(l["I"] + 14.0) <= 0.5, f"{l['I']:.1f} LUFS")
            add("Đỉnh thật ≤ −1,0 dBTP", l["TP"] <= -1.0, f"{l['TP']:.1f} dBTP")
            err = run_ffmpeg(["-i", final, "-vf", "blackdetect=d=0.6:pix_th=0.08", "-an", "-f", "null", "-"])
            blacks = [x for x in err.splitlines() if "black_start" in x]
            inner = [b for b in blacks if 1.5 < float(b.split("black_start:")[1].split()[0]) < narration["total_s"] - 3]
            add("Không có đoạn đen giữa video", not inner, f"{len(inner)} đoạn" if inner else "")
            err = run_ffmpeg(["-i", final, "-vf", "freezedetect=n=0.002:d=3", "-an", "-f", "null", "-"])
            fr = [x for x in err.splitlines() if "freeze_start" in x]
            add("Không có hình đứng yên quá 3 giây", not fr, f"{len(fr)} đoạn" if fr else "")
            cues = build_cues(narration)
            ok_cues = all(c["end"] > c["start"] for c in cues) and all(
                a["end"] <= b["start"] for a, b in zip(cues, cues[1:]))
            add("Phụ đề đúng thứ tự, không chồng nhau", ok_cues, f"{len(cues)} phụ đề")
            # limits of the Netflix English timed-text style guide: 42 characters x 2 lines, 20 characters per
            # second, at least 20 frames on screen
            too_long = [c for c in cues if any(len(x) > 42 for x in wrap_cue(c["text"]).split("\n"))]
            add("Phụ đề: tối đa 2 dòng, mỗi dòng ≤ 42 ký tự", not too_long,
                f"{len(too_long)} phụ đề quá dài" if too_long else "")
            too_fast = [c for c in cues if len(c["text"]) / max(0.01, c["end"] - c["start"]) > 20]
            add("Phụ đề: đọc kịp (≤ 20 ký tự/giây; cho phép 5% số phụ đề vượt)", len(too_fast) <= 0.05 * len(cues),
                f"{len(too_fast)}/{len(cues)} phụ đề nhanh hơn 20 ký tự/giây")
            too_short = [c for c in cues if c["end"] - c["start"] < 20 / 24]
            add("Phụ đề: mỗi phụ đề hiện ít nhất 20 khung", not too_short,
                f"{len(too_short)} phụ đề quá ngắn" if too_short else "")
            add("Có ghi chú AI trong metadata", "comment" in probe.lower(), "")
            nc = sorted(i for i, m in used.items() if m in NONCOMMERCIAL)
            lic = sorted({NONCOMMERCIAL[used[i]] for i in nc})
            unknown = sorted(i for i, m in used.items() if m not in MODEL_LABEL)
            add("Mọi model được phép đăng kiếm tiền toàn cầu", not nc and not unknown,
                "; ".join(x for x in (
                    f"{len(nc)} cảnh dùng model giấy phép hạn chế: {'; '.join(lic)}. Chỉ để thử nghiệm; xem lại giấy "
                    "phép trước khi đăng." if nc else "",
                    f"{len(unknown)} cảnh dùng clip của phiên trước mà gói không ghi model nào đã làm ra: tự đối "
                    "chiếu trước khi đăng." if unknown else "") if x))
            return rows, l

        free_gpu("h3_gen", "h3_gen_model", "video", "video_tr", "sr")    # the GPU resize needs a few GB
        t0 = time.perf_counter()
        info = render(units, narration, _parts, _still, mix_info["mix"], final, _disclosure)
        write_srt(build_cues(narration), srt)
        write_srt(build_cues(narration, LINES_VI), srt.with_name(srt.name.replace(".en.", ".vi.")))
        make_thumbnail(_still(thumb_shot), thumb_path)
        make_thumbnail(_still(thumb_shot), thumb_path.with_name("thumbnail_no_text.jpg"), "", "")
        rows, loud = _checks(info)
        all_ok = all(ok for _, ok, _ in rows)
        sub_path = OUT / f"{FILM['stem']}_sub.mp4"
        try:
            sub_path.unlink(missing_ok=True)
            n_sub = burn_subs(final, build_cues(narration), sub_path, narration["total_s"])
            rows.append(("Bản in sẵn phụ đề (cho TikTok/Reels)", sub_path.exists(),
                         f"{sub_path.name}, {n_sub} phụ đề, {sub_path.stat().st_size / 1e6:.0f} MB"))
        except Exception as e:
            rows.append(("Bản in sẵn phụ đề (cho TikTok/Reels)", False,
                         f"không làm được ({type(e).__name__}: {str(e)[-300:]}); bản sạch vẫn dùng được"))
        youtube_notes(narration, OUT / "youtube_upload.md", all_ok, _disclosure(),
                      sorted({NONCOMMERCIAL[m] for m in used.values() if m in NONCOMMERCIAL})
                      + (["Nhạc: MiniMax-Music3 Community License (được dùng thương mại có điều kiện: phải ghi tên "
                          "MiniMax-Music3; xem lại trước khi đăng)"] if "Music 3" in mix_info.get("music", "") else []))
        run_ffmpeg(["-i", final, "-vf", "scale=960:540:flags=lanczos", "-c:v", "libx264", "-preset", "fast",
                    "-crf", 27, "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", OUT / "preview_540p.mp4"])
        report = {"rows": rows, "all_ok": all_ok, "wall_s": round(time.perf_counter() - t0),
                  "size_mb": round(final.stat().st_size / 1e6, 1), "loudness": loud, "upscaled": len(sharp)}
        (OUT / "checks.json").write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
        return report

    def report_table(report):
        return "| Kiểm tra | Kết quả | Chi tiết |\n|---|---|---|\n" + "\n".join(
            f"| {n} | {'ĐẠT' if ok else '**KHÔNG ĐẠT**'} | {d} |" for n, ok, d in report["rows"])

    return make_final, report_table


@app.cell
def _(error_report, FILM, make_final, mix_info, mo, narration, OUT, read_json, render_btn, report_table, sr_cb,
      steps_pick):
    # ---------------------------------------------------------------- 7. final render + checks
    mo.stop(narration is None or mix_info is None, mo.md("## 7. Dựng video cuối\n\n_Làm bước 1 và 6 trước._"))
    final = OUT / f"{FILM['stem']}_clean.mp4"
    srt = OUT / f"{FILM['stem']}.en.srt"
    thumb_path = OUT / "thumbnail.jpg"
    notes = OUT / "youtube_upload.md"
    report = None
    if render_btn.value:
        try:
            with mo.status.spinner(title="Đang dựng video 1080p (vài phút)..."):
                report = make_final(narration, mix_info, steps_pick.value, use_sr=sr_cb.value)
        except Exception:
            mo.stop(True, error_report("render"))
    elif (OUT / "checks.json").exists() and final.exists():
        report = read_json(OUT / "checks.json", None)

    if report:
        _out = mo.vstack([
            mo.md(f"### {'Tất cả kiểm tra đều đạt' if report['all_ok'] else 'Có mục chưa đạt: xem bảng'}\n\n"
                  f"Video {report['size_mb']} MB, dựng trong {report['wall_s']} s.\n\n{report_table(report)}"),
            mo.video(src=(OUT / "preview_540p.mp4").read_bytes(), controls=True, width=860)
            if (OUT / "preview_540p.mp4").exists() else mo.md(""),
        ])
    else:
        _out = mo.md("_Chưa dựng._")
    mo.vstack([mo.md("## 7. Dựng video cuối\n\n1920×1080, 24 khung/giây, không đốt chữ (phụ đề nằm ở file .srt riêng "
                     "để tải lên YouTube). Cảnh chưa có clip sẽ tạm dùng tranh lướt và bị báo **KHÔNG ĐẠT**. Clip "
                     "lấy lại từ phiên trước (bước 0e) được dùng như clip làm trong phiên này."),
               render_btn, _out])
    return final, notes, srt, thumb_path


@app.cell
def _(AUDIO, CLIPS, FFMPEG, FILM, FRONTEND_CFG, Image, OUT, SESSION, STILLS, SYNC_TARGET, UPLOAD, WORK, gpu_line, json,
      mo, read_json, status_push, subprocess, sync_put):
    # ---------------------------------------------------------------- 8a. package results zip for frontend
    import io as _fe_io
    import re as _fe_re
    import time as _fe_time
    import zipfile as _fe_zf
    from pathlib import Path as _FePath

    PACKAGES = OUT / "packages"
    _SENT = WORK / "sent_files.json"           # what earlier packages of this session already carried

    def _stamp(p):
        st = p.stat()
        return f"{st.st_size}-{st.st_mtime_ns}"

    def _build(scope, target):
        """Write the result package into `target` (a path or a BytesIO). scope "all": everything on disk;
        "new": only the pictures, clips and sound that no earlier package of this session carried.
        Returns (manifest, {path: stamp} of the media files it holds)."""
        tmp = WORK / ".fe_export_tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        sent = read_json(_SENT, {}) if scope == "new" else {}
        held = {}

        def _fresh(p):
            return scope != "new" or sent.get(str(p)) != _stamp(p)

        def _hold(p):
            held[str(p)] = _stamp(p)

        def _newest_by_key(paths, pat):
            found = {}
            for p in paths:
                m = pat.match(p.name)
                if not m:
                    continue
                k = m.group(1)
                mt = p.stat().st_mtime_ns
                if k not in found or mt > found[k][0]:
                    found[k] = (mt, p)
            return {k: v[1] for k, v in sorted(found.items())}

        def _img_bytes(path):
            try:
                buf = _fe_io.BytesIO()
                Image.open(path).convert("RGB").save(buf, "JPEG", quality=92, optimize=True)
                return buf.getvalue(), ".jpg"
            except Exception:
                return path.read_bytes(), path.suffix.lower()

        def _flac_bytes(wav_path, tag):
            """Lossless copy for step 0e of a later session (the .m4a beside it is what the studio plays)."""
            fl = tmp / f"{tag}.flac"
            try:
                if not fl.exists() or fl.stat().st_mtime_ns < wav_path.stat().st_mtime_ns:
                    r = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path),
                                        "-c:a", "flac", str(fl)], capture_output=True, text=True, timeout=300)
                    if r.returncode != 0 or not fl.exists():
                        return None
                return fl.read_bytes()
            except Exception:
                return None

        def _audio_bytes(wav_path, tag):
            m4a = tmp / f"{tag}.m4a"
            try:
                if not m4a.exists() or m4a.stat().st_mtime_ns < wav_path.stat().st_mtime_ns:
                    r = subprocess.run(
                        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path),
                         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(m4a)],
                        capture_output=True, text=True, timeout=180,
                    )
                    if r.returncode != 0 or not m4a.exists():
                        return wav_path.read_bytes(), wav_path.suffix.lower()
                return m4a.read_bytes(), ".m4a"
            except Exception:
                return wav_path.read_bytes(), wav_path.suffix.lower()

        manifest = {
            "schema": "avp.molab.results.v1",
            "exportedAt": _fe_time.strftime("%Y-%m-%dT%H:%M:%SZ", _fe_time.gmtime()),
            "projectCode": FRONTEND_CFG.get("code", "A001"),
            "settings": FRONTEND_CFG.get("settings") or {},
            "scope": scope,
            "source": FILM["source_id"],
            "session": SESSION["id"],
            "machine": gpu_line(),
            "stills": {},
            "sheets": {},
            "clips": {},
            "scores": {},
            "stems": {},
            "srt": {},
            "thumbs": [],
            "narration": None,
            "narrationAudio": None,
            "mixAudio": None,
            "mixInfo": None,
            "finalVideo": None,
            "master": None,
            "notes": None,
            "log": None,
            "checks": read_json(OUT / "checks.json", None),
            "h3Prompts": read_json(WORK / "h3_prompts.json", {}),
            "lossless": {"narration": None, "scores": {}},
        }

        with _fe_zf.ZipFile(target, "w", _fe_zf.ZIP_STORED) as z:
            narr_files = [WORK / n for n in ("narration.json", "narration_voxcpm.json") if (WORK / n).exists()]
            if narr_files:
                nf = max(narr_files, key=lambda p: p.stat().st_mtime_ns)
                z.writestr("narration.json", nf.read_bytes())
                manifest["narration"] = "narration.json"
                nd = read_json(nf, {})
                wav = nd.get("wav")
                wpath = None
                if wav:
                    cand = _FePath(wav)
                    if cand.exists():
                        wpath = cand
                    elif (WORK / wav).exists():
                        wpath = WORK / wav
                if wpath is not None and _fresh(wpath):
                    ab, aext = _audio_bytes(wpath, "narration")
                    rel = f"audio/narration{aext}"
                    z.writestr(rel, ab)
                    manifest["narrationAudio"] = rel
                    fb = _flac_bytes(wpath, "narration")
                    if fb:
                        z.writestr("lossless/narration.flac", fb)
                        manifest["lossless"]["narration"] = "lossless/narration.flac"
                    _hold(wpath)

            mix_info = read_json(AUDIO / "mix.json", None)
            if mix_info:
                manifest["mixInfo"] = mix_info
                mp = _FePath(mix_info.get("mix", ""))
                if mp.exists() and _fresh(mp):
                    ab, aext = _audio_bytes(mp, "mix")
                    rel = f"audio/mix{aext}"
                    z.writestr(rel, ab)
                    manifest["mixAudio"] = rel
                    _hold(mp)

            # the separate tracks of the mix: the studio re-balances voice, music and effects from these
            for sp in sorted((AUDIO / "stems").glob("*.wav")) if (AUDIO / "stems").exists() else []:
                if _fresh(sp):
                    ab, aext = _audio_bytes(sp, f"stem_{sp.stem}")
                    rel = f"stems/{sp.stem}{aext}"
                    z.writestr(rel, ab)
                    manifest["stems"][sp.stem] = rel
                    _hold(sp)

            if (AUDIO / "score").exists():
                sc_map = _newest_by_key(
                    [p for p in (AUDIO / "score").glob("sec*.wav") if not p.name.endswith(".preview.wav")],
                    _fe_re.compile(r"^sec(\d+)(?:_[a-f0-9]+)?\.wav$", _fe_re.I),
                )
                for sec_id, sp in sc_map.items():
                    if not _fresh(sp):
                        continue
                    ab, aext = _audio_bytes(sp, f"sec{sec_id}")
                    rel = f"score/sec{sec_id}{aext}"
                    z.writestr(rel, ab)
                    manifest["scores"][sec_id] = rel
                    fb = _flac_bytes(sp, f"sec{sec_id}")
                    if fb:
                        z.writestr(f"lossless/sec{sec_id}.flac", fb)
                        manifest["lossless"]["scores"][sec_id] = f"lossless/sec{sec_id}.flac"
                    _hold(sp)

            still_map = _newest_by_key(
                list(STILLS.glob("*.png")),
                _fe_re.compile(r"^(L\d+[a-f]?)(?:_[a-f0-9]+)?\.png$", _fe_re.I),
            )
            for up in UPLOAD.glob("*.png"):
                m = _fe_re.match(r"^(L\d+[a-f]?)\.png$", up.name, _fe_re.I)
                if m and not (UPLOAD / f"{up.stem}.from_package").exists() \
                        and not (UPLOAD / f"{up.stem}.restored").exists():        # frames the studio sent stay at home
                    still_map[m.group(1)[0].upper() + m.group(1)[1:]] = up
            for sid, sp in sorted(still_map.items()):
                if not _fresh(sp):
                    continue
                ib, iext = _img_bytes(sp)
                rel = f"stills/{sid}{iext}"
                z.writestr(rel, ib)
                manifest["stills"][sid] = rel
                _hold(sp)

            sheet_map = _newest_by_key(
                list(STILLS.glob("sheet_*.png"))
                + [f for f in UPLOAD.glob("sheet_*.png") if not f.with_suffix(".restored").exists()],
                _fe_re.compile(r"^sheet_([a-z0-9]+)(?:_[a-f0-9]+)?\.png$", _fe_re.I),
            )
            for cid, sp in sorted(sheet_map.items()):
                if not _fresh(sp):
                    continue
                ib, iext = _img_bytes(sp)
                rel = f"sheets/{cid.lower()}{iext}"
                z.writestr(rel, ib)
                manifest["sheets"][cid.lower()] = rel
                _hold(sp)

            clip_map = _newest_by_key(
                [p for p in CLIPS.glob("*.mp4") if not p.name.endswith(".part.mp4")],
                _fe_re.compile(r"^((?:L|S)\d+[a-f]?(?:-\d+[a-f]?)?)_p0_.*\.mp4$", _fe_re.I),
            )
            h3p = manifest["h3Prompts"] or {}
            for uid, cp in sorted(clip_map.items()):
                if not _fresh(cp):
                    continue
                rel_v = f"clips/{uid}.mp4"
                z.write(cp, rel_v)
                entry = {"video": rel_v, "audio": None, "prompt": h3p.get(uid)}
                cw = cp.with_suffix(".wav")
                if cw.exists():
                    ab, aext = _audio_bytes(cw, f"clip_{uid}")
                    rel_a = f"clips/{uid}{aext}"
                    z.writestr(rel_a, ab)
                    entry["audio"] = rel_a
                manifest["clips"][uid] = entry
                _hold(cp)

            prev = OUT / "preview_540p.mp4"
            if prev.exists() and _fresh(prev):
                z.write(prev, "out/preview_540p.mp4")
                manifest["finalVideo"] = "out/preview_540p.mp4"
                _hold(prev)
            # the 1080p master travels only in packages written to disk (never through the download button's memory)
            master = OUT / f"{FILM['stem']}_clean.mp4"
            if not isinstance(target, _fe_io.BytesIO) and master.exists() and _fresh(master) \
                    and master.stat().st_size < 1.5e9:
                z.write(master, f"out/{master.name}")
                manifest["master"] = f"out/{master.name}"
                _hold(master)
            subbed = OUT / f"{FILM['stem']}_sub.mp4"
            if not isinstance(target, _fe_io.BytesIO) and subbed.exists() and _fresh(subbed) \
                    and subbed.stat().st_size < 1.5e9:
                z.write(subbed, f"out/{subbed.name}")
                manifest["masterSub"] = f"out/{subbed.name}"
                _hold(subbed)
            for sp in sorted(OUT.glob("*.srt")):
                z.write(sp, f"out/{sp.name}")
                lang = _fe_re.search(r"\.([a-z]{2})\.srt$", sp.name)
                manifest["srt"][lang.group(1) if lang else "xx"] = f"out/{sp.name}"
            for tp in sorted(OUT.glob("thumbnail*.jpg")):
                z.write(tp, f"out/{tp.name}")
                manifest["thumbs"].append(f"out/{tp.name}")
            if (OUT / "youtube_upload.md").exists():
                z.write(OUT / "youtube_upload.md", "out/youtube_upload.md")
                manifest["notes"] = "out/youtube_upload.md"
            if (WORK / "run_log.jsonl").exists():                   # seconds really spent per picture and per clip
                z.write(WORK / "run_log.jsonl", "run_log.jsonl")
                manifest["log"] = "run_log.jsonl"

            z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8"))
        return manifest, held

    def build_frontend_zip(scope="all"):
        """The whole result package as bytes (for the download button)."""
        buf = _fe_io.BytesIO()
        _build(scope, buf)
        return buf.getvalue()

    def ship_results(scope="new", wait=True):
        """Write a package of what is new to avp_full/out/packages/ and, when a sync target is set, send it there.
        Returns (path or None, a note in Vietnamese for the page)."""
        PACKAGES.mkdir(parents=True, exist_ok=True)
        code = FRONTEND_CFG.get("code", "A001")
        part = 1 + len(list(PACKAGES.glob(f"{code}_ket_qua_{SESSION['id']}_p*.zip")))
        path = PACKAGES / f"{code}_ket_qua_{SESSION['id']}_p{part:02d}.zip"
        _mf, held = _build(scope, path)
        if scope == "new" and not held:
            path.unlink(missing_ok=True)
            return None, "_Không có tranh, clip hay âm thanh mới kể từ gói trước._"
        if scope == "new":
            sent = read_json(_SENT, {})
            sent.update(held)
            _SENT.write_text(json.dumps(sent), encoding="utf-8")
        size = path.stat().st_size
        res = sync_put(f"{code}/results/{path.name}", path, f"gói {path.name} ({size / 1e6:.0f} MB)", wait=wait)
        try:
            status_push(force=True, package={"name": path.name, "size": size, "at": _fe_time.time(),
                                             "files": len(held), "sync": res})
        except Exception:
            pass
        where = f"`avp_full/out/packages/{path.name}`"
        if res in ("sent", "queued"):
            note = (f"**Đã {'ghi' if res == 'sent' else 'xếp hàng ghi'} gói `{path.name}` ({size / 1e6:.0f} MB, "
                    f"{len(held)} file mới) ra `{SYNC_TARGET}`.** Xưởng phim trên máy sẽ tự nhận.")
        elif res:
            note = (f"**Không ghi được ra `{SYNC_TARGET}`:** `{res}`. Gói vẫn nằm ở {where}: tải bằng nút bên dưới "
                    "hoặc từ bảng Files.")
        else:
            note = (f"Gói phần mới: {where} ({size / 1e6:.0f} MB, {len(held)} file). Chưa đặt nơi đồng bộ nên hãy "
                    "tải bằng nút bên dưới; xưởng phim trên máy tự nhận file khi nó nằm trong thư mục Downloads.")
        return path, note

    def part_downloads():
        """One download button per part package written in this session (about 6 clips each), oldest first.
        The whole film as one zip is built in memory when the button is pressed; on molab that took too long and the
        download failed with error 524 shortly before the session ended. The parts are already on disk, so each
        button only reads a file."""
        code = FRONTEND_CFG.get("code", "A001")
        out = []
        for pp in sorted(PACKAGES.glob(f"{code}_ket_qua_*_p*.zip")):
            out.append(mo.download(data=(lambda pp=pp: pp.read_bytes()), filename=pp.name, mimetype="application/zip",
                                   label=f"Phần {pp.stem.rsplit('_p', 1)[-1]} ({pp.stat().st_size / 1e6:.0f} MB)"))
        return out

    return build_frontend_zip, part_downloads, ship_results


@app.cell
def _(amb_pick, AUDIO, budget_in, build_frontend_zip, build_mix, CHARACTERS, clip_audio_files, clip_in_use,
      director_cb, draw_sheets, draw_stills, encode_prompts, error_report, fe_run_btn, FILM, flush_writes, FRONTEND_CFG,
      H3_MODELS, h3_run, json, lib_clip, lib_forget_stills, log_event, make_clip_part, make_final, make_score, mo,
      music_pick, narration, OUT, part_downloads, read_json, report_table, SCORE, score_files, ship_results,
      shot_parts_on_disk,
      shots, SPEED_MODES, sr_cb, sr_parts, status_begin, status_end, steps_pick, still_path, sync_put, SYNC_TARGET,
      thumb, time, torch, units, upscale_units, video_prompt, WORK):
    # ---------------------------------------------------------------- 7b. guided runner for frontend queue
    mo.stop(not fe_run_btn.value, mo.md(""))
    _fp = FRONTEND_CFG["plan"]
    _by = {s["id"]: s for s in shots}
    _steps = steps_pick.value
    _is_h3 = SPEED_MODES[_steps][3] in H3_MODELS
    _cfg = list(SPEED_MODES[_steps][:4]) + ([list(SPEED_MODES[_steps][4])] if _is_h3 else [])
    _logs = [f"- **Giọng đọc:** đã sẵn sàng ({narration['total_s']:.1f} s, giọng `{narration['voice']}`)."]
    _preview_stills = []
    _preview_clips = []
    _final_out = mo.md("")

    def _fe_units(ids):
        return [u for u in units if u["id"] in ids or any(m["id"] in ids for m in u.get("members", []))]

    def _fe_still(s):
        return still_path(_by, s["still_id"])

    _ck = {"n": 0, "t": time.time()}

    def _checkpoint():
        """Every 6 clips or 10 minutes the finished part goes out, so a session that is cut off loses little."""
        _ck["n"] += 1
        if _ck["n"] >= 6 or time.time() - _ck["t"] > 600:
            _ck.update(n=0, t=time.time())
            try:
                ship_results("new", wait=False)    # sent by the background thread: the GPU goes straight on
            except Exception:
                pass

    try:
        for _fname, _vals in (("redraws.json", _fp["redo"].get("stills") or {}),
                              ("clip_redo.json", _fp["redo"].get("clips") or {})):
            _cur = read_json(WORK / _fname, {})
            _bump = {_k: int(_n) for _k, _n in _vals.items() if int(_n) > int(_cur.get(_k, 0))}
            if _bump:
                _cur.update(_bump)
                (WORK / _fname).write_text(json.dumps(_cur), encoding="utf-8")
                _logs.append(f"- **Bản làm lại:** {', '.join(f'{_k} (lần {_n + 1})' for _k, _n in sorted(_bump.items()))}.")
        # frames queued to be drawn again must not be shadowed by the copy brought back in step 0e
        lib_forget_stills(list((_fp["redo"].get("stills") or {})) + ["sheet_" + _x for _x in _fp["sheet_ids"]])
        _need_sheets = set(_fp["sheet_ids"])
        if SPEED_MODES[_steps][3] == "pika_ref":
            _need_sheets |= set(CHARACTERS)
        if _need_sheets:
            _ns = draw_sheets(only=_need_sheets)
            if _ns:
                _logs.append(f"- **Bảng nhân vật:** đã vẽ {_ns} bảng.")

        _clip_targets = set(_fp["clip_ids"]) | set(_fp["director_ids"])
        _run_units = (
            [u for u in units if not (_fe_still(u).exists() and (
                all(p.exists() for p in shot_parts_on_disk(u, _fe_still(u), _steps)) or lib_clip(u["id"]) is not None))]
            if _fp["want_all_clips"] else (_fe_units(_clip_targets) if _clip_targets else [])
        )
        _still_targets = set()
        for _id in _fp["still_ids"]:
            if _id in _by:
                _still_targets.add(_by[_id]["still_id"])
        for _u in _run_units:
            _still_targets.add(_u["still_id"])
        if _fp["want_all_stills"]:
            status_begin("still", len({s["still_id"] for s in shots}), "Vẽ tất cả tranh còn thiếu")
            with mo.status.spinner(title="Đang vẽ tất cả tranh còn thiếu..."):
                _nst = draw_stills(shots)
            _logs.append(f"- **Tranh khởi đầu:** đã vẽ {_nst} tranh mới.")
        elif _still_targets:
            status_begin("still", len(_still_targets), "Vẽ tranh cho hàng đợi")
            with mo.status.progress_bar(total=max(1, len(_still_targets)), title="Đang vẽ tranh cho hàng đợi Frontend") as _bar:
                _nst = draw_stills(shots, only=_still_targets, progress=_bar)
            _logs.append(f"- **Tranh khởi đầu:** đã vẽ {_nst} tranh mới (trên {len(_still_targets)} tranh cần dùng).")
            for _sid in sorted(_still_targets)[:6]:
                _sp = still_path(_by, _sid)
                if _sp.exists():
                    _preview_stills.append(mo.vstack([mo.image(src=thumb(_sp, 260)), mo.md(f"**{_sid}**")]))

        try:        # narration and frames out before the hours of clips: a session cut during them keeps those
            ship_results("new", wait=False)
        except Exception:
            pass

        if _fp["director_ids"] and (WORK / "h3_prompts.json").exists():
            _hp = read_json(WORK / "h3_prompts.json", {})
            for _u in _fe_units(set(_fp["director_ids"])):
                _hp.pop(_u["id"], None)
            (WORK / "h3_prompts.json").write_text(json.dumps(_hp, ensure_ascii=False, indent=1), encoding="utf-8")

        if _run_units:
            _deadline = time.time() + 60 * float(budget_in.value)
            status_begin("clip", len(_run_units), "Tạo clip theo hàng đợi")
            if _is_h3:
                def _on_fe_clip(s, nf, wall, util, vram):
                    log_event(stage="clip", shot=s["id"], part=0, frames=nf, mode=_cfg, wall_s=round(wall, 1),
                              peak_vram_gib=round(vram, 1), gpu_util=util)
                    _checkpoint()
                with mo.status.progress_bar(total=len(_run_units), title="Đang tạo clip theo hàng đợi Frontend",
                                            show_eta=True, show_rate=True) as _bar:
                    _nc, _cnote = h3_run(_run_units, _fe_still, _steps, progress=_bar, deadline=_deadline,
                                         on_clip=_on_fe_clip, direct=director_cb.value,
                                         status=lambda t: _bar.update(increment=0, subtitle=t))
                _logs.append(f"- **Clip H3:** đã tạo {_nc}/{len(_run_units)} clip mới. {_cnote}")
            else:
                _emb = encode_prompts([video_prompt(s, _k) for s in _run_units for _k in range(len(s["parts"]))],
                                      SPEED_MODES[_steps][3])
                _nc = 0
                with mo.status.progress_bar(total=sum(len(s["parts"]) for s in _run_units),
                                            title="Đang tạo clip theo hàng đợi Frontend") as _bar:
                    for _s in _run_units:
                        if time.time() > _deadline:
                            break
                        for _k in range(len(_s["parts"])):
                            torch.cuda.reset_peak_memory_stats()
                            _p, _wall, _util, _note = make_clip_part(_s, _k, _fe_still(_s), _steps, _emb)
                            if _wall:
                                _vram = torch.cuda.max_memory_allocated() / 2**30
                                log_event(stage="clip", shot=_s["id"], part=_k, frames=_s["parts"][_k], mode=_cfg,
                                          wall_s=round(_wall, 1), peak_vram_gib=round(_vram, 1), gpu_util=_util)
                            _bar.update()
                        _nc += 1
                        _checkpoint()
                flush_writes()
                _logs.append(f"- **Clip:** đã xử lý {_nc}/{len(_run_units)} clip.")
            for _u in _run_units[:4]:
                _f = shot_parts_on_disk(_u, _fe_still(_u), _steps)[0]
                if _f.exists():
                    _preview_clips.append(mo.vstack([mo.md(f"**{_u['id']}**"), mo.video(src=_f.read_bytes(), controls=True, loop=True, width=360)]))

        _again_secs = set(_fp["score_ids"])
        if _again_secs and music_pick.value == "model":
            # sections asked to be composed again: move their counters on to the take the studio is waiting for
            # (once per source file: pressing the button again must not compose them a third time)
            _smark = SCORE / f"again_{FILM['source_id'] or 'file'}.done"
            if not _smark.exists():
                SCORE.mkdir(parents=True, exist_ok=True)
                _cur = read_json(SCORE / "redo.json", {})
                for _sec in _again_secs:
                    _cur[str(_sec)] = max(int(_cur.get(str(_sec), 0)) + 1,
                                          int((_fp["redo"].get("scores") or {}).get(str(_sec), 0)))
                (SCORE / "redo.json").write_text(json.dumps(_cur), encoding="utf-8")
                _smark.write_text("1", encoding="utf-8")
            status_begin("score", len(_again_secs), "Soạn lại nhạc")
            with mo.status.spinner(title="Đang soạn lại nhạc các phần đã chọn..."):
                _nsc = make_score(narration, only=_again_secs)
            _logs.append(f"- **Nhạc:** đã soạn lại {_nsc} phần ({', '.join(str(_x) for _x in sorted(_again_secs))}).")
        if _fp["want_mix"] or _fp["want_render"] or _again_secs:
            if music_pick.value == "model":
                with mo.status.spinner(title="Đang kiểm tra / soạn nhạc nền..."):
                    make_score(narration)
            _score = score_files(narration) if music_pick.value == "model" else {}
            _clip_audio = []
            for _u in units:
                _w = clip_audio_files(_u, _fe_still(_u))
                if _w is not None:
                    _clip_audio.append((_u["start"], _u["frames"] / 24.0, _w, _u["int"]))
            with mo.status.spinner(title="Đang trộn âm thanh..."):
                _mi = build_mix(narration, amb_pick.value, _clip_audio, {_k: _v[0] for _k, _v in _score.items()})
            _l = _mi["loudness"]
            _logs.append(f"- **Trộn âm thanh:** xong ({_l['I']:.1f} LUFS, đỉnh {_l['TP']:.1f} dBTP)."
                         + (f" Không có hiệu ứng tên: {', '.join(_mi['sfx_unknown'])}." if _mi.get("sfx_unknown") else ""))
            _want_sr = bool(_fp["want_upscale"] or sr_cb.value)
            if _fp["want_render"] and _want_sr:
                _modes = [_steps] + [m for m in SPEED_MODES if m != _steps]
                _sr_todo = []
                for _u in units:
                    _got = clip_in_use(_u, _fe_still(_u), _modes)
                    if _got and not sr_parts(_u, _got[0])[1]:
                        _sr_todo.append((_u, _got[0]))
                if _sr_todo:
                    status_begin("upscale", len(_sr_todo), "Tăng nét clip bằng model")
                    with mo.status.progress_bar(total=len(_sr_todo), title="Đang tăng nét clip bằng model",
                                                show_eta=True, show_rate=True) as _bar:
                        _nsr, _srnote = upscale_units(_sr_todo, time.time() + 60 * float(budget_in.value), _bar)
                    _logs.append(f"- **Tăng nét:** {_nsr}/{len(_sr_todo)} clip. {_srnote}")
            if _fp["want_render"]:
                status_begin("render", 1, "Dựng video 1080p")
                with mo.status.spinner(title="Đang dựng video 1080p và kiểm tra (vài phút)..."):
                    _rep = make_final(narration, _mi, _steps, use_sr=_want_sr)
                log_event(stage="render", wall_s=_rep["wall_s"])
                if SYNC_TARGET:     # the finished files also as plain files on Drive, ready to watch or post
                    for _ff in ([OUT / f"{FILM['stem']}_clean.mp4", OUT / f"{FILM['stem']}_sub.mp4"]
                                + sorted(OUT.glob("*.srt")) + sorted(OUT.glob("thumbnail*.jpg"))
                                + [OUT / "youtube_upload.md", OUT / "checks.json"]):
                        if _ff.exists():
                            sync_put(f"{FILM['code']}/final/{_ff.name}", _ff, f"{_ff.name} "
                                     f"({_ff.stat().st_size / 1e6:.0f} MB)")
                _logs.append(f"- **Video cuối:** {_rep['size_mb']} MB, dựng trong {_rep['wall_s']} s, "
                             + ("mọi kiểm tra đều đạt." if _rep["all_ok"] else "**có mục kiểm tra chưa đạt (bảng bên dưới).**")
                             + " Mục 7 và 8 phía trên/dưới chỉ hiện kết quả mới sau khi các ô đó chạy lại; file đã có "
                               "trong gói kết quả.")
                _final_out = mo.vstack([
                    mo.md(report_table(_rep)),
                    mo.video(src=(OUT / "preview_540p.mp4").read_bytes(), controls=True, width=720)
                    if (OUT / "preview_540p.mp4").exists() else mo.md(""),
                ])
    except Exception:
        status_end("Dừng vì lỗi ở hàng đợi", ok=False)
        mo.stop(True, error_report("frontend_queue"))

    _ = (AUDIO, SCORE)
    _zip_name = f"{FRONTEND_CFG.get('code', 'A001')}_ket_qua_frontend.zip"
    _ship_path, _ship_note = ship_results("new")
    status_end("Đã chạy xong hàng đợi")
    _parts = part_downloads()
    _dl = _parts + [mo.download(data=build_frontend_zip, filename=_zip_name, mimetype="application/zip",
                                label="Gói đầy đủ một file (chỉ cho lần thử ít cảnh)")]
    mo.vstack([
        mo.md("### Đã chạy xong hàng đợi từ Frontend\n\n" + "\n".join(_logs) + "\n\n" + _ship_note),
        mo.md(f"**Tải về ngay, từng phần một** ({len(_parts)} phần): bấm một nút, chờ file tải xong rồi bấm nút kế. "
              "Xưởng phim tự nhận từng phần trong thư mục Downloads. Hết phiên molab là mất các file này."),
        mo.hstack(_dl, justify="start", wrap=True),
        mo.hstack(_preview_stills, wrap=True) if _preview_stills else mo.md(""),
        mo.hstack(_preview_clips, wrap=True) if _preview_clips else mo.md(""),
        _final_out,
    ])
    return


@app.cell
def _(AUDIO, build_frontend_zip, CLIPS, FILM, FRONTEND_CFG, mo, OUT, part_downloads, ship_btn, ship_results, STILLS,
      WORK):
    # ---------------------------------------------------------------- 8. downloads
    import io as _io
    import zipfile as _zf

    _final = OUT / f"{FILM['stem']}_clean.mp4"
    _srt = OUT / f"{FILM['stem']}.en.srt"
    _thumb_path = OUT / "thumbnail.jpg"
    _notes = OUT / "youtube_upload.md"

    def _zip():
        buf = _io.BytesIO()
        with _zf.ZipFile(buf, "w", _zf.ZIP_STORED) as z:
            for p in [_srt, _srt.with_name(_srt.name.replace(".en.", ".vi.")), _thumb_path,
                      _thumb_path.with_name("thumbnail_no_text.jpg"), _notes, OUT / "checks.json"]:
                if p.exists():
                    z.write(p, p.name)
            for p in sorted(STILLS.glob("*.png")):
                z.write(p, f"stills/{p.name}")
            for name in ("run_log.jsonl", "narration.json", "narration_voxcpm.json", "h3_prompts.json",
                         "last_error.txt", "redraws.json", "clip_redo.json"):
                if (WORK / name).exists():
                    z.write(WORK / name, name)
        return buf.getvalue()

    def _zip_clips():
        buf = _io.BytesIO()
        with _zf.ZipFile(buf, "w", _zf.ZIP_STORED) as z:
            for p in sorted(CLIPS.glob("*.mp4")):
                if not p.name.endswith(".part.mp4"):
                    z.write(p, f"clips/{p.name}")
            for p in sorted(CLIPS.glob("*.wav")):                     # the scene sound of the H3 clips
                z.write(p, f"clips/{p.name}")
            for p in sorted((AUDIO / "stems").glob("*.wav")):         # voice, music, effects, mix without music
                z.write(p, f"stems/{p.name}")
            for p in sorted((AUDIO / "score").glob("sec*.wav")):      # the composed music cues
                if not p.name.endswith(".preview.wav"):
                    z.write(p, f"score/{p.name}")
        return buf.getvalue()

    _fe_zip_name = f"{FRONTEND_CFG.get('code', 'A001')}_ket_qua_frontend.zip"
    _items = [
        mo.download(data=build_frontend_zip, filename=_fe_zip_name, mimetype="application/zip",
                    label=f"Gói kết quả một file ({_fe_zip_name}, chỉ cho lần thử ít cảnh)"),
    ]
    if _final.exists():
        _items.append(mo.download(data=lambda: _final.read_bytes(), filename=_final.name, mimetype="video/mp4",
                                  label=f"Video cuối ({_final.stat().st_size / 1e6:.0f} MB)"))
    for _p, _m in ((_srt, "text/plain"), (_thumb_path, "image/jpeg"), (_notes, "text/markdown")):
        if _p.exists():
            _items.append(mo.download(data=_p.read_bytes(), filename=_p.name, mimetype=_m, label=_p.name))
    for _n in ("narration.json", "narration_voxcpm.json"):         # real line timings, for the studio frontend
        if (WORK / _n).exists():
            _items.append(mo.download(data=(WORK / _n).read_bytes(), filename=_n, mimetype="application/json",
                                      label=_n))
    _items.append(mo.download(data=_zip, filename=f"{FILM['code']}_v2_stills_logs.zip", label="Tranh + nhật ký (zip)"))
    _items.append(mo.download(data=_zip_clips, filename=f"{FILM['code']}_v2_clips.zip", label="Tất cả clip + tiếng cảnh + nhạc + rãnh âm thanh riêng (zip)"))
    _ship_note = ""
    if ship_btn.value:
        _sp, _ship_note = ship_results("new")
    _parts = part_downloads()
    mo.vstack([mo.md("## 8. Tải về\n\n**Gói kết quả** chứa tranh, clip, giọng đọc, nhạc, rãnh âm thanh riêng, bản trộn, "
                     "phụ đề, ảnh bìa, bảng kiểm tra và nhật ký thời gian chạy. Xưởng phim trên máy tự nhận gói này khi "
                     "nó rơi vào thư mục Downloads hoặc nơi đồng bộ, rồi xếp vào đúng thư mục của phim. Tải video gốc "
                     "và phụ đề về máy **trước khi tắt phiên**: file do notebook ghi ra bị xóa khi phiên kết thúc."),
               mo.hstack([ship_btn, mo.md(_ship_note)], justify="start"),
               mo.md(f"**Các phần kết quả của phiên này ({len(_parts)} phần, mỗi phần khoảng 6 clip).** Bấm "
                     "**Đóng gói phần mới và gửi về máy** trước để gom nốt phần cuối, rồi tải lần lượt từng phần: "
                     "bấm một nút, chờ tải xong rồi bấm nút kế." if _parts else
                     "_Chưa có phần kết quả nào. Bấm **Đóng gói phần mới và gửi về máy** để tạo._"),
               mo.hstack(_parts, wrap=True) if _parts else mo.md(""),
               mo.md("**File lẻ:**"),
               mo.hstack(_items, wrap=True)])
    return


if __name__ == "__main__":
    app.run()

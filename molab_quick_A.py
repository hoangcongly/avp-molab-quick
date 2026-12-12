# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marimo",
#     "numpy",
#     "torch",
#     "soundfile",
#     "imageio-ffmpeg",
#     "opencv-python-headless",
#     "pillow",
#     "diffusers>=0.36",
#     "transformers",
#     "accelerate",
#     "safetensors",
#     "huggingface_hub",
#     "kokoro>=0.9.4",
#     "font-source-serif-pro",
#     "font-source-sans-pro",
# ]
# ///
#
# molab_quick_A.py - A001 demo (~80 s) "Son Tinh and Thuy Tinh", self-contained marimo notebook.
#
# CÁCH CHẠY (xem thêm HUONG_DAN_MOLAB.md):
#   1. Đưa file này vào molab (cách được tài liệu molab mô tả: nút "new notebook" -> dán URL GitHub của file).
#   2. Bật GPU: nút "notebook specs" trên thanh tiêu đề -> chọn GPU (RTX Pro 6000, 96 GB).
#   3. Chạy từng ô từ trên xuống. Ô nào nặng cũng có nút bấm riêng: đọc ước lượng dung lượng tải rồi mới bấm.
#   4. Ô "Kiểm tra môi trường" báo thiếu gói nào thì cài theo lời nhắc của marimo (hoặc bảng "Packages" ở thanh bên);
#      nếu không được thì bấm nút dự phòng "Cài gói còn thiếu".
#   5. Nghe 3 giọng đọc, chọn 1. Xem 2 phương án cho mỗi cảnh, chọn 1. Rồi bấm "Dựng video".
#   6. Xem thử video ngay trong notebook và bấm nút tải MP4 về máy.
#   7. Nếu một ô báo lỗi: chép nguyên khối "COPY THIS BACK" (hoặc file avp_quick/last_error.txt) gửi lại.
#   8. Phải ngồi trước máy trong lúc chạy (molab cấm chạy kiểu "bỏ đó"); hết phiên là mất cache model và file > 1 GB.
#
# TRẠNG THÁI: notebook này CHƯA TỪNG được chạy trên molab. Trên laptop (Windows, RTX 5050 8 GB) mới chỉ chạy thử
# được một phần; HUONG_DAN_MOLAB.md ghi chính xác phần nào đã thử, phần nào chưa.
#
# Rules kept: plain Python in marimo cells only; no servers, ports, tunnels, SSH, ComfyUI, daemons or scheduling.
# Downloads: PyPI packages + Hugging Face model files only. All models: Apache-2.0 (checked 2026-12-12).

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium", app_title="A001 quick demo")


@app.cell
def _():
    import marimo as mo
    return (mo,)


@app.cell
def _(mo):
    mo.md(
        """
        # A001 - bản demo nhanh (~80 giây): *Sơn Tinh and Thủy Tinh*

        **Notebook này CHƯA TỪNG được chạy trên molab.** Hãy chạy **từng ô, từ trên xuống**, và ngồi trước máy
        trong lúc chạy. Mỗi ô nặng có nút bấm riêng và in ra dung lượng sẽ tải trước khi bạn bấm.

        1. Bật GPU ở nút *notebook specs* (thanh tiêu đề).
        2. Ô **Kiểm tra môi trường**: xem GPU, VRAM, đĩa trống, gói còn thiếu.
        3. Ô **Giọng đọc**: nghe 3 giọng, chọn 1.
        4. Ba ô **Tranh**: mỗi ô vài cảnh, 2 phương án mỗi cảnh. Rồi chọn phương án ở ô **Chọn tranh**.
        5. Ô **Dựng video**: chuyển động Ken Burns + phụ đề + ghép tiếng. Xem thử và tải MP4.

        Nếu có lỗi: chép nguyên khối **COPY THIS BACK** gửi lại. Kịch bản là bản nháp AI chưa kiểm chứng;
        video này là bản thử chất lượng, không phải bản để đăng.
        """
    )
    return


@app.cell
def _():
    # ---------------------------------------------------------------- settings + episode content
    import os
    from pathlib import Path

    WORK = Path(os.environ.get("AVP_QUICK_WORK", Path.cwd() / "avp_quick")).resolve()
    HF_CACHE = WORK / "hf_cache"          # model files (lost when the molab session ends)
    CACHE = WORK / "cache"                # generated audio / images, keyed by content hash
    OUT = WORK / "out"
    for _p in (WORK, HF_CACHE, CACHE, OUT):
        _p.mkdir(parents=True, exist_ok=True)
    # transformers >= 5 otherwise fetches optional compiled "hub kernels"; keep to plain PyTorch (as tested).
    os.environ["USE_HUB_KERNELS"] = "NO"

    # Image model precision. "full" = official bf16 weights (96 GB card).
    # "gguf" = 6-bit GGUF transformer + text encoder split GPU/CPU (how it was run on the 8 GB laptop).
    IMAGE_MODE = os.environ.get("AVP_QUICK_IMAGE_MODE", "full")
    IMG_W, IMG_H = 1536, 864              # native generation size (16:9); upscaled to 1920x1080 with Lanczos
    STEPS = 8                             # Z-Image-Turbo: 8 model calls, CFG 0
    VID_W, VID_H, FPS = 1920, 1080, 30
    XFADE_S, ZOOM, CRF = 0.5, 0.12, 19

    MODELS = {   # pinned revisions; licences read from the Hugging Face model cards on 2026-12-12
        "kokoro": ("hexgrad/Kokoro-82M", "f3ff3571791e39611d31c381e3a41a3af07b4987", "apache-2.0"),
        "zimage": ("Tongyi-MAI/Z-Image-Turbo", "f332072aa78be7aecdf3ee76d5c247082da564a6", "apache-2.0"),
        "zimage_gguf": ("unsloth/Z-Image-Turbo-GGUF", "b40f712c569ecfff42f2307dcc43399ae1d71318", "apache-2.0"),
    }
    GGUF_FILE = "z-image-turbo-Q6_K.gguf"

    TITLE = "Sơn Tinh and Thủy Tinh"
    SUBTITLE = "Why the Red River Floods Every Year"
    AI_DISCLOSURE = ("Quality test, not for publication. Illustrations and narration voice in this video were "
                     "generated with AI tools; the script is an AI-written draft that has not been fact-checked.")
    SOURCES = ["Lĩnh Nam chích quái (14th-15th century compilation)", "Đại Việt sử ký toàn thư"]

    # display text -> TTS respelling (edit by ear)
    # Chosen by ear by the channel owner on 2026-12-13 (was Twee Tin / Sun Tin / Mee Nuh-ung).
    LEXICON = [("Thủy Tinh", "Twee Ting"), ("Sơn Tinh", "Sun Ting"), ("Mỵ Nương", "Mee Nung"),
               ("Tản Viên", "Tahn Vee-en"), ("Hùng", "Hoong")]
    # alternative respellings to compare by ear in the optional "Thử phiên âm" cell (not used for the video)
    _rest = [("Tản Viên", "Tahn Vee-en"), ("Hùng", "Hoong")]
    LEXICON_ALT = {
        "Bản chính (Twee Ting / Sun Ting / Mee Nung)": LEXICON,
        "Bản cũ (Twee Tin / Sun Tin / Mee Nuh-ung)":
            [("Thủy Tinh", "Twee Tin"), ("Sơn Tinh", "Sun Tin"), ("Mỵ Nương", "Mee Nuh-ung")] + _rest,
        "Thử 2 (Twee Ting / Suhn Ting / Mee Nuong)":
            [("Thủy Tinh", "Twee Ting"), ("Sơn Tinh", "Suhn Ting"), ("Mỵ Nương", "Mee Nuong")] + _rest,
    }

    VOICES = [  # slot, Kokoro voice, language code (a = US, b = UK), speed
        ("voice1", "bm_george", "b", 0.95),
        ("voice2", "af_heart", "a", 0.95),
        ("voice3", "am_michael", "a", 0.95),
    ]
    LEAD_IN_S, PAUSE_S, TAIL_S = 0.8, 0.45, 2.0

    # (id, display text, pause after in seconds or None for the default)
    # Pause rhythm (edited after a listening review): tight between the action beats (6-8), a longer beat of
    # 1.0-1.3 s only before the punch lines (9, 12, 13), and a 3 s gap after 3 that holds the title card.
    SENTENCES = [
        (1, "Every summer, the Red River rises.", 0.8),
        (2, "For centuries, the people of northern Vietnam have had a name for the one who sends the water.", None),
        (3, "They call him Thủy Tinh, the lord of the waters, and they say he is still fighting over a wedding he lost.", 3.0),
        (4, "The story begins at the court of the eighteenth Hùng king, who had a daughter named Mỵ Nương, and no idea whom she should marry.", None),
        (5, "One day, two strangers arrived to ask for her hand.", 0.35),
        (6, "The first was Sơn Tinh, spirit of Mount Tản Viên.", 0.3),
        (7, "When he waved toward the east, sandbanks rose from the river. When he waved toward the west, hills climbed out of the plain.", 0.35),
        (8, "The second was Thủy Tinh. He called the wind, and it came. He called the rain, and it fell.", 1.2),
        (9, "The king could not choose.", 0.5),
        (10, "So he set a bride price no mortal could pay: an elephant with nine tusks, a rooster with nine spurs, and a horse with nine red manes.", None),
        (11, "Whoever brought them first, at dawn, would marry the princess.", 1.3),
        (12, "One of them arrived before the sun.", 1.0),
        (13, "The other arrived too late, and he has never forgiven it.", None),
    ]

    STYLE = ("Traditional ink-wash and gouache illustration on aged paper, muted earth palette with indigo and "
             "vermilion accents, woodblock-print-inspired linework, flat layered perspective, soft paper grain. "
             "Hand-painted and stylized, not photorealistic. The picture contains no text, no letters, no "
             "calligraphy, no seal stamps, no signature, no watermark, no border and no modern objects.")

    # Style block for shots that are redrawn after the first review (S11, S12a, S12b and anything listed in
    # USE_REVISED). The approved shots keep STYLE above, unchanged, so that the same pictures come back.
    STYLE_REDRAW = ("Traditional Vietnamese ink-wash and mineral pigment illustration on aged paper, muted earth "
                    "palette with indigo and vermilion accents, fine brush linework, flat layered perspective, soft "
                    "paper grain. Full-bleed edge-to-edge composition, the painting fills the whole frame, no paper "
                    "border, no cream frame, no margins. Any people, buildings and objects belong to the Đông Sơn and "
                    "Lạc Việt culture of Bronze Age northern Vietnam, with weathered thatched roofs, stilt houses "
                    "and upright bronze drums, never Chinese court costume or palace architecture, and not a "
                    "Japanese ukiyo-e print. Hand-painted and stylized, not photorealistic. The picture contains no "
                    "text, no letters, no calligraphy, no seal stamps, no signature, no watermark and no modern "
                    "objects.")

    # id, first sentence, phrase where the shot starts (None = start of the sentence), motion, seeds, prompt
    # "S03" is the title card, not a painting: it sits in the pause after sentence 3 and reuses the S02 still
    # as a dark backdrop (S02 itself stays on screen through sentences 2 and 3).
    SHOTS = [
        ("S01", 1, None, "push_in", (1101, 1102), "A wide river in flood at dusk in the Red River delta, swollen brown water spreading across the lowlands, long earthen dikes, bamboo groves and thatched stilt houses standing in the water, a small empty wooden boat tied to a post, heavy clouds low on the horizon, last amber light on the water"),
        ("S02", 2, None, "pan_up", (1201, 1202), "A vast dark storm cloud towering above a wide river, the shape of the cloud faintly suggesting a tall robed figure with flowing sleeves, curtains of rain falling to the water, tiny thatched houses on the far bank for scale"),
        ("S03", 3, None, "push_in", (), ""),
        ("S04", 4, None, "pull_out", (1401, 1402), "Interior of a Bronze Age royal hall of the ancient Văn Lang kingdom in northern Vietnam, a king seated on a raised wooden dais under a tall thatched timber roof with upturned eaves, large Đông Sơn bronze drums with a star pattern on the drum face standing beside the dais, attendants with feathered headdresses standing at both sides, wide view, small figures"),
        ("S05", 4, "who had a daughter", "pan_right", (1501, 1502), "A young princess seen only as a dark silhouette behind a woven bamboo screen, warm lamp light glowing through the screen, long hair, simple ancient robe, quiet timber room, a clay pot with an orchid in the foreground"),
        ("S06", 5, None, "push_in", (1601, 1602), "Two travellers seen from behind, walking side by side along a dirt path toward a wooden palace gate with a thatched roof and a timber palisade, one traveller in earth-brown robes, the other in blue-green robes, morning mist, rice fields, distant hills"),
        ("S07", 6, None, "pan_up", (1701, 1702), "A calm, strong mountain spirit in the form of a tall man in layered earth-toned robes of ochre and brown, long hair tied in a topknot, holding a wooden staff, standing on a rocky ledge, behind him a forested mountain with three peaks rising above the mist, full figure seen from a middle distance"),
        ("S08", 7, None, "pan_left", (1801, 1802), "Sandbanks rising out of a wide river and green hills climbing up from a flat plain, the land visibly lifting in layered terraces, stylized swirling water patterns, birds scattering into the sky, a tiny robed figure with one raised arm standing on a hilltop"),
        ("S09", 8, None, "push_in", (1901, 1902), "A fierce water spirit in the form of a tall man in flowing blue-green robes, his long hair streaming like flowing water, swirling wind and slanting rain around him, dark waves curling at his feet, stormy indigo sky, full figure seen from a middle distance"),
        ("S10", 9, None, "push_in", (2001, 2002), "An ancient king in a simple robe and a bronze-ornamented headdress sitting alone on a low wooden dais, chin resting on one hand, deep in thought, a single oil lamp, long shadows, a bronze drum beside him, seen from the side at a middle distance"),
        # S11 redrawn (the profile view showed only two tusks); S12 split in two so each animal gets its own beat
        ("S11", 10, "an elephant", "push_in", (2111, 2112), "A majestic ancient elephant seen from a three-quarter front angle, with a symmetrical fan of nine long ivory tusks spreading dramatically from its mouth, wearing a weathered crimson ceremonial cloth, standing among misty bamboo groves, traditional Vietnamese ink and mineral pigment painting on aged paper, full-bleed borderless composition, no frame, no margins"),
        ("S12a", 10, "a rooster", "pan_left", (2211, 2212), "Close-up of a fierce, proud rooster standing on earthy ground with multiple sharp golden spurs clearly visible along both legs, rich dark and crimson feathers, traditional ink and mineral pigment painting on aged paper, full-bleed borderless"),
        ("S12b", 10, "and a horse", "pull_out", (2221, 2222), "Wide shot of a noble white horse in full body with a long flowing crimson-red mane and tail standing against misty hills, plenty of empty pale sky above its head and ears, never cropped, traditional ink and mineral pigment painting on aged paper, full-bleed borderless"),
        ("S13", 11, None, "pull_out", (2301, 2302), "Dawn at a wooden palace gate with a thatched roof, pale gold light breaking over the horizon, a single robed figure arriving on the path, seen small in the distance as a dark silhouette, long shadows, mist over the rice fields"),
        ("S14", 13, None, "push_in", (2401, 2402), "A lone figure in blue-green robes standing with his back to the viewer in heavy slanting rain at the edge of a rising river, looking toward a distant mountain with three peaks half hidden in cloud, dark indigo sky"),
    ]
    IMAGE_BATCHES = [["S01", "S02", "S04", "S05"], ["S06", "S07", "S08", "S09"],
                     ["S10", "S11", "S12a", "S12b", "S13", "S14"]]

    # Optional revised versions of shots that were already approved: id -> (new seeds, new prompt). They are
    # used ONLY for the ids listed in USE_REVISED, drawn with STYLE_REDRAW, and replace the approved picture.
    REVISED = {
        "S01": ((1111, 1112), "A wide river in flood at dusk in the Red River delta, swollen brown water spreading across the lowlands, long earthen dikes, bamboo groves and stilt houses standing in the water, weathered brown thatched roofs only, no bright red roofs, a small empty wooden boat tied to a post, heavy clouds low on the horizon, last amber light on the water"),
        "S04": ((1411, 1412), "Interior of a Bronze Age chieftain's hall of the ancient Văn Lang kingdom in northern Vietnam, a Hùng king seated on a low wooden platform under a tall thatched timber roof, bare-chested, wearing a dark red wrapped cloth, bronze arm rings and a tall feathered headdress like the figures engraved on Đông Sơn bronze drums, wide low Đông Sơn bronze drums with a sun-star face and a flared base standing beside the platform, bare-chested attendants in loincloths and feathered headdresses at both sides, wide view, small figures"),
        "S05": ((1511, 1512), "A princess seen strictly as a soft dark silhouette behind a woven bamboo screen, face obscured behind the screen, warm amber oil lamp glowing from behind, long hair, quiet timber room, a clay pot with an orchid in the foreground"),
        "S14": ((2411, 2412), "A lone figure in blue-green robes standing with his back to the viewer in heavy slanting rain at the edge of a rising river, looking toward a distant mountain with three peaks half hidden in cloud, dark stormy slate-blue and deep forest-green mountains under heavy slanting rain, not red mountains, dark indigo sky"),
    }
    USE_REVISED = []        # for example ["S01", "S14"]; leave empty to keep every approved picture

    SHOTS = [s[:4] + REVISED[s[0]] if s[0] in USE_REVISED else s for s in SHOTS]
    SHOT_STYLE = {s[0]: STYLE_REDRAW if s[0] in ("S11", "S12a", "S12b", *USE_REVISED) else STYLE for s in SHOTS}

    # Candidate chosen for each shot after the first review on molab (1 or 2). Shots that are not listed, and
    # shots that are redrawn, start at 1. The radio buttons in the "Chọn tranh" cell can still override this.
    DEFAULT_PICKS = {"S01": "1", "S02": "1", "S04": "2", "S05": "1", "S06": "1", "S07": "1", "S08": "1",
                     "S09": "1", "S10": "2", "S13": "1", "S14": "2"}
    DEFAULT_PICKS = {k: v for k, v in DEFAULT_PICKS.items() if k not in USE_REVISED}
    return (AI_DISCLOSURE, CACHE, CRF, DEFAULT_PICKS, FPS, GGUF_FILE, HF_CACHE, IMAGE_BATCHES, IMAGE_MODE, IMG_H,
            IMG_W, LEAD_IN_S, LEXICON, LEXICON_ALT, MODELS, OUT, PAUSE_S, Path, REVISED, SENTENCES, SHOTS,
            SHOT_STYLE, SOURCES, STEPS, STYLE, STYLE_REDRAW, SUBTITLE, USE_REVISED,
            TAIL_S, TITLE, VID_H, VID_W, VOICES, WORK, XFADE_S, ZOOM, os)


@app.cell
def _(OUT, WORK, mo):
    # ---------------------------------------------------------------- helpers: log, errors, disk
    import hashlib
    import json
    import platform
    import shutil
    import subprocess
    import sys
    import time
    import traceback

    def free_gb(path=WORK):
        """Free space in GB, or None when the system does not report a believable figure (some sandboxes
        answer with a meaningless huge number). Tries the Python call and `df`, keeps the smaller sane value."""
        vals = []
        try:
            vals.append(shutil.disk_usage(path).free / 1e9)
        except Exception:
            pass
        try:
            _r = subprocess.run(["df", "-Pk", str(path)], capture_output=True, text=True, timeout=20)
            vals.append(int(_r.stdout.strip().splitlines()[-1].split()[3]) * 1024 / 1e9)
        except Exception:
            pass
        vals = [v for v in vals if 0 <= v < 1e6]          # more than a million GB is not a real disk
        return min(vals) if vals else None

    def _free_text():
        v = free_gb()
        return (f"{v:.1f} GB" if v is not None else
                "KHÔNG XÁC ĐỊNH ĐƯỢC (hệ thống không báo dung lượng thật; lỗi 'No space left on device' nghĩa là hết đĩa)")

    free_gb.text = _free_text

    def gpu_line():
        try:
            r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,memory.used", "--format=csv,noheader"],
                               capture_output=True, text=True, timeout=20)
            return r.stdout.strip() or r.stderr.strip()[:200] or "nvidia-smi returned nothing"
        except Exception as e:
            return f"nvidia-smi not available ({type(e).__name__})"

    def key_of(*parts):
        return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:20]

    def log_event(stage, item, wall_s, cache_hit, **extra):
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "stage": stage, "item": item,
               "wall_s": round(wall_s, 2), "cache_hit": cache_hit, **extra}
        try:
            import torch
            if torch.cuda.is_available():
                rec["peak_vram_mib"] = round(torch.cuda.max_memory_allocated() / 2**20)
        except Exception:
            pass
        with open(OUT / "run_log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def need_disk(gb, what):
        have = free_gb()
        if have is None:        # cannot be checked here: do not block, the cell text says so
            return
        if have < gb:
            raise RuntimeError(f"Not enough free disk for {what}: need about {gb:.0f} GB, have {have:.1f} GB "
                               f"under {WORK}. Free space or choose a smaller option, then run this cell again.")

    def error_report(stage):
        """Markdown block the user can copy back verbatim. Also saved to last_error.txt."""
        tb = traceback.format_exc()
        vers = []
        for m in ("torch", "diffusers", "transformers", "accelerate", "kokoro", "marimo", "numpy"):
            try:
                vers.append(f"{m}={__import__('importlib.metadata').metadata.version(m)}")
            except Exception:
                vers.append(f"{m}=?")
        text = (f"COPY THIS BACK\nstage: {stage}\npython: {sys.version.split()[0]} on {platform.platform()}\n"
                f"gpu: {gpu_line()}\nfree disk: {free_gb.text()}\n{' '.join(vers)}\n\n{tb[-6000:]}")
        (WORK / "last_error.txt").write_text(text, encoding="utf-8")
        return mo.md(f"### Lỗi ở bước `{stage}` - chép nguyên khối dưới đây gửi lại\n\n```text\n{text}\n```")

    return (error_report, free_gb, gpu_line, hashlib, json, key_of, log_event, need_disk, platform, shutil,
            subprocess, sys, time)


@app.cell
def _(IMAGE_MODE, WORK, free_gb, gpu_line, mo, platform, sys):
    # ---------------------------------------------------------------- 1. environment check
    import importlib.util as _ilu

    REQUIRED = {  # import name -> PyPI package
        "numpy": "numpy", "torch": "torch", "soundfile": "soundfile", "imageio_ffmpeg": "imageio-ffmpeg",
        "cv2": "opencv-python-headless", "PIL": "pillow", "diffusers": "diffusers", "transformers": "transformers",
        "accelerate": "accelerate", "safetensors": "safetensors", "huggingface_hub": "huggingface_hub",
        "kokoro": "kokoro", "misaki": "misaki", "phonemizer": "phonemizer-fork", "espeakng_loader": "espeakng-loader",
        "loguru": "loguru", "font_source_serif_pro": "font-source-serif-pro",
        "font_source_sans_pro": "font-source-sans-pro",
    }
    if IMAGE_MODE == "gguf":
        REQUIRED["gguf"] = "gguf"

    def missing_packages():
        out = []
        for mod, pkg in REQUIRED.items():
            try:
                found = _ilu.find_spec(mod) is not None
            except Exception:
                found = False
            if not found:
                out.append(pkg)
        return out

    _missing = missing_packages()
    _ram = "?"
    try:
        with open("/proc/meminfo") as _f:
            _ram = f"{int(_f.readline().split()[1]) / 1e6:.0f} GB"
    except Exception:
        pass
    _py_ok = sys.version_info < (3, 13)
    mo.md(f"""
    ## 1. Kiểm tra môi trường

    | | |
    |---|---|
    | Python | `{sys.version.split()[0]}` on `{platform.system()}` {"" if _py_ok else "- **>= 3.13: gói `kokoro` có thể không cài được theo cách thường; dùng nút dự phòng bên dưới**"} |
    | GPU | `{gpu_line()}` |
    | RAM | {_ram} |
    | Đĩa trống | **{free_gb.text()}** tại `{WORK}` (cần khoảng 40 GB cho chế độ `full`) |
    | Chế độ tranh | `{IMAGE_MODE}` |
    | Gói còn thiếu | {", ".join(f"`{p}`" for p in _missing) if _missing else "không thiếu gói nào"} |

    Nếu dòng GPU không có *RTX Pro 6000* / 96 GB: bật GPU ở nút *notebook specs* rồi chạy lại ô này.
    """)
    return REQUIRED, missing_packages


@app.cell
def _(mo):
    install_btn = mo.ui.run_button(label="(Dự phòng) Cài gói còn thiếu bằng uv / pip", kind="warn")
    narr_btn = mo.ui.run_button(label="Tạo giọng đọc (3 giọng)", kind="success")
    img_btn1 = mo.ui.run_button(label="Vẽ tranh - nhóm 1", kind="success")
    img_btn2 = mo.ui.run_button(label="Vẽ tranh - nhóm 2", kind="success")
    img_btn3 = mo.ui.run_button(label="Vẽ tranh - nhóm 3", kind="success")
    render_btn = mo.ui.run_button(label="Dựng video", kind="success")
    return img_btn1, img_btn2, img_btn3, install_btn, narr_btn, render_btn


@app.cell
def _(WORK, install_btn, missing_packages, mo, shutil, subprocess, sys):
    # ---------------------------------------------------------------- 2. dependencies
    # Documented way (docs.marimo.io/guides/molab): marimo's package manager installs packages as they are
    # imported, and the "Packages" sidebar panel installs specific ones. The next cell imports everything, so
    # accept marimo's install prompt there. This cell is only a fallback if that does not work.
    def _pip_like(args):
        if shutil.which("uv"):
            cmd = ["uv", "pip", "install", "--python", sys.executable, *args]
        else:
            cmd = [sys.executable, "-m", "pip", "install", *args]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return " ".join(cmd), r.returncode, (r.stdout + r.stderr)[-3000:]

    def _vendor_pure_wheel(name, version):
        """Last resort for kokoro/misaki (pure Python, but they declare python < 3.13): unpack the wheel from
        PyPI next to the notebook and put it on sys.path. Their real dependencies are installed normally."""
        import io, json as _json, urllib.request, zipfile
        dest = WORK / "vendor"
        dest.mkdir(parents=True, exist_ok=True)
        meta = _json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=60))
        url = next(u["url"] for u in meta["urls"] if u["filename"].endswith("py3-none-any.whl"))
        zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url, timeout=120).read())).extractall(dest)
        if str(dest) not in sys.path:
            sys.path.insert(0, str(dest))
        return url

    if (WORK / "vendor").is_dir() and str(WORK / "vendor") not in sys.path:
        sys.path.insert(0, str(WORK / "vendor"))

    _log = []
    if install_btn.value:
        _miss = missing_packages()
        if _miss:
            _log.append(_pip_like(_miss))
        import importlib as _il
        _il.invalidate_caches()
        _still = missing_packages()
        if any(p in _still for p in ("kokoro", "misaki")):
            for _n in ("kokoro", "misaki"):
                try:
                    _log.append((f"vendor {_n} 0.9.4", 0, _vendor_pure_wheel(_n, "0.9.4")))
                except Exception as _e:
                    _log.append((f"vendor {_n} 0.9.4", 1, repr(_e)))
            _log.append(_pip_like(["loguru", "phonemizer-fork", "espeakng-loader", "transformers"]))
            _il.invalidate_caches()
    deps_missing_after = missing_packages()
    mo.vstack([
        mo.md("## 2. Cài gói\n\nCách chính: chạy ô kế tiếp và **đồng ý khi marimo hỏi cài gói còn thiếu** "
              "(hoặc cài từ bảng *Packages* ở thanh bên). Chỉ bấm nút dưới đây nếu cách đó không được. "
              "Sau khi cài, nếu import vẫn lỗi thì khởi động lại kernel rồi chạy lại từ đầu."),
        install_btn,
        mo.md("\n\n".join(f"`{c}` -> exit {rc}\n\n```text\n{out}\n```" for c, rc, out in _log) if _log else ""),
        mo.md(f"Gói còn thiếu sau bước này: **{', '.join(deps_missing_after) or 'không'}**"),
    ])
    return (deps_missing_after,)


@app.cell
def _(deps_missing_after, error_report, mo):
    # ---------------------------------------------------------------- imports (marimo offers to install missing ones)
    import importlib.util as _ilu2

    try:
        import accelerate  # noqa: F401
        import cv2
        import diffusers
        import font_source_sans_pro
        import font_source_serif_pro
        import huggingface_hub
        import imageio_ffmpeg
        import numpy as np
        import soundfile as sf
        import torch
        import transformers  # noqa: F401
        from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
        if _ilu2.find_spec("kokoro") is None:
            import kokoro  # noqa: F401  (only reached when missing: lets marimo offer to install it)
    except ModuleNotFoundError:
        raise          # marimo shows its "install missing package" prompt for this
    except Exception:
        mo.stop(True, error_report("imports"))

    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    _has_zimage = hasattr(diffusers, "ZImagePipeline")
    _fonts = {}
    for _mod in (font_source_serif_pro, font_source_sans_pro):
        for _name, _path in _mod.font_files_ttf.items():
            _fonts[_name] = _path
    FONT_TITLE = _fonts.get("SourceSerifProSemibold")
    FONT_SUB = _fonts.get("SourceSerifPro")
    FONT_CAPTION = _fonts.get("SourceSansProSemibold")
    _font_ok = all(p for p in (FONT_TITLE, FONT_SUB, FONT_CAPTION))
    mo.stop(not (_has_zimage and _font_ok), mo.md(
        f"**Dừng lại:** diffusers {diffusers.__version__} có ZImagePipeline: `{_has_zimage}` (cần diffusers >= 0.36 - "
        f"nâng cấp trong bảng Packages); font Source Serif/Sans tìm thấy: `{_font_ok}` ({sorted(_fonts)[:6]}...)."))
    mo.md(f"Đã import xong. torch `{torch.__version__}`, CUDA: `{torch.cuda.is_available()}`, "
          f"diffusers `{diffusers.__version__}`, ffmpeg: `{FFMPEG}`. Còn thiếu: {deps_missing_after or 'không'}.")
    return (FFMPEG, FONT_CAPTION, FONT_SUB, FONT_TITLE, Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont,
            cv2, diffusers, huggingface_hub, np, sf, torch)


@app.cell
def _(CACHE, FFMPEG, HF_CACHE, LEAD_IN_S, LEXICON, MODELS, PAUSE_S, SENTENCES, TAIL_S, json, key_of, log_event,
      np, sf, subprocess, sys, time, torch):
    # ---------------------------------------------------------------- narration functions (Kokoro-82M)
    import importlib
    import re
    import types

    _tts = {}
    PUNCT = ",.:;!?"

    def tts_text(display):
        out = display
        for disp, spoken in sorted(LEXICON, key=lambda e: -len(e[0])):
            out = re.sub(rf"(?<!\w){re.escape(disp)}(?!\w)", spoken, out)
        return out

    def _kokoro_model_module():
        """kokoro.model is pure PyTorch. Import it without kokoro/__init__ (which pulls in spaCy)."""
        if "kokoro.model" in sys.modules:
            return sys.modules["kokoro.model"]
        spec = importlib.util.find_spec("kokoro")
        if "kokoro" not in sys.modules:
            pkg = types.ModuleType("kokoro")
            pkg.__path__ = list(spec.submodule_search_locations)
            pkg.__spec__ = spec
            sys.modules["kokoro"] = pkg
        return importlib.import_module("kokoro.model")

    def _tts_load(voice, lang):
        from huggingface_hub import snapshot_download
        repo, rev, _ = MODELS["kokoro"]
        snap = snapshot_download(repo, revision=rev, cache_dir=HF_CACHE,
                                 allow_patterns=["config.json", "kokoro-v1_0.pth", f"voices/{voice}.pt"])
        if "model" not in _tts:
            try:
                from loguru import logger
                logger.disable("kokoro")
            except Exception:
                pass
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            _tts["model"] = _kokoro_model_module().KModel(
                repo_id=repo, config=f"{snap}/config.json", model=f"{snap}/kokoro-v1_0.pth").to(dev).eval()
        if lang not in _tts:   # espeak-ng G2P with misaki's English phoneme mapping (path verified on the laptop)
            _tts[lang] = importlib.import_module("misaki.espeak").EspeakFallback(british=(lang == "b"))
        if voice not in _tts:
            _tts[voice] = torch.load(f"{snap}/voices/{voice}.pt", weights_only=True)
        return _tts["model"], _tts[lang], _tts[voice]

    def synth_sentence(text, voice, lang, speed):
        """-> (wav path, duration s, [(punctuation char, end time s)]) ; cached on disk."""
        d = CACHE / "tts" / key_of(text, voice, lang, speed, MODELS["kokoro"][1])
        if (d / "meta.json").exists():
            m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
            log_event("tts", f"{voice}:{text[:24]}", 0, True)
            return d / "audio.wav", m["dur"], m["marks"]
        t0 = time.perf_counter()
        model, g2p, pack = _tts_load(voice, lang)
        ps, _ = g2p(types.SimpleNamespace(text=text))
        ps = ps.replace("ɹɹ", "ɹ")
        if len(ps) > 510:
            raise ValueError(f"sentence too long for Kokoro ({len(ps)} phonemes): {text!r}")
        with torch.inference_mode():
            out = model(ps, pack[len(ps) - 1], speed, return_output=True)
        audio = out.audio.detach().float().cpu().numpy()
        dur = len(audio) / 24000
        kept = [c for c in ps if c in model.vocab]
        durs = [float(x) for x in out.pred_dur.tolist()]
        marks = []
        if len(durs) == len(kept) + 2:           # one duration per phoneme + BOS/EOS
            edges = np.concatenate([[0.0], np.cumsum(durs)]) * (dur / sum(durs))
            marks = [(c, round(float(edges[i + 2]), 4)) for i, c in enumerate(kept) if c in PUNCT]
        d.mkdir(parents=True, exist_ok=True)
        sf.write(d / "audio.wav", audio, 24000, subtype="PCM_16")
        (d / "meta.json").write_text(json.dumps({"dur": dur, "marks": marks, "phonemes": ps}, ensure_ascii=False),
                                     encoding="utf-8")
        log_event("tts", f"{voice}:{text[:24]}", time.perf_counter() - t0, False, audio_s=round(dur, 2))
        return d / "audio.wav", dur, marks

    def run_ffmpeg(args, cwd=None):
        cmd = [FFMPEG, "-hide_banner", "-nostdin", "-y", *map(str, args)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)
        if r.returncode != 0:
            raise RuntimeError(f"ffmpeg failed ({r.returncode}): {' '.join(cmd)}\n{r.stderr[-2500:]}")
        return r.stderr

    def loudnorm_two_pass(src, dst, I=-14.0, TP=-1.0, LRA=11.0, ac=2):
        base = f"loudnorm=I={I}:TP={TP}:LRA={LRA}"
        err = run_ffmpeg(["-i", src, "-af", base + ":print_format=json", "-f", "null", "-"])
        m = json.loads(err[err.rindex("{"): err.rindex("}") + 1])
        af = (f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
              f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        run_ffmpeg(["-i", src, "-af", af, "-ar", 48000, "-ac", ac, "-c:a", "pcm_s16le", dst])
        def measure(path):
            e = run_ffmpeg(["-i", path, "-af", base + ":print_format=json", "-f", "null", "-"])
            return json.loads(e[e.rindex("{"): e.rindex("}") + 1])

        after = measure(dst)
        # loudnorm falls back to its dynamic mode when a linear gain would clip, and can then land a little
        # off target: trim with a plain gain if the true-peak ceiling allows it.
        trim = I - float(after["input_i"])
        if abs(trim) > 0.2 and float(after["input_tp"]) + trim <= TP:
            tmp = dst.with_name("trim_" + dst.name)
            run_ffmpeg(["-i", dst, "-af", f"volume={trim:.2f}dB", "-c:a", "pcm_s16le", tmp])
            tmp.replace(dst)
            after = measure(dst)
        return {"in_I": m["input_i"], "in_TP": m["input_tp"], "out_I": after["input_i"], "out_TP": after["input_tp"]}

    def build_narration(slot, voice, lang, speed):
        """Sentence-by-sentence TTS -> one track with pauses, -14 LUFS, plus exact timings."""
        t0 = time.perf_counter()
        parts, timeline, speech = [np.zeros(int(LEAD_IN_S * 24000), np.float32)], [], 0.0
        for i, (sid, text, pause) in enumerate(SENTENCES):
            wav, dur, marks = synth_sentence(tts_text(text), voice, lang, speed)
            start = sum(len(p) for p in parts) / 24000
            parts.append(sf.read(wav, dtype="float32")[0])
            timeline.append({"id": sid, "start": start, "end": start + dur,
                             "marks": [(c, start + t) for c, t in marks]})
            speech += dur
            gap = TAIL_S if i == len(SENTENCES) - 1 else (PAUSE_S if pause is None else pause)
            parts.append(np.zeros(int(gap * 24000), np.float32))
        mono = np.concatenate(parts)
        d = CACHE / "narration" / slot
        d.mkdir(parents=True, exist_ok=True)
        sf.write(d / "raw.wav", mono, 24000, subtype="PCM_16")
        loud = loudnorm_two_pass(d / "raw.wav", d / "narration.wav")
        log_event("narration", slot, time.perf_counter() - t0, False, voice=voice, **loud)
        return {"slot": slot, "voice": voice, "wav": d / "narration.wav", "total_s": len(mono) / 24000,
                "speech_s": speech, "timeline": timeline, "loudness": loud}

    return PUNCT, build_narration, re, run_ffmpeg, synth_sentence, tts_text


@app.cell
def _(VOICES, build_narration, error_report, free_gb, mo, narr_btn, need_disk, time):
    # ---------------------------------------------------------------- 3. narration (click to run)
    mo.stop(not narr_btn.value, mo.vstack([
        mo.md(f"## 3. Giọng đọc\n\nSẽ tải Kokoro-82M (Apache-2.0) khoảng **0,35 GB** từ Hugging Face. "
              f"Đĩa trống hiện tại: {free_gb.text()}. Thời gian trên card 96 GB: chưa đo "
              f"(trên laptop RTX 5050: vài giây cho mỗi giọng sau khi tải xong)."),
        narr_btn]))
    try:
        need_disk(2, "Kokoro-82M")
        _t0 = time.perf_counter()
        narrations = {slot: build_narration(slot, voice, lang, speed) for slot, voice, lang, speed in VOICES}
        _wall = time.perf_counter() - _t0
    except Exception:
        mo.stop(True, error_report("narration"))
    voice_pick = mo.ui.radio(options={f"{n['slot']} - {n['voice']}": n["slot"] for n in narrations.values()},
                             value=f"voice1 - {narrations['voice1']['voice']}", label="Giọng dùng cho video")
    mo.vstack([
        mo.md(f"## 3. Giọng đọc - xong sau {_wall:.0f} giây. Nghe cả ba rồi chọn một."),
        *[mo.vstack([mo.md(f"**{n['slot']} - `{n['voice']}`** - {n['total_s']:.1f} s, "
                           f"loudness {n['loudness']['out_I']} LUFS, true peak {n['loudness']['out_TP']} dBTP"),
                     mo.audio(src=n["wav"].read_bytes())]) for n in narrations.values()],
        voice_pick,
    ])
    return narrations, voice_pick


@app.cell
def _(mo):
    lex_btn = mo.ui.run_button(label="(Tùy chọn) Thử phiên âm khác cho tên riêng", kind="neutral")
    return (lex_btn,)


@app.cell
def _(LEXICON_ALT, SENTENCES, VOICES, error_report, lex_btn, mo, np, re, sf, synth_sentence, voice_pick):
    # ---------------------------------------------------------------- optional: compare name respellings by ear
    # Reads sentences 3, 4 and 6 (they contain Thủy Tinh, Hùng, Mỵ Nương, Sơn Tinh, Tản Viên) with each
    # respelling table, in the voice chosen above. Nothing here changes the video; to adopt a table, copy its
    # respellings into LEXICON in the settings cell.
    mo.stop(not lex_btn.value, mo.vstack([
        mo.md("## (Tùy chọn) Thử phiên âm khác cho tên riêng\n\nĐọc lại 3 câu có tên riêng bằng giọng đang chọn, "
              "mỗi bảng phiên âm một bản, để bạn so bằng tai. Không ảnh hưởng tới video."),
        lex_btn]))
    try:
        import io as _io
        _voice, _lang, _speed = next((v, l, s) for sl, v, l, s in VOICES if sl == voice_pick.value)

        def _respell(text, lex):
            for disp, spoken in sorted(lex, key=lambda e: -len(e[0])):
                text = re.sub(rf"(?<!\w){re.escape(disp)}(?!\w)", spoken, text)
            return text

        _test = [t for i, t, _ in SENTENCES if i in (3, 4, 6)]
        _rows = []
        for _name, _lex in LEXICON_ALT.items():
            _parts = []
            for _t in _test:
                _wav, _dur, _marks = synth_sentence(_respell(_t, _lex), _voice, _lang, _speed)
                _parts += [sf.read(_wav, dtype="float32")[0], np.zeros(int(0.4 * 24000), np.float32)]
            _buf = _io.BytesIO()
            sf.write(_buf, np.concatenate(_parts), 24000, format="WAV", subtype="PCM_16")
            _rows.append(mo.vstack([mo.md(f"**{_name}**"), mo.audio(src=_buf.getvalue())]))
    except Exception:
        mo.stop(True, error_report("lexicon test"))
    mo.vstack([mo.md("## (Tùy chọn) Thử phiên âm - nghe và so sánh"), *_rows])
    return


@app.cell
def _(CACHE, GGUF_FILE, HF_CACHE, IMAGE_MODE, IMG_H, IMG_W, Image, MODELS, SHOTS, SHOT_STYLE, STEPS, key_of,
      log_event, mo, time, torch):
    # ---------------------------------------------------------------- image functions (Z-Image-Turbo)
    import builtins as _builtins
    import gc
    import io

    # The loaded models live in a store that survives a re-run of this cell, so editing a prompt or a seed in
    # the settings cell does not load the model again. A different IMAGE_MODE or model revision empties it.
    _img = _builtins.__dict__.setdefault("_avp_quick_models", {})
    _model_tag = (IMAGE_MODE, MODELS["zimage"][1], GGUF_FILE)
    if _img.get("tag") != _model_tag:
        _img.clear()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        _img["tag"] = _model_tag
    SHOT_BY_ID = {s[0]: s for s in SHOTS}

    def full_prompt(shot_id):
        return f"{SHOT_BY_ID[shot_id][5].rstrip('. ')}. {SHOT_STYLE[shot_id]}"

    def _snapshot():
        from huggingface_hub import snapshot_download
        repo, rev, _ = MODELS["zimage"]
        pats = ["model_index.json", "scheduler/*", "text_encoder/*", "tokenizer/*", "vae/*", "transformer/config.json"]
        if IMAGE_MODE == "full":
            pats.append("transformer/*")
        return snapshot_download(repo, revision=rev, cache_dir=HF_CACHE, allow_patterns=pats)

    def _free():
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def _text_pipe():
        if "text" not in _img:
            from diffusers import ZImagePipeline
            from transformers import AutoModel
            snap = _snapshot()
            if IMAGE_MODE == "gguf":      # small GPU: transformer must leave first; encoder split GPU/CPU
                _img.pop("pipe", None)
                _free()
                enc = AutoModel.from_pretrained(snap, subfolder="text_encoder", torch_dtype=torch.bfloat16,
                                                device_map="auto", max_memory={0: "5.5GiB", "cpu": "12GiB"})
            else:
                enc = AutoModel.from_pretrained(snap, subfolder="text_encoder", torch_dtype=torch.bfloat16).to("cuda")
            _img["text"] = ZImagePipeline.from_pretrained(snap, text_encoder=enc, transformer=None, vae=None,
                                                          torch_dtype=torch.bfloat16)
        return _img["text"]

    def _image_pipe():
        if "pipe" not in _img:
            from diffusers import ZImagePipeline, ZImageTransformer2DModel
            snap = _snapshot()
            if IMAGE_MODE == "gguf":
                from diffusers import GGUFQuantizationConfig
                from huggingface_hub import hf_hub_download
                _img.pop("text", None)
                _free()
                repo, rev, _ = MODELS["zimage_gguf"]
                tr = ZImageTransformer2DModel.from_single_file(
                    hf_hub_download(repo, GGUF_FILE, revision=rev, cache_dir=HF_CACHE),
                    quantization_config=GGUFQuantizationConfig(compute_dtype=torch.bfloat16),
                    torch_dtype=torch.bfloat16, config=snap, subfolder="transformer")
            else:
                tr = ZImageTransformer2DModel.from_pretrained(snap, subfolder="transformer",
                                                              torch_dtype=torch.bfloat16)
            pipe = ZImagePipeline.from_pretrained(snap, transformer=tr, text_encoder=None, tokenizer=None,
                                                  torch_dtype=torch.bfloat16).to("cuda")
            if IMAGE_MODE == "gguf":
                pipe.vae.enable_tiling()
            pipe.set_progress_bar_config(disable=True)
            _img["pipe"] = pipe
        return _img["pipe"]

    def _img_path(shot_id, seed):
        tag = MODELS["zimage"][1] + (":" + GGUF_FILE if IMAGE_MODE == "gguf" else ":full-bf16")
        return CACHE / "images" / f"{shot_id}_{seed}_{key_of(full_prompt(shot_id), seed, IMG_W, IMG_H, STEPS, tag)}.png"

    def generate_batch(shot_ids):
        """Two candidates per shot. Prompts are encoded first, then all images are denoised. Cached on disk."""
        jobs = [(sid, seed, _img_path(sid, seed)) for sid in shot_ids for seed in SHOT_BY_ID[sid][4]]
        todo = [j for j in jobs if not j[2].exists()]
        embeds = {}
        if todo:
            tp = _text_pipe()
            for sid in sorted({j[0] for j in todo}):
                with torch.inference_mode():
                    e, _ = tp.encode_prompt(full_prompt(sid), device="cuda", do_classifier_free_guidance=False)
                embeds[sid] = [x.to("cpu", torch.float32) for x in e]
            pipe = _image_pipe()
        for sid, seed, path in jobs:
            if path.exists():
                log_event("image", f"{sid}/{seed}", 0, True)
                continue
            t0 = time.perf_counter()
            with torch.inference_mode():
                im = pipe(prompt_embeds=[x.to("cuda", torch.bfloat16) for x in embeds[sid]],
                          height=IMG_H, width=IMG_W, num_inference_steps=STEPS + 1, guidance_scale=0.0,
                          generator=torch.Generator("cpu").manual_seed(seed)).images[0]
            path.parent.mkdir(parents=True, exist_ok=True)
            im.save(path)
            log_event("image", f"{sid}/{seed}", time.perf_counter() - t0, False)
        return {sid: [p for s, _, p in jobs if s == sid] for sid in shot_ids}

    def thumb(path, w=560):
        im = Image.open(path).convert("RGB")
        im = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88)
        return buf.getvalue()

    def gallery(cands):
        rows = []
        for sid, paths in cands.items():
            rows.append(mo.md(f"**{sid}** - {SHOT_BY_ID[sid][5][:110]}..."))
            rows.append(mo.hstack([mo.image(src=thumb(p), caption=f"{sid} - phương án {i + 1}")
                                   for i, p in enumerate(paths)], justify="start"))
        return mo.vstack(rows)

    IMG_DOWNLOAD_GB = 33 if IMAGE_MODE == "full" else 14
    return IMG_DOWNLOAD_GB, SHOT_BY_ID, gallery, generate_batch, io


@app.cell
def _(IMAGE_BATCHES, IMG_DOWNLOAD_GB, error_report, free_gb, gallery, generate_batch, img_btn1, mo, need_disk,
      time):
    # ---------------------------------------------------------------- 4a. images, batch 1 (click to run)
    mo.stop(not img_btn1.value, mo.vstack([
        mo.md(f"## 4. Tranh - nhóm 1 ({', '.join(IMAGE_BATCHES[0])})\n\nLần đầu sẽ tải Z-Image-Turbo (Apache-2.0) "
              f"khoảng **{IMG_DOWNLOAD_GB} GB** từ Hugging Face (transformer 24,6 GB + text encoder 8 GB + VAE). "
              f"Đĩa trống: {free_gb.text()}. Thời gian tải và thời gian mỗi tranh trên card 96 GB: chưa đo."),
        img_btn1]))
    try:
        need_disk(IMG_DOWNLOAD_GB + 6, "Z-Image-Turbo")
        _t0 = time.perf_counter()
        cands1 = generate_batch(IMAGE_BATCHES[0])
        _wall = time.perf_counter() - _t0
    except Exception:
        mo.stop(True, error_report("images batch 1"))
    mo.vstack([mo.md(f"## 4. Tranh - nhóm 1 xong sau {_wall:.0f} giây. Xem kỹ rồi mới chạy nhóm 2."), gallery(cands1)])
    return (cands1,)


@app.cell
def _(IMAGE_BATCHES, cands1, error_report, gallery, generate_batch, img_btn2, mo, time):
    # ---------------------------------------------------------------- 4b. images, batch 2
    mo.stop(not img_btn2.value, mo.vstack([
        mo.md(f"## Tranh - nhóm 2 ({', '.join(IMAGE_BATCHES[1])})\n\nModel đã nằm trong bộ nhớ, không tải thêm. "
              f"(Nhóm 1 có {len(cands1)} cảnh.)"), img_btn2]))
    try:
        _t0 = time.perf_counter()
        cands2 = generate_batch(IMAGE_BATCHES[1])
        _wall = time.perf_counter() - _t0
    except Exception:
        mo.stop(True, error_report("images batch 2"))
    mo.vstack([mo.md(f"## Tranh - nhóm 2 xong sau {_wall:.0f} giây."), gallery(cands2)])
    return (cands2,)


@app.cell
def _(IMAGE_BATCHES, cands2, error_report, gallery, generate_batch, img_btn3, mo, time):
    # ---------------------------------------------------------------- 4c. images, batch 3
    mo.stop(not img_btn3.value, mo.vstack([
        mo.md(f"## Tranh - nhóm 3 ({', '.join(IMAGE_BATCHES[2])})\n\n(Nhóm 2 có {len(cands2)} cảnh.)"), img_btn3]))
    try:
        _t0 = time.perf_counter()
        cands3 = generate_batch(IMAGE_BATCHES[2])
        _wall = time.perf_counter() - _t0
    except Exception:
        mo.stop(True, error_report("images batch 3"))
    mo.vstack([mo.md(f"## Tranh - nhóm 3 xong sau {_wall:.0f} giây."), gallery(cands3)])
    return (cands3,)


@app.cell
def _(DEFAULT_PICKS, cands1, cands2, cands3, mo):
    # ---------------------------------------------------------------- 4d. pick one candidate per shot
    candidates = {**cands1, **cands2, **cands3}
    picks_ui = mo.ui.dictionary({
        sid: mo.ui.radio(options=["1", "2"][: len(paths)], inline=True,
                         value=DEFAULT_PICKS.get(sid, "1") if int(DEFAULT_PICKS.get(sid, "1")) <= len(paths) else "1")
        for sid, paths in candidates.items()})
    _new = [sid for sid in candidates if sid not in DEFAULT_PICKS]
    mo.vstack([mo.md("## Chọn tranh\n\nCác cảnh đã duyệt được chọn sẵn theo DEFAULT_PICKS trong ô cấu hình. "
                     f"Cảnh vẽ mới, cần bạn xem và chọn: **{', '.join(_new) or 'không có'}**. "
                     "S03 là thẻ tiêu đề (dùng nền của S02) nên không có tranh để chọn.\n\n"
                     "Muốn vẽ lại một cảnh: đổi seed của cảnh đó trong ô cấu hình rồi chạy lại nhóm tương ứng; "
                     "model vẫn nằm trong bộ nhớ nên không tải lại."),
               picks_ui])
    return candidates, picks_ui


@app.cell
def _(AI_DISCLOSURE, CRF, FFMPEG, FONT_CAPTION, FONT_SUB, FONT_TITLE, FPS, Image, ImageDraw, ImageEnhance,
      ImageFilter, ImageFont, OUT, PUNCT, SENTENCES, SHOTS, SOURCES, SUBTITLE, TITLE, VID_H, VID_W, XFADE_S, ZOOM,
      cv2, json, log_event, np, re, run_ffmpeg, subprocess, time):
    # ---------------------------------------------------------------- motion, subtitles, assembly functions
    TEXT = {sid: text for sid, text, _ in SENTENCES}

    def shot_cuts(tl, total_s):
        """Start time of every shot. Mid-sentence cuts use the TTS punctuation timings (exact)."""
        by = {s["id"]: s for s in tl}
        order = [s["id"] for s in tl]
        cuts = []
        for n, (sid, sent, phrase, *_rest) in enumerate(SHOTS):
            s = by[sent]
            i = order.index(sent)
            prev_end = tl[i - 1]["end"] if i else 0.0
            if n == 0:
                t = 0.0
            elif sid == "S03":       # title card
                gap = tl[i + 1]["start"] - s["end"]
                t = s["end"] + min(0.25, gap / 8)
            elif phrase:
                text = TEXT[sent]
                before = text[: text.index(phrase)].rstrip()
                k = sum(before.count(c) for c in PUNCT)
                if before[-1] in PUNCT and len(s["marks"]) == sum(text.count(c) for c in PUNCT):
                    t = s["marks"][k - 1][1] - 0.10
                else:      # fallback: proportional to characters (approximate)
                    t = s["start"] + (s["end"] - s["start"]) * text.index(phrase) / len(text)
            else:
                t = s["start"] - min((s["start"] - prev_end) / 2, 0.30)
            cuts.append(t)
        frames = [int(round(t * FPS)) for t in cuts] + [int(round(total_s * FPS))]
        if any(b <= a for a, b in zip(frames, frames[1:])):
            raise ValueError(f"shot cuts are not increasing: {frames}")
        return frames

    def build_cues(tl):
        """Subtitle cues from the DISPLAY text; long sentences split at punctuation with exact times."""
        cues = []
        for s in tl:
            text = TEXT[s["id"]]
            clauses = [c for c in re.findall(r"[^,.:;!?]+[,.:;!?]*\s*", text) if c.strip()]
            if len(s["marks"]) == len(clauses):
                ends = [t for _, t in s["marks"][:-1]] + [s["end"]]
            else:
                tot, acc, ends = sum(map(len, clauses)), 0, []
                for c in clauses:
                    acc += len(c)
                    ends.append(s["start"] + (s["end"] - s["start"]) * acc / tot)
            # choose cue boundaries among the clause boundaries (small dynamic programme): at most 84
            # characters per cue, at least 0.9 s, and cut at sentence punctuation rather than at commas
            ends[-1] = s["end"]
            starts, n = [s["start"]] + ends[:-1], len(clauses)

            def cue_cost(i, j, clauses=clauses, starts=starts, ends=ends, n=n):
                t = "".join(clauses[i:j]).strip()
                if len(t) > 84 and j - i > 1:
                    return float("inf")
                cost = (len(t) / 60.0) ** 2 + 0.35
                if j < n and t[-1:] not in ".!?:;":
                    cost += 0.8
                if ends[j - 1] - starts[i] < 0.9:
                    cost += 4.0
                return cost

            best, back = [0.0] + [float("inf")] * n, [0] * (n + 1)
            for j in range(1, n + 1):
                for i in range(j):
                    c = best[i] + cue_cost(i, j)
                    if c < best[j]:
                        best[j], back[j] = c, i
            groups, j = [], n
            while j > 0:
                groups.append(("".join(clauses[back[j]:j]).strip(), starts[back[j]], ends[j - 1]))
                j = back[j]
            cues += [{"text": t, "start": a, "end": b + 0.15} for t, a, b in reversed(groups)]
        for a, b in zip(cues, cues[1:]):
            a["end"] = min(a["end"], b["start"] - 0.02)
        return cues

    def write_srt(cues, path):
        def ts(t):
            ms = int(round(t * 1000))
            return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
        path.write_text("\n".join(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n"
                                  for i, c in enumerate(cues, 1)), encoding="utf-8")

    def _wrap(text, font, draw, max_w):
        words, lines, cur = text.split(), [], ""
        for w in words:
            if cur and draw.textlength(cur + " " + w, font=font) > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        return lines + [cur]

    def cue_overlay(text):
        """Pre-rendered subtitle strip: (premultiplied rgb float32, alpha float32, y offset)."""
        font = ImageFont.truetype(FONT_CAPTION, round(VID_H * 0.047))
        probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        lines = _wrap(text, font, probe, VID_W * 0.80)
        if len(lines) > 2:      # balance into two lines at most three
            lines = _wrap(text, font, probe, VID_W * 0.88)
        lh = round(VID_H * 0.062)
        h = lh * len(lines) + 16
        strip = Image.new("RGBA", (VID_W, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(strip)
        for i, line in enumerate(lines):
            w = d.textlength(line, font=font)
            d.text(((VID_W - w) / 2, 6 + i * lh), line, font=font, fill=(245, 240, 230, 255),
                   stroke_width=max(2, round(VID_H * 0.0042)), stroke_fill=(16, 18, 20, 235))
        arr = np.asarray(strip).astype(np.float32) / 255.0
        alpha = arr[..., 3:4]
        return arr[..., :3] * alpha * 255.0, alpha, VID_H - h - round(VID_H * 0.055)

    def title_card(backdrop_path, w, h):
        bg = Image.open(backdrop_path).convert("RGB").resize((w, h), Image.LANCZOS)
        bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(radius=w / 110))).enhance(0.38)
        bg = ImageEnhance.Color(bg).enhance(0.75)
        d = ImageDraw.Draw(bg)

        def fit(path, text, size, max_w):
            while size > 12 and d.textlength(text, font=ImageFont.truetype(path, size)) > max_w:
                size -= 2
            return ImageFont.truetype(path, size)

        ft, fs = fit(FONT_TITLE, TITLE, round(h * 0.115), w * 0.84), fit(FONT_SUB, SUBTITLE, round(h * 0.05), w * 0.8)
        cy = h * 0.47
        d.text((w / 2, cy - h * 0.03), TITLE, font=ft, fill=(237, 227, 207), anchor="ms")
        d.line(((w - w * 0.12) / 2, cy + h * 0.02, (w + w * 0.12) / 2, cy + h * 0.02), fill=(196, 62, 42),
               width=max(2, round(h * 0.004)))
        d.text((w / 2, cy + h * 0.10), SUBTITLE, font=fs, fill=(214, 204, 186), anchor="ms")
        return np.asarray(bg)

    def canvas_from(path, zoom):
        im = Image.open(path).convert("RGB")
        w, h = im.size
        if w / h > VID_W / VID_H:
            nw = round(h * VID_W / VID_H)
            im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else:
            nh = round(w * VID_H / VID_W)
            im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        return np.asarray(im.resize((round(VID_W * (1 + zoom) / 2) * 2, round(VID_H * (1 + zoom) / 2) * 2), Image.LANCZOS))

    def camera(motion, zoom):
        tight = 1.0 / (1.0 + zoom)
        slack = (1.0 - tight) / 2
        return {"push_in": ((0.5, 0.5, 1.0), (0.5, 0.5, tight)), "pull_out": ((0.5, 0.5, tight), (0.5, 0.5, 1.0)),
                "pan_left": ((0.5 + slack, 0.5, tight), (0.5 - slack, 0.5, tight)),
                "pan_right": ((0.5 - slack, 0.5, tight), (0.5 + slack, 0.5, tight)),
                "pan_up": ((0.5, 0.5 + slack, tight), (0.5, 0.5 - slack, tight)),
                "pan_down": ((0.5, 0.5 - slack, tight), (0.5, 0.5 + slack, tight))}[motion]

    def render_frame(canvas, motion, zoom, u):
        (x0, y0, v0), (x1, y1, v1) = camera(motion, zoom)
        u = min(1.0, max(0.0, u))
        view = v0 * (v1 / v0) ** u
        ch, cw = canvas.shape[:2]
        s = view * cw / VID_W
        M = np.array([[s, 0, (x0 + (x1 - x0) * u) * cw - s * VID_W / 2],
                      [0, s, (y0 + (y1 - y0) * u) * ch - s * VID_H / 2]], dtype=np.float64)
        return cv2.warpAffine(canvas, M, (VID_W, VID_H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                              borderMode=cv2.BORDER_REFLECT_101)

    def _encoder(path):
        return subprocess.Popen(
            [FFMPEG, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{VID_W}x{VID_H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
             "-crf", str(CRF), "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
             "-color_trc", "bt709", str(path)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def render_video(chosen, narration, tag):
        """chosen: {shot id: image path}. Writes the subtitled and the clean MP4 in one pass over the frames."""
        t0 = time.perf_counter()
        tl, total_s = narration["timeline"], narration["total_s"]
        cuts = shot_cuts(tl, total_s)
        n_frames, half = cuts[-1], max(1, int(round(XFADE_S * FPS)) // 2)
        shots = []
        for i, (sid, _sent, _phrase, motion, _seeds, _prompt) in enumerate(SHOTS):
            if sid == "S03":         # title card over the S02 still
                z = 0.04
                cv = title_card(chosen["S02"], round(VID_W * (1 + z) / 2) * 2, round(VID_H * (1 + z) / 2) * 2)
            else:
                z, cv = ZOOM, canvas_from(chosen[sid], ZOOM)
            shots.append({"canvas": cv, "motion": motion, "zoom": z,
                          "first": max(0, cuts[i] - half), "last": min(n_frames, cuts[i + 1] + half)})

        def shot_frame(i, f):
            s = shots[i]
            return render_frame(s["canvas"], s["motion"], s["zoom"], (f - s["first"]) / max(1, s["last"] - 1 - s["first"]))

        cues = build_cues(tl)
        write_srt(cues, OUT / f"{tag}.srt")
        overlays = [cue_overlay(c["text"]) for c in cues]
        v_subs, v_clean = OUT / f"_{tag}_subs_video.mp4", OUT / f"_{tag}_clean_video.mp4"
        enc_s, enc_c = _encoder(v_subs), _encoder(v_clean)
        i = 0
        try:
            for f in range(n_frames):
                while f >= cuts[i + 1]:
                    i += 1
                img = shot_frame(i, f)
                if i > 0 and f < cuts[i] + half:                       # fading in from the previous shot
                    a = (f - (cuts[i] - half)) / (2.0 * half)
                    img = cv2.addWeighted(shot_frame(i - 1, f), 1 - a, img, a, 0)
                elif i < len(shots) - 1 and f >= cuts[i + 1] - half:   # fading out to the next shot
                    a = (f - (cuts[i + 1] - half)) / (2.0 * half)
                    img = cv2.addWeighted(img, 1 - a, shot_frame(i + 1, f), a, 0)
                enc_c.stdin.write(np.ascontiguousarray(img).tobytes())
                t = f / FPS
                for cue, (rgb, alpha, y) in zip(cues, overlays):
                    if cue["start"] <= t < cue["end"]:
                        img = img.copy()
                        region = img[y:y + rgb.shape[0]].astype(np.float32)
                        img[y:y + rgb.shape[0]] = (region * (1 - alpha) + rgb).round().clip(0, 255).astype(np.uint8)
                        break
                enc_s.stdin.write(np.ascontiguousarray(img).tobytes())
            for enc in (enc_s, enc_c):
                enc.stdin.close()
                err = enc.stderr.read().decode("utf-8", "replace")
                if enc.wait() != 0:
                    raise RuntimeError(f"ffmpeg video encode failed: {err[-2000:]}")
        finally:
            for enc in (enc_s, enc_c):
                if enc.poll() is None:
                    enc.kill()
        outs = {}
        for name, v in (("subs", v_subs), ("clean", v_clean)):
            dst = OUT / (f"{tag}.mp4" if name == "subs" else f"{tag}_clean.mp4")
            run_ffmpeg(["-i", v, "-i", narration["wav"], "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-ar", 48000, "-shortest", "-movflags", "+faststart",
                        "-metadata", f"title={TITLE}: {SUBTITLE}", "-metadata", f"comment={AI_DISCLOSURE}", dst])
            v.unlink(missing_ok=True)
            outs[name] = dst
        preview = OUT / f"{tag}_preview_540p.mp4"
        run_ffmpeg(["-i", outs["subs"], "-vf", "scale=960:540:flags=lanczos", "-c:v", "libx264", "-preset", "fast",
                    "-crf", 27, "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", preview])
        meta = {"title": f"{TITLE}: {SUBTITLE}", "ai_disclosure": AI_DISCLOSURE, "sources": SOURCES,
                "draft_not_fact_checked": True, "narration_voice": narration["voice"], "duration_s": n_frames / FPS,
                "loudness": narration["loudness"], "shot_cut_frames": cuts,
                "chosen_stills": {k: str(v) for k, v in chosen.items()}}
        (OUT / f"{tag}_metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        log_event("render", tag, time.perf_counter() - t0, False, frames=n_frames)
        return {**outs, "preview": preview, "srt": OUT / f"{tag}.srt", "frames": n_frames,
                "wall_s": time.perf_counter() - t0}

    return (render_video,)


@app.cell
def _(OUT, candidates, error_report, io, mo, narrations, picks_ui, render_btn, render_video, voice_pick):
    # ---------------------------------------------------------------- 5. render (click to run)
    mo.stop(not render_btn.value, mo.vstack([
        mo.md("## 5. Dựng video\n\nKen Burns 30 fps + phụ đề (font Source Sans, giấy phép OFL) + tiếng. Không tải gì thêm. "
              "Chỉ dùng CPU; trên laptop i5 mất vài phút, trên molab chưa đo."), render_btn]))
    try:
        _chosen = {sid: paths[int(picks_ui.value[sid]) - 1] for sid, paths in candidates.items()}
        result = render_video(_chosen, narrations[voice_pick.value], "A001_demo_molab")
        import zipfile as _zf
        _buf = io.BytesIO()
        with _zf.ZipFile(_buf, "w", _zf.ZIP_STORED) as _z:
            for _sid, _p in _chosen.items():
                _z.write(_p, f"stills/{_sid}.png")
            for _sid, _paths in candidates.items():
                for _i, _p in enumerate(_paths, 1):
                    _z.write(_p, f"candidates/{_sid}_c{_i}.png")
            for _n in ("run_log.jsonl", "A001_demo_molab.srt", "A001_demo_molab_metadata.json"):
                if (OUT / _n).exists():
                    _z.write(OUT / _n, _n)
        (OUT / "A001_demo_molab_stills_and_log.zip").write_bytes(_buf.getvalue())
    except Exception:
        mo.stop(True, error_report("render"))
    mo.vstack([
        mo.md(f"## 5. Xong: {result['frames']} khung hình, {result['wall_s']:.0f} giây dựng.\n\n"
              f"Bản xem thử 540p ở dưới; bản đầy đủ 1080p tải bằng nút, hoặc lấy trong thư mục `{OUT}` ở bảng file."),
        mo.video(src=result["preview"].read_bytes(), controls=True, width=960),
        mo.hstack([
            mo.download(data=lambda: result["subs"].read_bytes(), filename="A001_demo_molab.mp4",
                        mimetype="video/mp4", label="Tải MP4 có phụ đề (1080p)"),
            mo.download(data=lambda: result["clean"].read_bytes(), filename="A001_demo_molab_clean.mp4",
                        mimetype="video/mp4", label="Tải MP4 không phụ đề"),
            mo.download(data=lambda: (OUT / "A001_demo_molab_stills_and_log.zip").read_bytes(),
                        filename="A001_demo_molab_stills_and_log.zip", mimetype="application/zip",
                        label="Tải tranh + nhật ký chạy (zip)"),
        ], justify="start"),
    ])
    return (result,)


@app.cell
def _(OUT, WORK, mo):
    mo.md(f"""
    ## Ghi chú cuối

    - Kết quả nằm ở `{OUT}`; cache (giọng đọc, tranh) ở `{WORK}/cache`; model ở `{WORK}/hf_cache`.
    - Khi phiên molab kết thúc: **mất** cache model (phải tải lại ~33 GB) và mọi file lớn hơn 1 GB; hãy tải MP4 và zip về máy trước.
    - Trong cùng một phiên, bấm lại nút nào cũng chỉ làm lại phần chưa có (cache theo nội dung).
    - Bản này không có nhạc nền và không có clip video AI; hai phần đó nằm ở notebook đầy đủ.
    - Mọi model đều Apache-2.0: `hexgrad/Kokoro-82M`, `Tongyi-MAI/Z-Image-Turbo`. Font: Source Serif/Sans Pro (SIL OFL 1.1).
    - Giọng đọc dùng bộ phiên âm espeak-ng (đường đã chạy thử trên laptop), không phải bộ phiên âm từ điển mặc định của Kokoro; phát âm có thể kém hơn.
    """)
    return


if __name__ == "__main__":
    app.run()

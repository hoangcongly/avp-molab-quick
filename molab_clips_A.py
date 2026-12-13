# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marimo",
#     "numpy",
#     "torch",
#     "pillow",
#     "imageio-ffmpeg",
#     "diffusers>=0.36",
#     "transformers",
#     "accelerate",
#     "safetensors",
#     "huggingface_hub",
#     "ftfy",
#     "peft",
# ]
# ///
#
# molab_clips_A.py - A001 "Sơn Tinh and Thủy Tinh": image-to-video quality test (3 hero shots), molab, attended.
#
# HOW TO RUN: open on molab from its GitHub URL, turn on the GPU (notebook specs -> RTX Pro 6000), then press the
# buttons from top to bottom and stay at the computer (molab does not allow unattended jobs).
# STATUS: written 2026-12-13 and checked on the laptop for syntax and marimo structure only. It has NEVER run on a
# GPU: neither video model has produced a clip in this project yet. Times, memory and quality are all unmeasured.
# Models (licences read from the Hugging Face model cards on 2026-12-13, all Apache-2.0, commercial use allowed):
#   Z-Image-Turbo (start frames), Wan2.2-TI2V-5B (step 1), Wan2.2-I2V-A14B (+ optional Lightning 4-step LoRA, step 2).
# Rules kept: plain Python in marimo cells; no servers, ports, tunnels, SSH, ComfyUI, daemons or scheduling.

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    return (mo,)


@app.cell
def _(mo):
    mo.md(
        """
        # A001 - Thử chuyển động thật (image-to-video), 3 cảnh cao trào

        Mục đích: xem model video có giữ được nét tranh mực nước khi cho cảnh chuyển động không, và mất bao lâu
        mỗi đoạn, **trước khi** làm cả tập. Phải ngồi trước máy trong lúc chạy.

        1. **Kiểm tra môi trường**: chụp màn hình bảng này gửi lại (RAM thật, đĩa thật quyết định bước 3 có chạy được không).
        2. **Vẽ 3 khung hình đầu** (Z-Image, tải khoảng 33 GB), hoặc tải ảnh của bạn lên thư mục `avp_clips/stills_upload/`.
        3. **Model nhẹ 5B** (tải 34,2 GB): tạo 3 đoạn 5 giây. Xem và đánh giá.
        4. **Model lớn 14B** (tải thêm khoảng 115 GB, chia 3 nút): chỉ làm nếu bước 3 cho thấy cần chất lượng cao hơn.

        Lỗi ở ô nào: chép nguyên khối **COPY THIS BACK** gửi lại.
        """
    )
    return


@app.cell
def _():
    # ---------------------------------------------------------------- settings
    import os
    from pathlib import Path

    WORK = Path(os.environ.get("AVP_CLIPS_WORK", Path.cwd() / "avp_clips")).resolve()
    HF_CACHE = WORK / "hf_cache"
    STILLS = WORK / "stills"
    UPLOAD = WORK / "stills_upload"       # put <shot id>.png here to use your own start frame
    CLIPS = WORK / "clips"
    for _p in (WORK, HF_CACHE, STILLS, UPLOAD, CLIPS):
        _p.mkdir(parents=True, exist_ok=True)
    os.environ["USE_HUB_KERNELS"] = "NO"
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

    MODELS = {   # pinned revisions; sizes measured from the Hub file list on 2026-12-13
        "zimage": ("Tongyi-MAI/Z-Image-Turbo", "f332072aa78be7aecdf3ee76d5c247082da564a6"),
        "wan5b": ("Wan-AI/Wan2.2-TI2V-5B-Diffusers", "b8fff7315c768468a5333511427288870b2e9635"),
        "wan14b": ("Wan-AI/Wan2.2-I2V-A14B-Diffusers", "596658fd9ca6b7b71d5057529bbf319ecbc61d74"),
        "lightning": ("lightx2v/Wan2.2-Lightning", "18bccf8884ec0a078eed79785eb4ef13ea16ce1e"),
    }
    LIGHTNING_DIR = "Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1"
    # The 5B and 14B repos ship byte-identical text encoder and tokenizer files (same SHA-256 on the Hub,
    # checked 2026-12-13), so the encoder is downloaded once, from the 5B repo, and used for both.

    STILL_W, STILL_H, STILL_STEPS = 1536, 864, 8

    STYLE = ("Traditional ink-wash and gouache illustration, muted earth palette with indigo accents and small "
             "vermilion accents on cloth and ornaments only, fine brush linework, flat layered perspective, soft paper "
             "grain. Full-bleed composition: the painting fills the whole frame from edge to edge. Mountains and storm "
             "skies are slate-blue, indigo and forest-green. Roofs are brown thatch. Hand-painted and stylized, not "
             "photorealistic. The picture contains no text, no letters, no calligraphy, no seal stamps, no signature, "
             "no watermark, no border, no frame and no modern objects.")
    _WATER = ("the water is painted as broad soft washes of brown and grey with low rounded swells and fine spray, "
              "no curled wave crests, no foam claws")
    _COSTUME = ("Costume of the Lạc Việt of Bronze Age northern Vietnam: bare chest, loincloth or simple wrapped cloth, "
                "tall feathered headdress, bronze arm rings. No Chinese imperial dress, no dragon robes, no crowns, "
                "no scholar hats, no wide-sleeved silk robes")

    # id, still seed, still prompt (same wording as episode_full.json), what moves, short scene for the video prompt
    TEST_SHOTS = [
        ("S27", 4001,
         "the water spirit (a lean, restless young man with long loose black hair that flows like water, bare-chested "
         "with pale skin, a wrapped waist cloth in indigo and blue-green with a wave-pattern hem, a headband of white "
         "egret feathers, bronze arm rings, sharp eyes; mist, rain or river spray around him), standing on a rock in "
         "the middle of a river with both arms raised to the sky, black clouds spiralling above him, lightning inside "
         f"the clouds, the river beginning to rise around the rock, {_WATER}. {_COSTUME}",
         "Storm clouds spiral slowly above him, lightning flickers inside the clouds, the wind whips his long hair and "
         "waist cloth, the river swells and rises around the rock, rain begins to fall.",
         "A water spirit stands on a rock in a river with both arms raised to a dark sky."),
        ("S29", 4201,
         "Flood water bursting over a riverbank and rushing across flat rice fields, rank after rank of low brown swells "
         f"advancing like an army, {_WATER}, bamboo bending, a thatched stilt house in their path",
         "The brown flood water surges forward across the rice fields in rolling ranks, spray lifts in the wind, the "
         "bamboo bends and shakes, the water reaches the stilts of the house.",
         "A flood rushes across flat rice fields toward a thatched stilt house."),
        ("S32", 4501,
         "the mountain spirit (a tall, calm young man with a square jaw, long black hair tied in a topknot under a "
         "headdress of tall brown feathers, bare-chested with tanned skin, a wrapped waist cloth in ochre and earth "
         "brown, a moss-green shoulder cloth, bronze arm rings, bare feet; rock, soil or forest behind him), standing "
         "on the summit of a mountain with both hands lifting upward, the rock and forest of the mountain visibly "
         f"rising under his feet in layered slabs, flood water far below. {_COSTUME}",
         "The mountain slowly rises in layered slabs beneath him, dust and small stones fall from the rock, his "
         "shoulder cloth and feathers move in the wind, the flood water far below churns; he stays calm and steady.",
         "A mountain spirit on a summit lifts his hands as the mountain rises beneath him."),
    ]
    # Appended to every video prompt: keep the painting a painting.
    VIDEO_STYLE = ("The whole frame stays a hand-painted traditional ink-wash and gouache illustration with visible "
                   "brush texture and flat layered colour; the camera is almost static; smooth, natural, continuous "
                   "motion; faces and hands keep their shape.")
    # NOTE: the model card's default negative prompt contains "style, works, paintings" (Chinese), which would push
    # the video away from a painted look, so it is not used.
    NEGATIVE = ("static frozen image, morphing, warping, melting shapes, distorted face, deformed hands, extra fingers, "
                "extra limbs, flickering, sudden cuts, text, subtitles, letters, watermark, logo, photorealistic, "
                "live-action footage, 3D render, CGI, glossy, oversaturated, overexposed, blurry, low quality, "
                "jpeg artifacts")

    VIDEO_MODES = {   # model -> (width, height, frames, fps, steps, guidance)
        "5B 720p (mặc định)": ("wan5b", 1280, 704, 121, 24, 50, 5.0),
        "14B 720p, Lightning 4 bước (nhanh)": ("wan14b", 1280, 720, 81, 16, 4, 1.0),
        "14B 480p, Lightning 4 bước (dự phòng nếu 720p hết VRAM)": ("wan14b", 832, 480, 81, 16, 4, 1.0),
        "14B 720p, 40 bước đầy đủ (rất chậm, chỉ thử 1 cảnh)": ("wan14b", 1280, 720, 81, 16, 40, 3.5),
    }
    return (CLIPS, HF_CACHE, LIGHTNING_DIR, MODELS, NEGATIVE, STILLS, STILL_H, STILL_STEPS, STILL_W, STYLE,
            TEST_SHOTS, UPLOAD, VIDEO_MODES, VIDEO_STYLE, WORK, os)


@app.cell
def _(WORK, mo):
    # ---------------------------------------------------------------- helpers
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
        """Memory limit of this sandbox as the kernel enforces it (cgroup v2, then v1). /proc/meminfo shows the
        whole host, which is not what this notebook may use."""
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
        vals = []
        try:
            vals.append(shutil.disk_usage(path).free / 1e9)
        except Exception:
            pass
        vals = [v for v in vals if 0 <= v < 1e6]
        return min(vals) if vals else None

    def ram_peak_gib():
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20   # Linux: KiB

    def gpu_line():
        return sh(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,temperature.gpu",
                   "--format=csv,noheader"]) or "nvidia-smi returned nothing"

    def log_event(**rec):
        rec["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        with open(WORK / "clips_log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def error_report(stage):
        vers = []
        for m in ("torch", "diffusers", "transformers", "accelerate", "peft", "marimo"):
            try:
                vers.append(f"{m}={__import__('importlib.metadata').metadata.version(m)}")
            except Exception:
                vers.append(f"{m}=?")
        text = (f"COPY THIS BACK\nstage: {stage}\npython: {sys.version.split()[0]} on {platform.platform()}\n"
                f"gpu: {gpu_line()}\ncgroup memory: {cgroup_memory()}\nram peak: {ram_peak_gib():.1f} GiB\n"
                f"df: {sh(['df', '-h', str(WORK)])}\n{' '.join(vers)}\n\n{traceback.format_exc()[-6000:]}")
        (WORK / "last_error.txt").write_text(text, encoding="utf-8")
        return mo.md(f"### Lỗi ở bước `{stage}` - chép nguyên khối dưới đây gửi lại\n\n```text\n{text}\n```")

    return cgroup_memory, error_report, free_gb, gpu_line, json, log_event, ram_peak_gib, sh, sys, time


@app.cell
def _(WORK, cgroup_memory, gpu_line, mo, sh, sys):
    # ---------------------------------------------------------------- 1. environment
    import importlib.util as _ilu

    REQUIRED = {"numpy": "numpy", "torch": "torch", "PIL": "pillow", "imageio_ffmpeg": "imageio-ffmpeg",
                "diffusers": "diffusers", "transformers": "transformers", "accelerate": "accelerate",
                "safetensors": "safetensors", "huggingface_hub": "huggingface_hub", "ftfy": "ftfy", "peft": "peft"}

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
    ## 1. Kiểm tra môi trường (chụp màn hình bảng này gửi lại)

    | | |
    |---|---|
    | Python | `{sys.version.split()[0]}` |
    | GPU | `{gpu_line()}` |
    | RAM được phép dùng (cgroup) | **{cgroup_memory()}** |
    | Gói còn thiếu | {", ".join(f"`{p}`" for p in _missing) if _missing else "không thiếu gói nào"} |

    Đĩa, đúng như hệ thống báo (`df -h`):

    ```text
    {sh(["df", "-h", str(WORK)])}
    ```

    Cần cho cả bài thử: khoảng 33 GB (tranh) + 34,2 GB (5B) = **khoảng 67 GB**; thêm bước 14B: **khoảng 115 GB nữa**.
    Có nút xóa model đã dùng xong để lấy lại chỗ.
    """)
    return (missing_packages,)


@app.cell
def _(VIDEO_MODES, mo):
    install_btn = mo.ui.run_button(label="(Dự phòng) Cài gói còn thiếu", kind="warn")
    still_btn = mo.ui.run_button(label="Vẽ 3 khung hình đầu (Z-Image)", kind="success")
    free_zimage_btn = mo.ui.run_button(label="Xóa file Z-Image khỏi đĩa (khoảng 33 GB)", kind="neutral")
    dl5_btn = mo.ui.run_button(label="Tải model 5B (34,2 GB)", kind="success")
    dl14a_btn = mo.ui.run_button(label="14B phần 1: VAE + chuyên gia nhiễu cao (57,7 GB)", kind="success")
    dl14b_btn = mo.ui.run_button(label="14B phần 2: chuyên gia nhiễu thấp (57,2 GB)", kind="success")
    dl14c_btn = mo.ui.run_button(label="14B phần 3: Lightning LoRA 4 bước (2,5 GB)", kind="success")
    free5_btn = mo.ui.run_button(label="Xóa transformer 5B khỏi đĩa (20 GB, giữ bộ mã hóa chữ)", kind="neutral")
    mode_pick = mo.ui.dropdown(options=list(VIDEO_MODES), value="5B 720p (mặc định)", label="Model / chế độ")
    shot_pick = mo.ui.multiselect(options=["S27", "S29", "S32"], value=["S27", "S29", "S32"], label="Cảnh")
    seed_in = mo.ui.number(start=0, stop=10**9, step=1, value=7001, label="Seed video (đổi để làm lại)")
    clip_btn = mo.ui.run_button(label="Tạo clip", kind="success")
    return (clip_btn, dl14a_btn, dl14b_btn, dl14c_btn, dl5_btn, free5_btn, free_zimage_btn, install_btn, mode_pick,
            seed_in, shot_pick, still_btn)


@app.cell
def _(install_btn, missing_packages, mo, sys):
    # ---------------------------------------------------------------- 2. packages (fallback)
    import shutil as _sh
    import subprocess as _sp

    _out = ""
    if install_btn.value and missing_packages():
        _cmd = (["uv", "pip", "install", "--python", sys.executable] if _sh.which("uv")
                else [sys.executable, "-m", "pip", "install"]) + missing_packages()
        _r = _sp.run(_cmd, capture_output=True, text=True)
        _out = f"`{' '.join(_cmd)}` -> exit {_r.returncode}\n\n```text\n{(_r.stdout + _r.stderr)[-3000:]}\n```"
        import importlib as _il
        _il.invalidate_caches()
    deps_missing_after = missing_packages()
    mo.vstack([mo.md("## 2. Cài gói\n\nĐồng ý khi marimo hỏi cài gói ở ô kế tiếp; chỉ bấm nút này nếu cách đó "
                     "không được, rồi khởi động lại kernel."), install_btn, mo.md(_out),
               mo.md(f"Gói còn thiếu sau bước này: **{', '.join(deps_missing_after) or 'không'}**")])
    return (deps_missing_after,)


@app.cell
def _(deps_missing_after, error_report, mo):
    # ---------------------------------------------------------------- imports
    try:
        import accelerate  # noqa: F401
        import diffusers
        import ftfy  # noqa: F401  (the Wan pipelines clean prompts with it)
        import imageio_ffmpeg
        import numpy as np
        import peft  # noqa: F401  (LoRA loading)
        import torch
        import transformers  # noqa: F401
        from PIL import Image, ImageOps
    except ModuleNotFoundError:
        raise
    except Exception:
        mo.stop(True, error_report("imports"))
    _ok = all(hasattr(diffusers, n) for n in ("ZImagePipeline", "WanImageToVideoPipeline", "AutoencoderKLWan"))
    mo.stop(not _ok, mo.md(f"**Dừng lại:** diffusers {diffusers.__version__} thiếu ZImagePipeline hoặc "
                           "WanImageToVideoPipeline; nâng cấp diffusers trong bảng Packages."))
    mo.md(f"Đã import. torch `{torch.__version__}`, CUDA `{torch.cuda.is_available()}`, diffusers "
          f"`{diffusers.__version__}`. Còn thiếu: {deps_missing_after or 'không'}.")
    return Image, ImageOps, diffusers, imageio_ffmpeg, np, torch


@app.cell
def _(HF_CACHE, MODELS, os):
    # ---------------------------------------------------------------- downloads + model store
    import builtins as _b
    import gc
    import shutil as _shutil
    from huggingface_hub import snapshot_download

    STORE = _b.__dict__.setdefault("_avp_clips_models", {})   # survives cell re-runs

    PATTERNS = {
        "zimage": ["model_index.json", "scheduler/*", "text_encoder/*", "tokenizer/*", "vae/*", "transformer/*"],
        "wan5b": ["model_index.json", "scheduler/*", "text_encoder/*", "tokenizer/*", "vae/*", "transformer/*"],
        "wan14b_a": ["model_index.json", "scheduler/*", "vae/*", "transformer/*"],
        "wan14b_b": ["model_index.json", "transformer_2/*"],
        "wan5b_text": ["model_index.json", "text_encoder/*", "tokenizer/*"],
    }

    def snap(key):
        repo_key = {"wan14b_a": "wan14b", "wan14b_b": "wan14b", "wan5b_text": "wan5b"}.get(key, key)
        repo, rev = MODELS[repo_key]
        return snapshot_download(repo, revision=rev, cache_dir=HF_CACHE, allow_patterns=PATTERNS[key])

    def local_snap(repo_key):
        """Snapshot folder if it was downloaded already (no network)."""
        repo, rev = MODELS[repo_key]
        p = HF_CACHE / ("models--" + repo.replace("/", "--")) / "snapshots" / rev
        return str(p) if p.is_dir() else None

    def free_gpu(*keys):
        for k in keys or list(STORE):
            STORE.pop(k, None)
        gc.collect()
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def delete_repo_files(repo_key, sub=None):
        repo, _ = MODELS[repo_key]
        root = HF_CACHE / ("models--" + repo.replace("/", "--"))
        if sub is None:
            _shutil.rmtree(root, ignore_errors=True)
            return
        # snapshot entries are links into blobs/: remove the blobs they point to, then the links
        for snapdir in (root / "snapshots").glob("*"):
            for f in (snapdir / sub).glob("*"):
                try:
                    target = f.resolve()
                    f.unlink()
                    if target.exists() and target != f:
                        target.unlink()
                except Exception:
                    pass

    _ = os
    return STORE, delete_repo_files, free_gpu, local_snap, snap


@app.cell
def _(Image, ImageOps, MODELS, STILLS, STILL_H, STILL_STEPS, STILL_W, STORE, STYLE, TEST_SHOTS, UPLOAD, error_report,
      free_gpu, free_zimage_btn, delete_repo_files, log_event, mo, snap, still_btn, time, torch):
    # ---------------------------------------------------------------- 3. start frames
    def start_frame_path(sid):
        up = UPLOAD / f"{sid}.png"
        return up if up.exists() else STILLS / f"{sid}.png"

    def draw_stills():
        from diffusers import ZImagePipeline
        missing = [s for s in TEST_SHOTS if not start_frame_path(s[0]).exists()]
        if not missing:
            return []
        free_gpu()
        p = snap("zimage")
        pipe = ZImagePipeline.from_pretrained(p, torch_dtype=torch.bfloat16).to("cuda")
        STORE["zimage"] = pipe
        pipe.set_progress_bar_config(disable=True)
        done = []
        for sid, seed, prompt, *_ in missing:
            t0 = time.perf_counter()
            with torch.inference_mode():
                im = pipe(prompt=f"{prompt.rstrip('. ')}. {STYLE}", height=STILL_H, width=STILL_W,
                          num_inference_steps=STILL_STEPS + 1, guidance_scale=0.0,
                          generator=torch.Generator("cpu").manual_seed(seed)).images[0]
            im.save(STILLS / f"{sid}.png")
            log_event(stage="still", shot=sid, seed=seed, wall_s=round(time.perf_counter() - t0, 1))
            done.append(sid)
        free_gpu("zimage")          # the video model needs the card
        return done

    _msg = ""
    if still_btn.value:
        try:
            _t0 = time.perf_counter()
            _d = draw_stills()
            _msg = f"Đã vẽ {len(_d)} khung trong {time.perf_counter() - _t0:.0f} s (gồm tải model). Z-Image đã rời GPU."
        except Exception:
            mo.stop(True, error_report("stills"))
    if free_zimage_btn.value:
        free_gpu("zimage")
        delete_repo_files("zimage")
        _msg += " Đã xóa file Z-Image khỏi đĩa."

    def _thumb(path):
        import io
        im = Image.open(path).convert("RGB")
        im = ImageOps.contain(im, (480, 270))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88)
        return buf.getvalue()

    _have = [s[0] for s in TEST_SHOTS if start_frame_path(s[0]).exists()]
    mo.vstack([
        mo.md("## 3. Khung hình đầu\n\nẢnh trong `avp_clips/stills_upload/<mã cảnh>.png` (nếu có) được dùng thay "
              "cho ảnh vẽ ở đây."),
        mo.hstack([still_btn, free_zimage_btn]), mo.md(_msg),
        mo.hstack([mo.image(src=_thumb(start_frame_path(s)), caption=f"{s} ({start_frame_path(s).parent.name})")
                   for s in _have]) if _have else mo.md("_Chưa có khung hình nào._"),
    ])
    return (start_frame_path,)


@app.cell
def _(MODELS, delete_repo_files, dl14a_btn, dl14b_btn, dl14c_btn, dl5_btn, error_report, free5_btn, free_gb,
      LIGHTNING_DIR, HF_CACHE, local_snap, mo, sh, snap, time, WORK):
    # ---------------------------------------------------------------- 4. downloads (one button per part)
    from pathlib import Path as _Path

    from huggingface_hub import hf_hub_download

    _log = []

    def _dl(label, fn):
        t0 = time.perf_counter()
        try:
            fn()
            _log.append(f"{label}: xong trong {time.perf_counter() - t0:.0f} s")
        except Exception:
            mo.stop(True, error_report(f"download {label}"))

    if dl5_btn.value:
        _dl("5B", lambda: snap("wan5b"))
    if dl14a_btn.value:
        _dl("14B phần 1", lambda: (snap("wan5b_text"), snap("wan14b_a")))
    if dl14b_btn.value:
        _dl("14B phần 2", lambda: snap("wan14b_b"))
    if dl14c_btn.value:
        _dl("Lightning", lambda: [hf_hub_download(MODELS["lightning"][0], f"{LIGHTNING_DIR}/{n}_noise_model.safetensors",
                                                  revision=MODELS["lightning"][1], cache_dir=HF_CACHE)
                                  for n in ("high", "low")])
    if free5_btn.value:
        delete_repo_files("wan5b", "transformer")
        _log.append("Đã xóa transformer 5B (bộ mã hóa chữ giữ lại cho 14B).")

    def _has(repo_key, sub):
        s = local_snap(repo_key)
        return bool(s) and any((_Path(s) / sub).glob("*.safetensors"))

    _state = {"5B": _has("wan5b", "transformer"), "bộ mã hóa chữ": _has("wan5b", "text_encoder"),
              "14B nhiễu cao": _has("wan14b", "transformer"), "14B nhiễu thấp": _has("wan14b", "transformer_2")}
    _free = free_gb()
    mo.vstack([
        mo.md("## 4. Tải model video\n\nBấm từng nút, đợi xong rồi mới bấm nút sau. Bước 14B chỉ cần khi 5B chưa "
              "đạt."),
        mo.hstack([dl5_btn, free5_btn]), mo.hstack([dl14a_btn, dl14b_btn, dl14c_btn]),
        mo.md("\n\n".join(_log)),
        mo.md("Đã có trên đĩa: " + ", ".join(f"{k} {'✔' if v else '✘'}" for k, v in _state.items()) +
              f"  \nĐĩa trống (Python): {f'{_free:.0f} GB' if _free is not None else 'không xác định'}"
              f"\n\n```text\n{sh(['df', '-h', str(WORK)])}\n```"),
    ])
    return


@app.cell
def _(LIGHTNING_DIR, HF_CACHE, MODELS, NEGATIVE, STORE, VIDEO_MODES, VIDEO_STYLE, free_gpu, local_snap, os, snap,
      torch):
    # ---------------------------------------------------------------- video functions
    from pathlib import Path as _P

    def video_prompt(shot):
        sid, _seed, _still, motion, scene = shot
        return f"{scene} {motion} {VIDEO_STYLE}"

    def encode_prompts(texts):
        """Text encoder on the GPU once, embeddings kept on the CPU, encoder freed before the video model loads."""
        from diffusers import WanPipeline
        from transformers import AutoTokenizer, UMT5EncoderModel
        cached = STORE.setdefault("embeds", {})
        todo = [t for t in texts + [NEGATIVE] if t not in cached]
        if todo:
            p = local_snap("wan5b") or snap("wan5b_text")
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
            STORE["tokenizer_path"] = p
        return cached

    def load_video_pipe(mode):
        model, *_rest, steps, _g = VIDEO_MODES[mode]
        lightning = model == "wan14b" and steps <= 8
        tag = (model, lightning)
        if STORE.get("video_tag") == tag:
            return STORE["video"]
        free_gpu("video")
        from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanTransformer3DModel
        from transformers import AutoTokenizer
        p = local_snap(model) or snap("wan5b" if model == "wan5b" else "wan14b_a")
        _need = ["transformer"] + (["transformer_2"] if model == "wan14b" else [])
        _gone = [d for d in _need if not any((_P(p) / d).glob("*.safetensors"))]
        if _gone:
            raise RuntimeError(f"Chưa tải đủ model {model}: thiếu {_gone}. Bấm các nút tải ở mục 4 trước.")
        tok = AutoTokenizer.from_pretrained(STORE.get("tokenizer_path") or local_snap("wan5b"), subfolder="tokenizer")
        vae = AutoencoderKLWan.from_pretrained(p, subfolder="vae", torch_dtype=torch.float32).to("cuda")
        # load straight onto the GPU, shard by shard, so the 32 GiB of system RAM is not the limit
        tr = WanTransformer3DModel.from_pretrained(p, subfolder="transformer", torch_dtype=torch.bfloat16,
                                                   device_map="cuda")
        kw = {}
        if model == "wan14b":
            torch.cuda.empty_cache()
            kw["transformer_2"] = WanTransformer3DModel.from_pretrained(p, subfolder="transformer_2",
                                                                        torch_dtype=torch.bfloat16, device_map="cuda")
        pipe = WanImageToVideoPipeline.from_pretrained(p, tokenizer=tok, text_encoder=None, vae=vae, transformer=tr,
                                                       torch_dtype=torch.bfloat16, **kw)
        if lightning:
            from huggingface_hub import hf_hub_download
            repo, rev = MODELS["lightning"]
            for name, into2 in (("high", False), ("low", True)):
                f = hf_hub_download(repo, f"{LIGHTNING_DIR}/{name}_noise_model.safetensors", revision=rev,
                                    cache_dir=HF_CACHE)
                pipe.load_lora_weights(os.path.dirname(f), weight_name=os.path.basename(f),
                                       adapter_name=f"light_{name}", load_into_transformer_2=into2)
        pipe.set_progress_bar_config(disable=False)
        STORE["video"], STORE["video_tag"] = pipe, tag
        return pipe

    def write_mp4(frames, path, fps):
        import imageio_ffmpeg
        import numpy as np
        h, w = frames[0].shape[:2]
        gen = imageio_ffmpeg.write_frames(str(path), (w, h), fps=fps, codec="libx264", macro_block_size=1,
                                          output_params=["-crf", "17", "-preset", "medium"])
        gen.send(None)
        for f in frames:
            gen.send(np.ascontiguousarray((np.clip(f, 0, 1) * 255).round().astype("uint8")))
        gen.close()

    return encode_prompts, load_video_pipe, video_prompt, write_mp4


@app.cell
def _(CLIPS, Image, ImageOps, NEGATIVE, TEST_SHOTS, VIDEO_MODES, clip_btn, encode_prompts, error_report, gpu_line,
      load_video_pipe, log_event, mo, mode_pick, ram_peak_gib, seed_in, shot_pick, start_frame_path, time, torch,
      video_prompt, write_mp4):
    # ---------------------------------------------------------------- 5. make clips
    _rows, _vids = [], []
    if clip_btn.value:
        _mode = mode_pick.value
        _model, _w, _h, _nf, _fps, _steps, _g = VIDEO_MODES[_mode]
        _shots = [s for s in TEST_SHOTS if s[0] in shot_pick.value and start_frame_path(s[0]).exists()]
        mo.stop(not _shots, mo.md("**Chưa có khung hình đầu cho cảnh đã chọn.** Bấm nút vẽ ở mục 3 trước."))
        try:
            _t0 = time.perf_counter()
            _emb = encode_prompts([video_prompt(s) for s in _shots])
            _t_enc = time.perf_counter() - _t0
            _t0 = time.perf_counter()
            _pipe = load_video_pipe(_mode)
            _t_load = time.perf_counter() - _t0
            _neg = _emb[NEGATIVE]
            for _s in _shots:
                _sid = _s[0]
                _img = ImageOps.fit(Image.open(start_frame_path(_sid)).convert("RGB"), (_w, _h), Image.LANCZOS)
                torch.cuda.reset_peak_memory_stats()
                _t1 = time.perf_counter()
                with torch.inference_mode():
                    _kw = dict(image=_img, prompt_embeds=_emb[video_prompt(_s)].to("cuda", torch.bfloat16),
                               height=_h, width=_w, num_frames=_nf, num_inference_steps=_steps, guidance_scale=_g,
                               generator=torch.Generator("cuda").manual_seed(int(seed_in.value)), output_type="np")
                    if _g > 1.0:
                        _kw["negative_prompt_embeds"] = _neg.to("cuda", torch.bfloat16)
                    if _model == "wan14b":
                        _kw["guidance_scale_2"] = _g
                    _frames = _pipe(**_kw).frames[0]
                _wall = time.perf_counter() - _t1
                _path = CLIPS / f"{_sid}_{_model}_{_steps}st_{_w}x{_h}_seed{int(seed_in.value)}.mp4"
                write_mp4(list(_frames), _path, _fps)
                _vram = torch.cuda.max_memory_allocated() / 2**30
                log_event(stage="clip", shot=_sid, mode=_mode, seed=int(seed_in.value), wall_s=round(_wall, 1),
                          peak_vram_gib=round(_vram, 1), ram_peak_gib=round(ram_peak_gib(), 1),
                          frames=int(len(_frames)), fps=_fps, file=_path.name)
                _rows.append(f"| {_sid} | {_wall:.0f} s | {len(_frames)} khung / {len(_frames) / _fps:.1f} s | "
                             f"{_vram:.1f} GiB | {ram_peak_gib():.1f} GiB | `{_path.name}` |")
                _vids.append(mo.vstack([mo.md(f"**{_sid}**"), mo.video(src=_path.read_bytes(), controls=True,
                                                                        loop=True, width=640)]))
            _rows.insert(0, f"Mã hóa chữ {_t_enc:.0f} s, nạp model {_t_load:.0f} s. GPU: `{gpu_line()}`\n\n"
                            "| Cảnh | Thời gian tạo | Độ dài | VRAM đỉnh | RAM đỉnh | File |\n|---|---|---|---|---|---|")
        except Exception:
            mo.stop(True, error_report(f"clips {_mode}"))
    mo.vstack([
        mo.md("## 5. Tạo clip\n\nChọn chế độ, cảnh và seed rồi bấm **Tạo clip**. Đổi seed để làm lại một cảnh. "
              "Model đã nạp được giữ lại giữa các lần bấm."),
        mo.hstack([mode_pick, shot_pick, seed_in]), clip_btn,
        mo.md("\n".join(_rows)), mo.hstack(_vids, wrap=True) if _vids else mo.md(""),
        mo.md("Khi xem, để ý: nét tranh có còn (hay thành phim 3D/ảnh thật), mặt và tay có méo không, chuyển động có "
              "tự nhiên và đúng câu chuyện không."),
    ])
    return


@app.cell
def _(CLIPS, STILLS, WORK, mo):
    # ---------------------------------------------------------------- 6. download everything
    import io as _io
    import zipfile as _zf

    def _zip():
        buf = _io.BytesIO()
        with _zf.ZipFile(buf, "w", _zf.ZIP_STORED) as z:
            for p in sorted(CLIPS.glob("*.mp4")) + sorted(STILLS.glob("*.png")):
                z.write(p, f"{p.parent.name}/{p.name}")
            for name in ("clips_log.jsonl", "last_error.txt"):
                if (WORK / name).exists():
                    z.write(WORK / name, name)
        return buf.getvalue()

    _n = len(list(CLIPS.glob("*.mp4")))
    mo.vstack([mo.md(f"## 6. Tải về\n\n{_n} clip trong `{CLIPS}`. File zip gồm clip, khung hình đầu và nhật ký "
                     "thời gian (gửi file `clips_log.jsonl` lại để tính thời gian cho cả tập)."),
               mo.download(data=_zip, filename="A001_clips_test.zip", label="Tải zip")])
    return


if __name__ == "__main__":
    app.run()

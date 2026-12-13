# Film pipeline integrations: source-verified notes

Method: read-only. Installed diffusers 0.43.0 source was read; model cards, JSON configs, example scripts and docs were fetched as text with curl. Nothing was executed, so every "call sequence" below is derived from source, not run. Items I could not confirm are marked UNVERIFIED; numbers I derived by arithmetic are marked ESTIMATE.

Path shorthand (all under `.venv\Lib\site-packages\diffusers\`):
- `PK/` = `modular_pipelines\pika_h3_flex\`
- `MP` = `modular_pipelines\modular_pipeline.py`
- `LORA` = `loaders\lora_pipeline.py`
- `MM3/` = `modular_pipelines\minimax_music3\`

Remote sources: `Pika-Labs/Pika-H3-Flex` at rev `ca45d99f9b1d1859ffb9dc1cd6bfaaa994257f56` (README.md, modular_model_index.json, examples/*, ref2va/manifest.json, processor/processor_config.json, component configs); `github.com/Pika-Labs/Pika-H3-Flex` main (README.md, docs/hardware.md, docs/prompt-guidance.md, docs/showcases.md, examples/prompts/*.txt).

---

## A. Pika H3 Flex `ref2va` (omni-reference)

### A1. Reference dataclasses

- Import path: `from diffusers.modular_pipelines.pika_h3_flex import PikaH3FlexImageReference, PikaH3FlexVideoReference, PikaH3FlexAudioReference, PikaH3FlexReference` (`PK/__init__.py:25-30`, docstring `PK/references.py:62-66`). They are NOT exported from top-level `diffusers` (only `PikaH3FlexBlocks`, `PikaH3FlexModularPipeline` are: `diffusers/__init__.py:608-609`).
- `PikaH3FlexReference`: empty `@dataclass` base (`PK/references.py:45-78`). The setup step rejects anything that is not an instance of it (`PK/before_encoder.py:395-401`), so plain PIL images or paths in `references` raise.
- `PikaH3FlexImageReference(image)` (`PK/references.py:81-107`): one field `image: PIL.Image | np.ndarray (H,W,3) | torch.Tensor (3,H,W)`, uint8 or float in [0,1]. Class attrs `kind = "image"`, `has_audio = False`. `from_file(media)` = `cls(image=load_image(str(media)))`, path or URL only (line 107).
- `PikaH3FlexVideoReference(frames, fps=None, audio=None, sample_rate=None)` (`PK/references.py:110-169`): `fps` defaults to 24.0 in `__post_init__`; `has_audio` is a property (`audio is not None`); `from_file` needs PyAV and brings fps + soundtrack along.
- `PikaH3FlexAudioReference(audio, sample_rate=None)` (`PK/references.py:172-208`): `(channels, samples)` tensor; `kind="audio"`.
- Building one from a PIL image in memory: `PikaH3FlexImageReference(image=pil.convert("RGB"))`. GOTCHA: the setup step converts tensors/arrays but passes a PIL image through untouched apart from the resize (`PK/before_encoder.py:489-512`), and the VAE encode step does `torch.from_numpy(np.array(reference.image)).permute(2, 0, 1)` (`PK/encoders.py:737`). An RGBA / L / P-mode PIL image therefore reaches the VAE with the wrong channel count. `from_file` is safe because `load_image` does `exif_transpose` + `convert("RGB")` (`utils/loading_utils.py:47-52`); `diffusers.utils.load_image(pil)` also accepts a PIL object and does the same.
- Order is semantic: it sets the `<Picture i>` numbering and the rotary clock (`PK/references.py:18-21`), so keep the list order identical in both phases.

### A2. Blocks for `workflow="ref2va"` and the two-phase split

Derivation: top-level names `before_encode, text_encoder, vae_encoder, denoise, decode` (`PK/modular_blocks_pika_h3_flex.py:757-770`); `_workflow_map["ref2va"] = {"prompt": True, "references": True}` (line 779); every auto block picks its `ref2va` branch when `references` is set (lines 109-114, 165-170, 220-225, 598-603); traversal flattens with `parent.child` names, a conditional resolving to a leaf keeps the parent name, and a `LoopSequentialPipelineBlocks` counts as a leaf (`MP:1278-1308`, `MP:874-905`). Not executed; the flat fl2va names you already see follow the same scheme.

| # | flat name | class | components it needs |
|---|---|---|---|
| 1 | `before_encode` | `PikaH3FlexRef2VASetupStep` | `image_processor` only (`VaeImageProcessor`, `from_config`, no weights) (`PK/before_encoder.py:199-207`) |
| 2 | `text_encoder` | `PikaH3FlexRef2VATextEncoderStep` | `text_encoder`, `tokenizer`, `processor` (`PK/encoders.py:417-422`) |
| 3 | `vae_encoder` | `PikaH3FlexRef2VAReferenceEncoderStep` | `vae` AND `audio_vae` (`PK/encoders.py:683-687`); `audio_vae.config` is read unconditionally at lines 731-732, so `audio_vae` must be loaded even for image-only references |
| 4 | `denoise.prepare_layout` | `PikaH3FlexRef2VAPrepareLayoutStep` | none (reads `components.patch_size`) |
| 5 | `denoise.prepare_condition_latents` | `PikaH3FlexPrepareConditionLatentsStep` | `scheduler` |
| 6 | `denoise.prepare_latents` | `PikaH3FlexPrepareLatentsStep` | none |
| 7 | `denoise.prepare_latents_ref2va` | `PikaH3FlexRef2VAPrepareLatentsStep` | none |
| 8 | `denoise.set_timesteps` | `PikaH3FlexSetTimestepsStep` | `scheduler`, `audio_scheduler` |
| 9 | `denoise.denoise` | `PikaH3FlexRef2VADenoiseStep` (loop) | `transformer_ref` (`PK/denoise.py:138-142`, 61-62), `scheduler`, `audio_scheduler` |
| 10 | `denoise.after_denoise` | `PikaH3FlexAfterDenoiseStep` | none |
| 11 | `decode.video` | `PikaH3FlexVideoDecodeStep` | `vae`, `video_processor` |
| 12 | `decode.audio` | `PikaH3FlexAudioDecodeStep` | `audio_vae` |

(sub-names 4-10 from `PK/modular_blocks_pika_h3_flex.py:485-502`; 11-12 from lines 647-648.)

Text-encoder step, exact contract (`PK/encoders.py:424-453`, `622-665`):
- Inputs: `prompt` (must be a single `str`, lines 627-631) and `normalized_references` (`required=True`). Nothing else.
- It does NOT read `condition_latents` or anything from the VAE step. It DOES need the setup step's `normalized_references` (the resized PIL images go through `processor.image_processor`, lines 518-523).
- Outputs: `prompt_embeds` `(1, T, 5120)` in the text encoder's dtype on the execution device (lines 653-661, `get_qwen3vl_prompt_embeds` line 100), and `text_token_tags` `(T,)` `torch.long` on CPU (line 662).
- One conditioner call covers labels + vision blocks + prompt together (lines 597-620), so embeddings cannot be cached per reference and reused across prompts: Phase A runs once per shot.

Phase A = `before_encode` + `text_encoder`.
- Setup needs no model weights. Without `vae`/`transformer` loaded its geometry falls back to the real values: `canvas_multiple` = 16 x 2 = 32, `vae_frames_per_chunk` 17, `vae_latents_per_chunk` 5, `audio_sampling_rate` 32000 (`PK/modular_pipeline.py:250-300`), so Phase A and Phase B setups agree.
- Call: `prompt`, `references`, `height`, `width`, `num_frames`; `output=["prompt_embeds", "text_token_tags"]`.

Phase B = everything except `text_encoder`: `before_encode`, `vae_encoder`, `denoise.*`, `decode.*`.
- Components: `transformer_ref`, `vae`, `audio_vae` (schedulers and the two processors come with them / from config).
- Call: `references` (same objects, same order), `height`, `width`, `num_frames`, `prompt_embeds`, `text_token_tags`, `generator`, `output_type="np"`; `output=["videos", "audio", "sampling_rate"]`.
- Setup re-runs in Phase B; it is deterministic PIL LANCZOS resizing (`PK/before_encoder.py:507-512`), so `normalized_references` need not be cached.

What must be cached between phases: only `prompt_embeds` and `text_token_tags`. ESTIMATE of `prompt_embeds` size: `T x 5120 x 2` bytes in bf16, about 150 MB for two 16:9-ish stills at 768p, about 670 MB for nine (T is dominated by image tokens, see A5).

Consistency rule: `height`/`width` must be identical in both phases, because the canvas tier decides the size references are normalized to (A5) and so the number of vision tokens baked into `text_token_tags`. Nothing cross-checks the text rows against the VAE latents, so a mismatch would run without error and be silently wrong (the layout only reads `text_token_tags.shape[0]`, `PK/before_denoise.py:618`).

Alternative Phase B without `before_encode`: pass cached `normalized_references` plus already-resolved `height`, `width`, `num_frames` (all `required=True` in the ref2va layout step, `PK/before_denoise.py:508-515`). `num_frames` must then already be `17n+5` or `video_latent_num_frames` raises (`PK/modular_pipeline.py:186-189`). Keeping `before_encode` is simpler.

Sketch (derived, not run):
```py
from diffusers.modular_pipelines import SequentialPipelineBlocks
from diffusers.modular_pipelines.pika_h3_flex import PikaH3FlexImageReference

full = ModularPipeline.from_pretrained(repo, revision=rev, cache_dir=cd, workflow="ref2va")
sb = full.blocks.sub_blocks
a_blocks = SequentialPipelineBlocks.from_blocks_dict({k: sb[k] for k in ("before_encode", "text_encoder")})
b_blocks = SequentialPipelineBlocks.from_blocks_dict({k: v for k, v in sb.items() if k != "text_encoder"})

refs = [PikaH3FlexImageReference(image=still.convert("RGB")),      # <Picture 1>
        PikaH3FlexImageReference(image=sheet.convert("RGB"))]      # <Picture 2>

# Phase A (text_encoder on cuda)
out = pipe_a(prompt=prompt, references=refs, height=768, width=1344, num_frames=124,
             output=["prompt_embeds", "text_token_tags"])
# save out["prompt_embeds"].cpu(), out["text_token_tags"] (already CPU)

# Phase B (transformer_ref + vae + audio_vae)
pipe_b.load_lora_weights(repo, revision=rev, cache_dir=cd,
                         weight_name="ref2va/adapter.safetensors", load_into_transformer_ref=True)
res = pipe_b(references=refs, height=768, width=1344, num_frames=124,
             prompt_embeds=embeds.to("cuda"), text_token_tags=tags,   # tags stay on CPU
             generator=gen, output_type="np", output=["videos", "audio", "sampling_rate"])
```

### A3. How the prompt refers to references

Labels the pipeline itself prepends (`PK/encoders.py:603-619`):
```py
counts = {"image": 0, "video": 0, "audio": 0}
for reference in references:
    if reference.has_audio:
        counts["audio"] += 1
        emit(text(f"<Audio {counts['audio']}>: "))
    if reference.kind == "image":
        counts["image"] += 1
        emit(text(f"<Picture {counts['image']}>: "))
        emit(vision("<|image_pad|>", image_token_counts[counts["image"] - 1]))
    elif reference.kind == "video":
        counts["video"] += 1
        emit(text(f"<Video {counts['video']}>: "))
        ...
emit(text(prompt))
```
- So image k in list order is presented as `<Picture k>: ` + `<|vision_start|>` + N x `<|image_pad|>` + `<|vision_end|>`, then the prompt verbatim: no chat template, no special tokens (docstring lines 565-569). Counters are per modality. Vision rows are tagged as video (tag 0), label and prompt rows as text (tag 1).
- The same `"<Picture {i}>: "` label is used for fl2va keyframes (`PK/encoders.py:294`).

Official wording (two conventions coexist in official material):
- Prompt guide, Ref2VA section (`docs/prompt-guidance.md` section 3): six fields in order `subject_definitions`, `summary` (starting with `[reference generation]`, `[video editing]` or `[video continuation]`), `retention_analysis`, `detailed_description`, `overall_soundscape`, `non_diegetic_music`. Labels: "Use `<Video N>` for an original video asset. Use `<Subject N>` for the specific person, object, action, style or other content referenced from any asset. Use `<Picture N>` for concrete frame anchors and `<Audio N>` for supplied, enabled audio." Retention markers: `fully_preserved`, `partially_preserved`, `attribute_transfer`, `weak_reference`. Example: "`<Subject 1> is the woman from Picture 1, retaining her face, hair and outfit.`"
- Character sheets (guide, section 3 and Example 7): "`<Subject 1> is the single wolf identity shown in the different views of Picture 2 ...`", "`use the different views as identity evidence only`", "`The character-sheet panels, alternate views, labels and borders are not displayed.`" Common-fix line: "Use only the character appearance; show one character in a cafe, without the panels, labels or alternative views."
- The Diffusers ref2va example prompt (`examples/assets/ref2va/prompt.txt`, passed verbatim) uses free text with a different spelling: "`References: @Image1 is the character sheet (front, three-quarter and back views of ONE character). @Image2 is the environment. @Video1 is the motion reference only. ...`". Showcase prompts use "Image 1" / "reference image 1".
- "This shot opens on reference image k": the guide has NO Ref2VA template for it. Closest official wordings:
  - FL2VA only (hard keyframe): "`For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.`" then "`[Shot 1] Begin from <Picture 1>. ...`"
  - Showcase "Feel the bass": "`SHOT 1 (0-2.5s): OPENS on exactly the composition of reference image 1 — same framing and angle, ...`"
  - fl2va example prompt: "`SHOT 1 (0-4s): Starting on reference image 1: ...`"
  - Showcase "Frog rally": "`top-down from directly overhead, as in Image 1`"
  - UNVERIFIED: which task (fl2va or ref2va) the single-image showcases were made with (manifest lists inputs only), and whether the FL2VA alignment sentence has any effect under ref2va.
- Multi-shot syntax (guide section 4): `[Shot 1]` with no timestamp, later shots "`[Shot 2] At 00:03.000, ...`"; dialogue `(S1) ... <d>[English] line</d>`.
- Model-card limit: prompt 1 to 8,000 characters (CLI limit; not enforced in the diffusers blocks as far as I read).

### A4. LoRA adapter for ref2va

- File: `ref2va/adapter.safetensors`, 2,767,274,120 bytes, FP32, rank 128 / alpha 128, trunk `transformer_ref`, target modules `to_q, to_k, to_v, to_out.0, ff.net.0.proj, ff.net.2`, `numerics_policy: fp32_conditioning_v1` (`ref2va/manifest.json`; HF tree listing).
- Routing (`LORA:7274-7387`): an unprefixed PEFT dump gets a `transformer.` prefix (`LORA:7221-7228`); then `into_ref = load_into_transformer_ref or transformer is None` (`LORA:7340`) sends `transformer.`-prefixed layers to `transformer_ref` via `load_lora_into_transformer_ref(..., prefix="transformer")` (`LORA:7354-7365`). Class docstring: "the `ref2va` adapter into `transformer_ref` — on its own when the pipeline holds that partition alone (`workflow="ref2va"`), with `load_into_transformer_ref=True` when it holds both" (`LORA:7519-7524`).
- Exact call: `pipe_b.load_lora_weights(repo, weight_name="ref2va/adapter.safetensors", revision=rev, cache_dir=...)`. `revision` and `cache_dir` are consumed by `lora_state_dict` (`LORA:7169-7178`). Official example: `pipe.load_lora_weights(source, revision=args.revision, weight_name=f"{task}/adapter.safetensors")` (`examples/_common.py:72`).
- Recommendation: also pass `load_into_transformer_ref=True`. It is a no-op when only `transformer_ref` is loaded, and it raises instead of mis-routing if `transformer_ref` is missing (`LORA:7341-7346`). Without the flag, a pipeline holding BOTH partitions puts the adapter into `transformer` with only a warning (`LORA:7347-7353`).
- UNVERIFIED: the adapter's key layout (I did not download it); the routing above assumes the PEFT-dump format the docstring states.

### A5. Resolution rules, token counts, memory

Tier rule (`PK/modular_pipeline.py:67-96`): smallest tier whose `short_edge >= min(height, width)`.
- 832x480 -> `p480` -> `reference_short_edge = 1024`.
- 1344x768 -> `p768` -> `reference_short_edge = 2048`.
- Also: short edge 544 -> `p544` -> 1024; anything from 545 to 768 -> `p768` -> 2048. Comment says only the 480p and 768p tiers are exposed by the released package (lines 65-66), so `p544` is UNVERIFIED quality-wise.

Image normalization (`PK/before_encoder.py:479-512`): `scale = reference_short_edge / min(w, h)`; each side rounded to a multiple of 32; "upscaling included and with *no* area cap". Aspect must be within 1:4 to 4:1 (lines 505-506). A small input image is upscaled to the tier edge, so shrinking the source does not reduce cost; only the aspect ratio (and the tier) does.

Rows per image (arithmetic from the above; patch (1,2,2) from `transformer_ref/config.json`, VAE spatial factor 16):
- VAE latent rows = `(H'/32) x (W'/32)` (`PK/before_denoise.py:650-653`).
- Qwen vision tokens = the same number: processor `patch_size 16`, `merge_size 2`, pixel bounds 65,536 to 16,777,216 (`processor/processor_config.json`), `smart_resize` leaves multiples of 32 inside those bounds unchanged (`transformers/models/qwen2_vl/image_processing_qwen2_vl.py:63-89`); count formula at `PK/encoders.py:523`.
- These vision tokens are part of `prompt_embeds`, i.e. text rows of the packed sequence (`PK/before_denoise.py:618, 632-638`). So each image reference costs about 2x its latent rows in the transformer.

| reference source | 768p canvas (2048 edge) | rows in sequence (latent + Qwen) | 480p canvas (1024 edge) | rows in sequence |
|---|---|---|---|---|
| 1344x768 still (7:4) | 3584x2048 | 7,168 + 7,168 = 14,336 | 1792x1024 | 1,792 + 1,792 = 3,584 |
| true 16:9 | 3648x2048 | 7,296 x 2 = 14,592 | 1824x1024 | 1,824 x 2 = 3,648 |
| 1:1 | 2048x2048 | 4,096 x 2 = 8,192 | 1024x1024 | 1,024 x 2 = 2,048 |
| 3:4 portrait | 2048x2720 | 5,440 x 2 = 10,880 | 1024x1376 | 1,376 x 2 = 2,752 |
| 4:1 (limit) | 8192x2048 | 16,384 x 2 = 32,768 | 4096x1024 | 4,096 x 2 = 8,192 |

Target video for comparison (`PK/modular_pipeline.py:176-208`): 124 frames -> 37 latent frames, 207 audio latents x 2 channels = 414 audio rows.
- 1344x768: 42 x 24 = 1,008 rows per latent frame -> 37,296 video rows.
- 832x480: 26 x 15 = 390 rows per latent frame -> 14,430 video rows.
- One 1344x768 still as a 768p reference = 7,168 latent rows = 19% of the whole 5 s target video, and 14,336 rows counting its Qwen tokens = 38%.

Total sequence at 1344x768 / 124 frames with N stills of 1344x768 as references, prompt about 500 tokens (ESTIMATE):

| N refs | rows | vs fl2va 5 s 768p (about 40.2k rows) |
|---|---|---|
| 1 | about 52.5k | 1.3x |
| 2 | about 66.9k | 1.7x |
| 3 | about 81.2k | 2.0x |
| 4 | about 95.6k | 2.4x |
| 6 | about 124k | 3.1x |
| 9 | about 167k | 4.2x |

- For scale: fl2va 15 s at 768p is about 111.6k rows. Four 16:9-ish references on a 5 s 768p shot cost about as much as a 15 s 768p shot.
- Attention is full self-attention over the packed sequence (`PK/before_denoise.py:183-185`), so step time grows faster than linearly in rows. Six transformer forwards per shot, no CFG (`PK/modular_pipeline.py:232-241`).
- At 832x480 with N such stills: 14,430 + 414 + 3,584N + prompt -> N=2 about 22.5k, N=9 about 47.6k rows.

Stated memory guidance:
- `docs/hardware.md`: all tests on H100 80 GB. Passed in default mode: image references at 480p and 768p, 5 s; image + video + audio references at 480p, 5 s. "Text or image references | 768p | 15 seconds | CPU offload". "Default 480p/5s sampling allocated approximately 66–69 GiB"; "Default 768p/15s exceeded H100 memory"; with CPU offload 768p/15s sampling was "approximately 29–32 GiB on GPU, with observed host memory near 94 GiB". "The text encoder and VAEs have separate memory requirements, and sampling allocation excludes those stages." Limits are "not a guarantee that every maximum-size combination fits GPU memory".
- `examples/README.md` (Diffusers): Ref2VA 832x480, 243 frames, 2 images + 1 video: 71.2 GiB peak, no encoder offload. Ref2VA 1344x768, 243 frames: 44.9 GiB peak WITH `--text-encoder-offload` and transformer block offload; "The 768p Ref2VA case exceeded H100 memory without `--text-encoder-offload`". "Plan for at least 256 GB of available host RAM per request" for the offloading examples.
- Sizes on disk (HF tree): `transformer_ref/` 66.28 GB (61.7 GiB), `text_encoder/` 66.71 GB (62.1 GiB), `vae/` 10.4 GB, `audio_vae/` 0.6 GB, adapter 2.77 GB.

ESTIMATES for the 96 GB GPU / 32 GB RAM machine (extrapolated from the two anchors above, not measured):
- Phase B: activations look like roughly 0.25 to 0.3 GiB per 1k rows (480p/5s: 66-69 GiB minus about 62-64 resident for about 15k rows; 768p/15s offloaded: 29-32 GiB for about 110k rows). With about 64.5 GiB resident (transformer_ref + adapter), 96 GB leaves room for about 100k rows: N=2 at 768p about 82-85 GiB, N=3 about 86-89 GiB, N=4 at or over the limit.
- Block-level CPU offload of the transformer is not an option with 32 GB RAM (it needs the 61.7 GiB partition in host memory), so the row budget is a hard ceiling on this machine.
- Phase A: `get_qwen3vl_prompt_embeds` asks for `output_hidden_states=True` (`PK/encoders.py:92-99`), so all 65 hidden states of the 64-layer, 5120-wide conditioner (`text_encoder/config.json`) are kept: about 0.62 GiB per 1k tokens on top of 62.1 GiB of weights. Two 1344x768 stills at 768p (about 14.8k tokens) about 9 GiB extra; four about 18 GiB; nine about 40 GiB (does not fit). This matches the official note that 768p ref2va overflowed 80 GB at the text-encoder stage.
- Cheapest levers, in order: fewer references; crop character references toward 1:1 (4,096 vs 7,168 latent rows at 768p); generate at the 480p tier (references cost a quarter).

### A6. Limits, validation errors, `image` + `references`

All in `PikaH3FlexRef2VASetupStep.__call__` (`PK/before_encoder.py:385-462`) unless noted:
- `height`/`width`: both or neither (386-387); multiples of 32 (389-392). Omitted -> 16:9 at the 768 tier = 768x1344 (440-443).
- `references`: required and non-empty (393-394); each a `PikaH3FlexReference` (395-401).
- Max 9 images, 3 videos, 3 audios (403-405; defaults at 155-163), max 12 total (406-409); audio-only is rejected (410-414).
- Video / standalone-audio references: each 2 to 15 s, and each kind sums to at most 15 s (417-437). A video reference must hold at least 22 frames after resampling (523-529).
- Reference image aspect within 1:4 and 4:1 (505-506).
- `num_frames`: `required=True` here (237-246), unlike fl2va where it defaults to 124. Duration `num_frames / 24` must be within 5 to 15 s, i.e. 120 to 360 (446-453), then snapped UP to `17n+5` with a warning (454-462): 120 -> 124, 360 -> 362.
- Missing required inputs raise `Required input '<name>' is missing` (`MP:605-606`).
- `prompt` must be one `str` (`PK/encoders.py:627-631`). No negative prompt, no guidance scale, no `num_inference_steps` (`PK/modular_pipeline.py:232-241`).
- `image` + `references` cannot be combined. CONFIRMED: every auto block tests `references` first and takes the ref2va branch (`PK/modular_blocks_pika_h3_flex.py:109-114, 165-170, 220-225, 598-603`), and no ref2va block declares `image`. With a `workflow="ref2va"` pipeline, `image` is not an input at all and is dropped with `Unexpected input ... will be ignored` (`MP:3024-3026`).
- Consequence: ref2va has no hard first-frame anchor. The ref2va layout has no keyframe anchors; an image reference sits in its own rotary slot before the generated rows (`PK/before_denoise.py:649-660`). "Open on the approved still" under ref2va is soft, prompt-driven conditioning: pass the still as a reference (e.g. first, so it is `<Picture 1>`) and say so in the prompt. A pixel-exact first frame needs fl2va, which takes no character-sheet references.

### A7. Device-placement gotchas between phases

- `text_token_tags` must stay on CPU. The layout builds `token_tags` and `text_indices` on CPU and does `token_tags[text_indices] = text_token_tags.to(torch.long)` (`PK/before_denoise.py:720-723`); results are moved to the device only afterwards (785-790). Keep it 1-D `long`.
- `prompt_embeds` must be on the transformer's device before Phase B. The denoiser passes it straight through (`PK/denoise.py:124-133`) and the transformer casts dtype only: `self.context_embedder(encoder_hidden_states.to(get_parameter_dtype(...)))` then `index_copy(1, text_indices, text_embeds)` with `text_indices` on the device (`models/transformers/transformer_minimax_h3.py:674-678`). Dtype needs no manual cast.
- `condition_latents` are float32 CPU tensors by construction (`encode_vae_condition` ends in `.cpu()`, `PK/encoders.py:136-138`); the layout reads only their shapes and the prepare step does `condition.to(device)` (`PK/before_denoise.py:978`). They are produced inside Phase B anyway.
- `audio_condition_latents` are CPU and moved with `.to(device)` (`PK/before_denoise.py:1130-1132`).
- ref2va reference latents are not rounded to bf16, whereas fl2va keyframes are (`PK/encoders.py:372-383` vs 736-746; manifest `fp32_conditioning_v1`). Only matters if you ever cache `condition_latents`.
- The timestep plan moves the index tensors back to CPU itself (`PK/before_denoise.py:1249-1251`); nothing to do.
- VAE reference encode at 3584x2048 runs tiled (256 px tiles, `use_tiling = True` by default: `models/autoencoders/autoencoder_kl_minimax_h3.py:619-626`). Official examples load `vae` and `audio_vae` in float32, the rest in bf16 (`examples/_common.py:67-71`).

---

## B. MiniMax Music 3 (`modular_pipelines\minimax_music3\`)

- Repo id: NOT named anywhere in the installed source (no repo string in `MM3/*` or the Music3 model files). Found by listing the MiniMaxAI org on the Hub: `MiniMaxAI/MiniMax-Music3` (sha `1b525ccb685ae809f33027c51c351eeb5833cf72`, not gated). Its `modular_model_index.json` declares `MiniMaxMusic3ModularPipeline` / `MiniMaxMusic3Blocks` with every component pointing at that repo, and its card and the diffusers doc page both use `ModularPipeline.from_pretrained("MiniMaxAI/MiniMax-Music3")`.
- Licence: "MiniMax-Music3 COMMUNITY LICENSE" (repo `LICENSE`; the card has no `license:` metadata). Commercial use is allowed with conditions: show "MiniMax-Music3" prominently in the UI of a commercial product or service; separate written authorisation above USD 20 million yearly revenue; Acceptable Use Policy in Exhibit A; safeguards if you offer generation to third parties. Not a non-commercial licence, but not a plain open licence either: flag for the later licence check.
- Size on disk: Diffusers-format components about 28.5 GB (`language_model/` 17.17 GB, `transformer/` 9.73 GB, `rvq_depth_decoder/` 1.29 GB, `vocoder/` 0.22 GB, `condition_encoder/` 0.10 GB, tokenizer 11 MB). The whole repo is about 67 GB because it also carries original-format weights (`qwen_7B/`, `flowmatching_vae.pth` 9.8 GB, `dav.pth`). UNVERIFIED that `load_components` fetches only the component subfolders.
- VRAM: "The full pipeline needs ~23 GB of VRAM in bfloat16" (diffusers doc page); card says the snippet "fits 24GB+ VRAM GPUs".
- Blocks (`MM3/modular_blocks_minimax_music3.py:164-169`): `semantic_generator` (tokenize + autoregressive), `denoise` (prepare_chunks + chunk denoise), `decode`. Components: `tokenizer`, `language_model` (`Qwen3ForCausalLM`), `rvq_depth_decoder`, `condition_encoder`, `transformer`, `scheduler` (`FlowMatchEulerDiscreteScheduler`), `guider` (`ClassifierFreeGuidance`), `vocoder` (lines 138-141).
- Inputs:
  - `prompt` (str, required, non-empty): the music description (`MM3/encoders.py:168-173, 201-204`).
  - `lyrics` (str, required, non-empty) (`MM3/encoders.py:174-182, 205-206`).
  - `audio_duration` (float, default 60.0): an upper bound; the model may stop earlier (`MM3/encoders.py:259-267`).
  - `generator` (seed).
  - `num_inference_steps` (default 30) (`MM3/denoise.py:147-148, 195-196`).
  - `output_type` `"np"` (default) or `"pt"` (`MM3/decoders.py:57, 72-73`).
  - No guidance argument: flow-matching CFG is the `guider` component, default `guidance_scale` 1.7 (`MM3/denoise.py:183-188`, `ComponentSpec("guider", ClassifierFreeGuidance, config=FrozenDict({"guidance_scale": 1.7}))`); change it with `pipe.update_components(guider=ClassifierFreeGuidance(guidance_scale=...))` (doc page). The autoregressive stage is fixed at CFG 1.5, top-k 50 (`MM3/encoders.py:45-48`).
- Output: `audios`, shape `(batch, channels, samples)`, stereo, values in [-1, 1] (`MM3/decoders.py:63-67, 91-94`).
- Sample rate: 44,100 Hz in diffusers (`MM3/modular_pipeline.py:30-35`; `vocoder/config.json` `sampling_rate: 44100`). DISCREPANCY: the model card says 32 kHz; the doc page explains "The pipeline returns the vocoder's native 44.1 kHz stereo output. The reference server additionally resamples to 32 kHz". Always write with `pipe.sampling_rate`.
- Maximum duration: `_MAX_AUDIO_FRAMES = 9_000` at 25 frames/s = 360 s (`MM3/encoders.py:43, 297`; `MM3/modular_pipeline.py:37-44`). The card markets "up to five minutes". Prompt cap 5,000 tokens (`MM3/encoders.py:42, 220-223`). The autoregressive stage "dominates the runtime" (doc page).
- Lyrics handling (`MM3/encoders.py:80-91`): `[start]\n` is prepended, tags are lower-cased, and text on the same line as a leading tag is dropped, so tags go on their own lines.
- INSTRUMENTAL: no dedicated switch, and empty lyrics are rejected (`ValueError: lyrics must be a non-empty string`, `MM3/encoders.py:205-206`). What the sources support:
  - `[instrumental]` is a documented structure tag, alongside `[intro]`, `[solo]`, `[outro]` (card; doc page Tips).
  - Vocals are driven by the description: "describe the vocal gender and timbre explicitly ... or the model may drift instrumental" (doc page Tips).
  - The official caption-rewriter skill: "For instrumental music, state that the piece is instrumental and identify the instrument or texture carrying the lead melodic role."
  - So: pass tag-only lyrics such as `"[intro]\n[instrumental]\n[outro]"` and say "Instrumental, no vocals; lead melody carried by ..." in `prompt`. UNVERIFIED how reliably this yields zero singing; no source states a guarantee, and no official fully-instrumental example exists in what I read.
- Minimal call (from the card and doc page; not run):
```py
pipe = ModularPipeline.from_pretrained("MiniMaxAI/MiniMax-Music3")
pipe.load_components(dtype=torch.bfloat16)
pipe.to("cuda")
audio = pipe(prompt=description, lyrics="[intro]\n[instrumental]\n[outro]", audio_duration=60.0,
             generator=torch.Generator("cuda").manual_seed(7), output="audios")[0]   # (2, samples), np
sf.write("music.wav", audio.T, pipe.sampling_rate)                                   # 44100
```
- The card states "Inference requires CUDA".

---

## C. Other candidates in installed diffusers (grep only, not explored in depth)

Searched class and file names for Upscal / SuperRes / SR / Upsampl / SeedVR / FlashVSR / Interpol / RIFE / Refiner. No SeedVR, FlashVSR, RIFE or FILM classes exist in this install.

(1) Video super-resolution / upscaling
- `Kandinsky6SRPipeline`, `pipelines\kandinsky6\pipeline_kandinsky6_sr.py:143`. The only dedicated video super-resolution pipeline found. Repo in its example: `kandinskylab/Kandinsky-6.0-VSR-distilled2steps-5s-Diffusers` (line 53). Takes `video=` (PIL list / np / tensor), `resolution_scale` in {2, 2.25, 4} (lines 196-197), tiled, 2 steps in the example. 1344x768 x 2 = 2688x1536; x 2.25 = 3024x1728. Input must have `1 + 4k` frames (lines 208-210): a 124-frame Pika clip has to be trimmed to 121 or padded to 125. Licence and VRAM not checked.
- `LTX2LatentUpsamplePipeline`, `pipelines\ltx2\pipeline_ltx2_latent_upsample.py`. Example: `LTX2LatentUpsamplerModel.from_pretrained("Lightricks/LTX-2", subfolder="latent_upsampler")` with the LTX-2 VAE (lines 64-66). Accepts `video=` or `latents=`. It upsamples in LTX-2 latent space, so foreign video is round-tripped through the LTX-2 VAE; it is designed as a stage inside LTX-2 generation.
- `LTXLatentUpsamplePipeline`, `pipelines\ltx\pipeline_ltx_latent_upsample.py:44`, model `LTXLatentUpsamplerModel` (`pipelines\ltx\modeling_latent_upsampler.py`). No repo id in its docstring (the neighbouring condition pipeline names `Lightricks/LTX-Video-0.9.5`). Same latent-space caveat.
- `SanaWMLTX2Refiner`, `pipelines\sana_wm\refiner.py` (+ `models\transformers\transformer_sana_wm_refiner.py`): a refiner tied to the Sana-WM pipeline; not checked as a standalone upscaler.
- Image-only, per-frame use would flicker: `StableDiffusionUpscalePipeline`, `StableDiffusionLatentUpscalePipeline` (`pipelines\stable_diffusion\`), `LDMSuperResolutionPipeline`, `IFSuperResolutionPipeline` family, `HunyuanImageRefinerPipeline` (`pipelines\hunyuan_image\pipeline_hunyuanimage_refiner.py`).
- Not in diffusers: Pika's own 1080p/2K/4K "draft to video" is a hosted API only (model card, "Pika API extensions").

(2) Frame interpolation
- No dedicated frame-interpolation pipeline or model in this install.
- `LTX2DFRTemporalRefinePipeline`, `pipelines\ltx2\pipeline_ltx2_dfr_temporal_refine.py:151`: "One temporal DFR refine round: interpolate the canvas x2 in time ...". It consumes latents and keyframe positions from a prior `LTX2DFRPipeline` pass (`Lightricks/LTX-2.5-Diffusers`, line 106) and its example loads the temporal upsampler from a placeholder path (`"path/to/converted/temporal_latent_upsampler"`, line 108). Part of the LTX-2.5 workflow, not a general interpolator for foreign video.
- Generative in-betweening is possible with first+last-frame workflows (Pika `fl2va` with `image` + `last_image`), but that is generation, not interpolation of an existing clip.

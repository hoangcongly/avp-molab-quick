# avp-molab-quick

Tools for making narrated films from AI-generated pictures and clips. Research and testing stage: nothing here
has been run end to end on a hosted GPU yet, so expect rough edges.

## What is in here

| File | What it is |
|---|---|
| `molab_quick_A.py` | A single self-contained [marimo](https://marimo.io) notebook that builds a short (~80 s) narrated test video: text-to-speech narration, still pictures with slow camera motion, burned-in subtitles, an MP4 to download. |
| `molab_clips_A.py` | The full pipeline notebook: narration, start frames, moving clips with sound, music, mix, a 1080p master with subtitles and checks. Run by hand, cell by cell, in an interactive marimo session with a GPU. |
| `studio.py` + `frontend/` | A small studio that runs only on your own machine (`127.0.0.1`): one folder per film, the script and settings, light edits with ffmpeg and Pillow, and the export of one notebook file per film. |
| `tests/` | Checks that run without a GPU and without any model. |
| `research/` | Notes behind the choices made. |
| `HUONG_DAN_NGUOI_LAM.md` | The operator's guide (Vietnamese): install, the work loop, what runs where, limits. Start here. |
| `mo_xuong_phim.bat` | Double-click launcher for the studio on Windows. |

## How the pieces fit

1. Edit the film in the studio on your machine and queue the heavy work.
2. Export one source file, `<CODE>_molab_sNNN.py`: the pipeline notebook with the film packed inside it.
3. Open that file in an interactive marimo session with a GPU and press the run buttons yourself. The studio sends
   nothing to that session and reads no commands from it.
4. Results come back as `.zip` packages (a synced folder, or a download) and the studio files them under the film.
5. Before the next GPU session, write a library pack in the studio; step 0e of the notebook brings back what earlier
   sessions made, so a new session makes only what is new.

## Quick start (Windows)

```
git clone https://github.com/hoangcongly/avp-molab-quick
cd avp-molab-quick
python -m venv .venv
.venv\Scripts\pip install pillow imageio-ffmpeg
mo_xuong_phim.bat
```

Then follow `HUONG_DAN_NGUOI_LAM.md`.

## Tests

```
.venv\Scripts\pip install marimo numpy soundfile
.venv\Scripts\python tests\studio_test.py
```

`studio_test.py` needs only the packages above. The other tests load the notebook's cells and also need `torch`,
`opencv-python` and the notebook's own imports; none of them downloads or runs a model.

## Status and limits

- Not yet run on a hosted GPU. Every run-time figure in the studio is an estimate until the first result package
  arrives; measured figures then replace the estimates.
- The narration script of the built-in film is an AI-written draft that has not been fact-checked. Output is a
  quality test, not something to publish.
- Models: `hexgrad/Kokoro-82M`, `Tongyi-MAI/Z-Image-Turbo` (Apache-2.0) and others named in the notebook. Some of
  the video models have licences that allow testing only; the notebook's checks flag them. Review licences before
  any monetised upload.
- Fonts: Source Serif/Sans Pro (SIL OFL 1.1).

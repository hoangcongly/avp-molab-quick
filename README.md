# avp-molab-quick

A single self-contained [marimo](https://marimo.io) notebook, `molab_quick_A.py`, that builds a short (~80 s)
narrated test video from AI-generated illustrations: text-to-speech narration, still images with slow camera
motion, burned-in subtitles, and an MP4 to download.

- Meant to be run by hand, cell by cell, in an interactive marimo session with a GPU.
- Models used: `hexgrad/Kokoro-82M` and `Tongyi-MAI/Z-Image-Turbo` (both Apache-2.0). Fonts: Source Serif/Sans Pro (SIL OFL 1.1).
- The narration script is an AI-written draft that has not been fact-checked. The output is a quality test, not something to publish.
- Status: not yet run end to end on a hosted GPU; expect rough edges.

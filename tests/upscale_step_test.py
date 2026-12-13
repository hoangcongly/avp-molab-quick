"""Step 7a of the notebook (model upscaling of the clips) WITHOUT the model.

The Kandinsky 6 VSR pipeline needs a large GPU and 17 GB of weights, so it is not run here. A stand-in with the
same call signature takes its place (it just enlarges the frames), and the GPU of this machine is hidden from
torch. What this checks is everything around the model, which is the part written for this project:
frames are padded to a count of the form 4k+1 and cut back afterwards, the call uses 2 steps and a scale the
pipeline accepts, the result is exactly 1920x1080 with the frame count the shot needs, a finished clip is not
done twice, the time limit stops the loop, and a model that cannot run stops the step with its reason instead of
breaking the render.
It does NOT tell whether the real model fits in memory, how long it takes, or what it does to painted pictures.

Run:  .venv/Scripts/python.exe tests/upscale_step_test.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"      # nothing of this test runs on the GPU of this machine
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
M = "# ---------------------------------------------------------------- "


class FakePipe:
    """Same call as Kandinsky6SRPipeline: video (list of PIL frames) -> .frames of shape (1, F, C, H, W) in 0..1."""

    def __init__(self, fail=False):
        self.calls, self.fail = [], fail

    def __call__(self, video, resolution_scale, num_inference_steps, output_type, generator):
        import numpy as np
        import torch
        import torch.nn.functional as F
        self.calls.append({"frames": len(video), "scale": resolution_scale, "steps": num_inference_steps, "out": output_type,
                           "size": video[0].size})
        if self.fail:
            raise RuntimeError("torch.compile is not available in this environment")
        x = torch.from_numpy(np.stack([np.asarray(f) for f in video])).permute(0, 3, 1, 2).float() / 255
        w, h = video[0].size
        x = F.interpolate(x, size=(int(h * resolution_scale), int(w * resolution_scale)), mode="bilinear")
        return types.SimpleNamespace(frames=x[None])


def main():
    import cv2
    import library_restore_test as L

    with tempfile.TemporaryDirectory(prefix="avp_upscale_") as td:
        tmp = Path(td)
        env, run = L.session(L.load_cells(), tmp / "work", tmp / "sync")
        import torch
        assert not torch.cuda.is_available(), "the GPU must stay hidden for this test"
        env["shots"] = []                      # the video cell only reads the shot list when a clip is made
        for needle in ("model store, downloads, ffmpeg", "video functions", "7a functions: model upscaling of the clips"):
            run(M + needle)
        assert env["MODELS"]["k6sr"][0].startswith("kandinskylab/") and len(env["MODELS"]["k6sr"][1]) == 40

        def clip(name, frames):
            f = tmp / name
            subprocess.run([env["FFMPEG"], "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=s=160x96:r=24:d={frames / 24:.4f}",
                            "-frames:v", str(frames), "-pix_fmt", "yuv420p", str(f)], check=True)
            return f

        pipe = FakePipe()
        env["STORE"]["sr"] = pipe
        unit = {"id": "L01", "need": 10, "seed": 5}
        src = clip("L01_p0_12f_abcd.mp4", 12)
        files, ok = env["sr_parts"](unit, [src])
        assert not ok
        done, note = env["upscale_units"]([(unit, [src])])
        call = pipe.calls[0]
        assert (done, note) == (1, "") and call == {"frames": 13, "scale": 2.25, "steps": 2, "out": "pt", "size": (160, 96)}, (done, note, call)
        files, ok = env["sr_parts"](unit, [src])
        cap = cv2.VideoCapture(str(files[0]))
        n, shape = 0, None
        while True:
            got, frame = cap.read()
            if not got:
                break
            n, shape = n + 1, frame.shape
        cap.release()
        assert ok and n == 10 and shape == (1080, 1920, 3), (ok, n, shape)
        done, note = env["upscale_units"]([(unit, [src])])
        assert done == 1 and len(pipe.calls) == 1, "a finished clip must not be upscaled again"
        print(f"1. 10 of 12 frames asked: padded to {call['frames']} (4k+1), 2 steps, scale {call['scale']}, result {n} frames "
              f"{shape[1]}x{shape[0]}, kept on disk and not done twice")

        other = {"id": "L02", "need": 9, "seed": 1}
        src2 = clip("L02_p0_9f_abcd.mp4", 9)
        done, note = env["upscale_units"]([(other, [src2])], deadline=time.time() - 1)
        assert done == 0 and "Hết thời gian" in note and len(pipe.calls) == 1, (done, note)
        env["STORE"]["sr"] = FakePipe(fail=True)
        done, note = env["upscale_units"]([(other, [src2])])
        assert done == 0 and note.startswith("**Model tăng nét không chạy được") and "torch.compile" in note, note
        assert "sr" not in env["STORE"] and not env["sr_parts"](other, [src2])[1]
        print("2. the time limit stops the loop; a model that cannot run stops the step with its reason and frees the slot")
    print("UPSCALE STEP TEST PASSED (the model itself was not run)")


if __name__ == "__main__":
    main()

"""The single source file, there and back: frontend -> studio.make_source -> the notebook's own cells read it.

No GPU, no network. Checks that a source file written for a film:
  * is a valid marimo notebook with the same cells as the pipeline notebook;
  * carries the film: its script edits, settings, queue, the approved start frame, the take counters;
  * is read by cells 0a / settings / script / helpers / 0b exactly as a bundle dropped into 0b would be;
  * and that a film other than the built-in one gets its own title, style, voice, file names and test shots.

Run:  .venv/Scripts/python.exe tests/source_roundtrip_test.py
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))


class FakeWidget:
    def __init__(self, value):
        self.value = value


def run_cells(nb_path: Path, work: Path):
    """Run the first cells of a notebook file the way marimo would, and return everything they define."""
    import marimo as mo
    import marimo._ast.load as ml

    os.environ["AVP_FULL_WORK"] = str(work)
    cells = list(ml.load_app(str(nb_path))._cell_manager.cell_data())
    env = {"mo": mo, "frontend_file": FakeWidget([]), "clear_fe_btn": FakeWidget(False), "fe_run_btn": FakeWidget(False),
           "drive_btn": FakeWidget(False), "ship_btn": FakeWidget(False)}
    if "resource" not in sys.modules:
        sys.modules["resource"] = types.SimpleNamespace(RUSAGE_SELF=0, getrusage=lambda _: types.SimpleNamespace(ru_maxrss=0))
    for needle in ("0a. the film packed into this file", "---- settings", "---- the script (v2)", "---- helpers",
                   "0b. load & apply frontend bundle", "the same lines in Vietnamese", "all buttons and inputs"):
        cell = next(cd.cell for cd in cells if needle in cd.code)
        _out, defs = cell.run(**{k: env[k] for k in cell.refs if k in env})
        env.update(defs)
    return env, len(cells)


def main():
    from PIL import Image
    import frontend_molab_sync_test as S

    with tempfile.TemporaryDirectory(prefix="avp_roundtrip_") as td:
        tmp = Path(td)
        os.environ["AVP_FILMS"] = str(tmp / "films")
        os.environ["AVP_STUDIO_CONFIG"] = str(tmp / "cfg.json")
        studio = importlib.import_module("studio")

        # ---- 1. the built-in film with edits and a queue, exactly as the frontend exports it
        bundle = S.run_node_export(tmp / "bundle.json")
        bundle["testPlan"]["redo"] = {"clips": {"L08": 2}, "stills": {"L45": 1}}
        fd = studio.ensure_film("A001", "Sơn Tinh – Thủy Tinh")
        still = fd / "local" / "stills" / "L08_demo.png"
        Image.new("RGB", (320, 180), (200, 90, 40)).save(still)
        res = studio.make_source("A001", {"bundle": bundle, "attach": [{"kind": "still", "id": "L08", "src": "local/stills/L08_demo.png"}]})
        env, n = run_cells(Path(res["path"]), tmp / "work1")
        cfg, film = env["FRONTEND_CFG"], env["FILM"]
        assert cfg["active"] is True and film["packaged"] and film["source_id"] == res["id"] and film["is_base"], film
        assert env["LINES"][0]["text"] == bundle["lines"][0]["text"] and len(env["LINES"]) == len(bundle["lines"])
        assert env["voice_pick"].value == "voxcpm" and env["scene_pick"].value == "scene", "settings did not arrive"
        assert "L08" in env["redo_in"].value and "L45" in env["redo_in"].value, env["redo_in"].value
        up = Path(env["UPLOAD"]) if "UPLOAD" in env else None
        work = Path(env["WORK"])
        got = list(work.rglob("L08.png")) + list(work.parent.rglob("stills_upload/L08.png"))
        assert got and Image.open(got[0]).size == (320, 180), "the approved start frame did not land in stills_upload"
        assert film["attached_stills"] == ["L08"], film["attached_stills"]
        print(f"1. A001: source {res['name']} ({res['size'] // 1024} KB, {n} cells) read back: {len(env['LINES'])} lines, "
              f"settings, queue, start frame {got[0].parent.name}/{got[0].name}")

        # ---- 2. another film: nothing of A001 may leak into it
        b2 = json.loads(json.dumps(bundle))
        b2["project"].update(code="P002", id="p002", title="Thánh Gióng", titleEn="Saint Giong", subtitle="The Boy Who Rode Iron",
                             sections=[{"id": 1, "name": "Mở đầu", "en": "Opening"}],
                             characters=[{"id": "giong", "name": "Gióng", "role": "hero", "prompt": "a giant young man in iron armour"}],
                             production={"title": "Saint Giong", "subtitle": "The Boy Who Rode Iron", "style": "Woodblock print, red and black.",
                                         "voice": "am_adam", "voiceLang": "a", "lexicon": [["Gióng", "Zom"]],
                                         "sources": ["Lĩnh Nam chích quái"], "testIds": ["L01"], "tags": "giong",
                                         "titleCandidates": ["The Boy Who Rode Iron"], "loglineEn": "A child becomes a giant.",
                                         "scoreStyle": "War drums.", "scoreBrief": {"1": "Low drums."}})
        b2["lines"] = [{"sec": 1, "text": "A child who never spoke asked for an iron horse.", "voice": "even", "pause": 0.6, "int": 3,
                        "sfx": [], "shots": [{"phrase": None, "picture": "a small boy beside a huge iron horse", "motion": "he looks up"}]},
                       {"sec": 1, "text": "Then he grew.", "voice": "punch", "pause": 0.8, "int": 5, "sfx": [],
                        "shots": [{"phrase": None, "picture": "a giant young man in iron armour rising over a village", "motion": "he stands"}]}]
        b2["shotNotes"], b2["jobs"] = {}, []
        b2["testPlan"] = {"wantNarration": True, "wantAllStills": False, "stillIds": ["L01"], "sheetIds": [], "wantAllClips": False,
                          "clipIds": ["L01"], "directorIds": [], "wantMix": False, "wantRender": False, "redo": {}}
        studio.ensure_film("P002", "Thánh Gióng")
        res2 = studio.make_source("P002", {"bundle": b2, "attach": []})
        env2, _ = run_cells(Path(res2["path"]), tmp / "work2")
        f2 = env2["FILM"]
        assert f2["code"] == "P002" and not f2["is_base"] and f2["stem"].startswith("P002_"), f2
        assert env2["TITLE"] == "Saint Giong" and env2["SUBTITLE"] == "The Boy Who Rode Iron", (env2["TITLE"], env2["SUBTITLE"])
        assert env2["STYLE"].startswith("Woodblock print") and env2["VOICE"] == "am_adam" and env2["VOICE_LANG"] == "a"
        assert [list(x) for x in env2["LEXICON"]] == [["Gióng", "Zom"]] and len(env2["LINES"]) == 2
        assert f2["test_ids"] == ["L01"] and f2["score_style"] == "War drums." and f2["tags"] == "giong", f2
        assert len(env2["LINES_VI"]) == 2 and "Sơn Tinh" not in json.dumps(f2, ensure_ascii=False), "A001 leaked into P002"
        assert not list((tmp / "work2").parent.rglob("work2/**/L08.png")), "a start frame of A001 leaked into P002"
        print(f"2. P002: own title {env2['TITLE']!r}, style, voice {env2['VOICE']}, lexicon, {len(env2['LINES'])} lines, "
              f"files named {f2['stem']}*; nothing of A001 in it")
    print("SOURCE ROUND TRIP PASSED")


if __name__ == "__main__":
    main()

// core.js - state, persistence, the shot planner (a port of plan_shots / plan_scenes in molab_clips_A.py)
// and the backend adapter. No build step and no dependencies: plain scripts, opened from disk.
(function (A) {
  "use strict";
  const KEY = "avp.studio.v1";
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { return {}; } };
  const saved = load();

  // categorical colours for the parts of a film: fixed order, checked for colour-blind separation on the
  // dark surface (worst adjacent pair 10.1). Parts are always named beside the colour, never colour alone.
  A.SECTION_COLORS = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"];
  A.VOICES = {
    low: { name: "Trầm", hint: "chậm, trầm, nặng từng chữ", speed: 0.88 },
    even: { name: "Đều", hint: "kể điềm tĩnh, ấm", speed: 0.95 },
    lift: { name: "Dâng", hint: "dồn dập, nhịp nhanh dần", speed: 1.02 },
    punch: { name: "Nhấn", hint: "ngắn, dứt, có khoảng lặng trước", speed: 0.92 },
    staccato: { name: "Ngắt", hint: "từng mục tách bạch", speed: 0.90 },
  };
  A.SFX = {
    thunder_close: "Sấm gần", thunder_distant: "Sấm xa", thunder_rain: "Sấm trong mưa", rain_burst: "Mưa rào",
    wind_rain: "Gió mưa", flood_surge: "Lũ tràn", water_recede: "Nước rút", bronze_drum: "Trống đồng",
    drums_distant: "Trống xa", rumble: "Đất chuyển", swell_title: "Dâng nhạc (tựa)", swell_short: "Dâng ngắn",
    swell_low: "Dâng trầm",
  };
  // Engines the pipeline knows today. `lic`: "open" = allows commercial use, "limited" = testing only.
  A.ENGINES = {
    voice: { label: "Giọng kể", options: [
      { id: "kokoro", name: "Kokoro bm_george", note: "Ổn định, đã chạy trên molab", lic: "open", licName: "Apache-2.0" },
      { id: "voxcpm", name: "VoxCPM2 (giọng thiết kế)", note: "Diễn cảm theo từng câu, 48 kHz. Chưa chạy thử", lic: "open", licName: "Apache-2.0" } ] },
    still: { label: "Tranh khởi đầu", options: [
      { id: "zimage", name: "Z-Image-Turbo", note: "1536×864, 9 bước, khoảng 3,4 giây một tranh", lic: "open", licName: "Apache-2.0" } ] },
    video: { label: "Hình chuyển động + tiếng cảnh", options: [
      { id: "pika768", name: "Pika H3 Flex, 768p", note: "6 bước, hình kèm tiếng khớp hình. Chưa chạy thử", lic: "limited", licName: "MiniMax H3 Community" },
      { id: "pika480", name: "Pika H3 Flex, nháp 480p", note: "Xem nhanh chuyển động và kịch bản", lic: "limited", licName: "MiniMax H3 Community" },
      { id: "pikaref480", name: "Pika H3 Flex + bảng nhân vật, 480p", note: "Ảnh tham chiếu giữ mặt và trang phục, tới 2 nhân vật. Chưa chạy thử", lic: "limited", licName: "MiniMax H3 Community" },
      { id: "pikaref768", name: "Pika H3 Flex + bảng nhân vật, 768p", note: "Giữ 1 nhân vật, sát giới hạn VRAM. Chưa chạy thử", lic: "limited", licName: "MiniMax H3 Community" },
      { id: "h3base", name: "MiniMax-H3 gốc, 768p", note: "50 bước, chậm, cho cảnh quan trọng", lic: "limited", licName: "MiniMax H3 Community" },
      { id: "wan5b", name: "Wan2.2 TI2V 5B", note: "Đường cũ, chỉ có hình, không có tiếng", lic: "open", licName: "Apache-2.0" } ] },
    staging: { label: "Cách dựng", options: [
      { id: "shot", name: "Từng cảnh một clip", note: "Mỗi cảnh bắt đầu từ tranh đã duyệt", lic: "", licName: "" },
      { id: "scene", name: "Phân đoạn liền mạch", note: "Gộp 2–5 cảnh thành một clip: tới 14 giây ở 480p, 8,5 giây ở 768p", lic: "", licName: "" } ] },
    director: { label: "Đạo diễn AI", options: [
      { id: "on", name: "Qwen3-VL-32B viết kịch bản từng clip", note: "Nhìn tranh, viết hành động theo giây, góc máy, tiếng", lic: "", licName: "" },
      { id: "off", name: "Tắt: dùng thẳng kịch bản gốc", note: "", lic: "", licName: "" } ] },
    music: { label: "Nhạc nền", options: [
      { id: "music3", name: "MiniMax Music 3", note: "Soạn nhạc không lời riêng cho từng phần. Chưa chạy thử; phải nghe lại xem có lẫn giọng hát", lic: "cond", licName: "Music3 Community" },
      { id: "synth", name: "Tổng hợp bằng code", note: "Đơn giản, không dính bản quyền", lic: "open", licName: "Tự làm" },
      { id: "upload", name: "File nhạc của bạn", note: "Một file cho cả phim hoặc mỗi phần một file", lic: "", licName: "" },
 ] },
    finish: { label: "Hoàn thiện hình", options: [
      { id: "bicubic", name: "Phóng 768p lên 1080p + làm nét nhẹ", note: "Đang dùng", lic: "open", licName: "Tự làm" },
      { id: "sr", name: "Kandinsky 6 VSR 2.0 (model tăng nét)", note: "Vẽ lại chi tiết ở 1080p cho từng clip. Tải thêm 17 GB, chậm, có thể thêm chi tiết lạ vào tranh vẽ. Chưa chạy thử", lic: "open", licName: "MIT" } ] },
  };
  A.DEFAULT_SETTINGS = { voice: "kokoro", still: "zimage", video: "pika768", staging: "shot", director: "on",
    music: "music3", finish: "bicubic" };

  A.state = {
    view: saved.view || "library", projectId: saved.projectId || "a001",
    custom: saved.custom || {},            // projects made in the browser
    overrides: saved.overrides || {},      // projectId -> { lines: {i: {...}}, shots: {id: {...}}, title... }
    settings: saved.settings || {},        // projectId -> engine choices
    jobs: saved.jobs || [],                // queued work, waiting for a render machine
    edits: saved.edits || {},              // projectId -> { clips: {id: recipe}, stills: {id: recipe}, mix: recipe }
    picks: saved.picks || {},              // projectId -> { clips: {id: src}, stills: {id: src} }: the take in use
    stamp: saved.stamp || {},              // projectId -> when its content last changed (ms)
    sub: saved.sub || {},                  // view -> the tab open inside it
    sel: null, t: 0, playing: false, zoom: saved.zoom || 10, filterSec: 0, query: "",
  };
  A.save = function () {
    const s = A.state;
    localStorage.setItem(KEY, JSON.stringify({ view: s.view, projectId: s.projectId, custom: s.custom,
      overrides: s.overrides, settings: s.settings, jobs: s.jobs, zoom: s.zoom, edits: s.edits, picks: s.picks,
      stamp: s.stamp, sub: s.sub }));
    if (A.afterSave) A.afterSave();
  };

  // ---- projects
  A.projectIds = () => Object.keys(A.builtin).concat(Object.keys(A.state.custom));
  A.rawProject = (id) => A.builtin[id] || A.state.custom[id];
  A.isBuiltin = (id) => !!A.builtin[id];
  A.project = function (id) {
    id = id || A.state.projectId;
    const raw = A.rawProject(id);
    if (!raw) return null;
    const ov = A.state.overrides[id] || {};
    const p = Object.assign({}, raw, ov.meta || {});
    p.lines = raw.lines.map((ln, i) => Object.assign({}, ln, (ov.lines || {})[i] || {}));
    p.settings = Object.assign({}, A.DEFAULT_SETTINGS, A.state.settings[id] || {});
    p.shotNotes = ov.shots || {};
    p.edits = A.state.edits[id] || {};
    p.timing = ov.timing && ov.timing.lines.length === p.lines.length ? ov.timing : null;
    return A.plan(p);
  };
  A.editLine = function (i, patch) {
    const id = A.state.projectId;
    if (A.isBuiltin(id)) {
      const ov = (A.state.overrides[id] = A.state.overrides[id] || {});
      ov.lines = ov.lines || {};
      ov.lines[i] = Object.assign({}, ov.lines[i] || {}, patch);
    } else Object.assign(A.state.custom[id].lines[i], patch);
    A.save();
  };
  A.editShot = function (shotId, patch) {
    const id = A.state.projectId;
    const ov = (A.state.overrides[id] = A.state.overrides[id] || {});
    ov.shots = ov.shots || {};
    ov.shots[shotId] = Object.assign({}, ov.shots[shotId] || {}, patch);
    A.save();
  };
  A.setSetting = function (key, val) {
    const id = A.state.projectId;
    A.state.settings[id] = Object.assign({}, A.state.settings[id] || {}, { [key]: val });
    A.save();
  };
  A.resetOverrides = function () {
    const ov = A.state.overrides[A.state.projectId] || {};
    A.state.overrides[A.state.projectId] = { shots: ov.shots, timing: ov.timing };   // keep reviews and real timings
    A.save();
  };
  // Real line timings from the notebook's narration.json ({timeline: [{line, start, end}], total_s}).
  A.setTiming = function (narr) {
    const id = A.state.projectId, raw = A.rawProject(id);
    if (narr && (!Array.isArray(narr.timeline) || narr.timeline.length !== raw.lines.length || !(narr.total_s > 0))) {
      return "File này có " + ((narr.timeline || []).length) + " câu, kịch bản đang mở có " + raw.lines.length + " câu.";
    }
    const ov = (A.state.overrides[id] = A.state.overrides[id] || {});
    if (narr) ov.timing = { lines: narr.timeline.map((x) => [+x.start, +x.end]), total: +narr.total_s, voice: narr.voice || "" };
    else delete ov.timing;
    A.save();
    return "";
  };
  A.newProject = function (title, logline, more) {
    const id = "p" + Date.now().toString(36), used = new Set(A.projectIds().map((k) => A.rawProject(k).code));
    let n = Object.keys(A.state.custom).length + 2, code;
    do { code = "P" + String(n++).padStart(3, "0"); } while (used.has(code));
    A.state.custom[id] = Object.assign({ id, code,
      title: title || "Phim chưa đặt tên", titleEn: "", subtitle: "", logline: logline || "",
      language: "", format: "16:9, 24 khung/giây", titleAfterLine: 0,
      sections: [{ id: 1, name: "Hồi 1", en: "" }], style: { look: "", prompt: "", avoid: "", palette: [] },
      characters: [], props: [], lines: [], production: {} }, more || {});
    A.state.projectId = id; A.save();
    return id;
  };
  A.deleteProject = function (id) {
    delete A.state.custom[id]; delete A.state.overrides[id]; delete A.state.settings[id];
    delete A.state.edits[id]; delete A.state.picks[id];
    A.state.jobs = A.state.jobs.filter((j) => j.project !== id);
    if (A.state.projectId === id) A.state.projectId = A.projectIds().filter((k) => k !== id)[0];
    A.save();
  };
  A.addLine = function (sec, text) {
    const p = A.state.custom[A.state.projectId];
    if (!p) return;
    p.lines.push({ sec, text, voice: "even", pause: 0.6, int: 3, sfx: [], shots: [{ phrase: null, picture: "", motion: "" }] });
    A.save();
  };
  A.addSection = function (name) {
    const p = A.state.custom[A.state.projectId];
    if (!p) return;
    p.sections.push({ id: p.sections.length + 1, name: name || "Hồi " + (p.sections.length + 1), en: "" });
    A.save();
  };

  // ---- planner. Until a narration track exists, line lengths are estimated from the text
  // (14.5 characters per second at speed 1), exactly like the notebook's planner test.
  const FPS = 24, LEAD = 2.6, TAIL = 3.2, PUNCH_PRE = 0.25, XFADE = 0.4, CPS = 14.5;
  A.plan = function (p) {
    let t = LEAD;
    let tl = [];
    p.lines.forEach((ln, i) => {
      if (ln.voice === "punch" && i) t += PUNCH_PRE;
      const d = Math.max(0.6, ln.text.length / CPS / ((A.VOICES[ln.voice] || A.VOICES.even).speed));
      tl.push({ i, start: t, end: t + d });
      t += d + (i === p.lines.length - 1 ? TAIL : +ln.pause || 0);
    });
    if (p.timing) {                       // measured timings replace the estimate (text edits made here are not in them)
      tl = p.timing.lines.map(([a, b], i) => ({ i, start: a, end: b }));
      t = p.timing.total;
    }
    p.timeline = tl;
    p.measured = !!p.timing;
    p.total = p.lines.length ? t : 0;
    const shots = [];
    p.lines.forEach((ln, i) => {
      if (!ln.shots || !ln.shots.length) return;
      const seg = tl[i], prevEnd = i ? tl[i - 1].end : 0, many = ln.shots.length > 1;
      ln.shots.forEach((sh, k) => {
        let st;
        if (i === 0 && k === 0) st = 0;
        else if (k === 0) st = seg.start - Math.min(0.25, (seg.start - prevEnd) / 2);
        else {
          const idx = Math.max(0, ln.text.indexOf(sh.phrase || ""));
          st = seg.start + (seg.end - seg.start) * idx / Math.max(1, ln.text.length);
        }
        // a dissolve only where a section opens on a new time or place (the notebook's DISSOLVE); cuts elsewhere
        const turn = i > 0 && p.lines[i - 1].sec !== ln.sec && k === 0 && (!p.dissolveInto || p.dissolveInto.includes(ln.sec));
        const id = "L" + String(i + 1).padStart(2, "0") + (many ? "abcdef"[k] : "");
        shots.push({ id, line: i, sec: ln.sec, start: st, picture: sh.picture, motion: sh.motion, int: ln.int,
          xfade: turn ? XFADE * 1.5 : 0, title: i + 1 === p.titleAfterLine,
          stillId: sh.picture && sh.picture[0] === "@" ? sh.picture.slice(1) : id });
      });
    });
    shots.forEach((s, n) => {
      s.end = n + 1 < shots.length ? shots[n + 1].start : p.total;
      s.frames = Math.round(s.end * FPS) - Math.round(s.start * FPS);
      s.dur = s.end - s.start;
    });
    p.shots = shots;
    p.shotById = Object.fromEntries(shots.map((s) => [s.id, s]));
    // sequences (plan_scenes): consecutive hard-cut shots of one section, up to 14.2 s and 5 shots
    const groups = [];
    shots.forEach((s) => {
      const g = groups[groups.length - 1];
      if (g && !s.xfade && s.sec === g[0].sec && g.length < 5 && s.end - g[0].start <= 14.2) g.push(s);
      else groups.push([s]);
    });
    p.units = groups.map((g) => g.length === 1 ? Object.assign({ members: null }, g[0]) : {
      id: "S" + g[0].id.slice(1) + "-" + g[g.length - 1].id.slice(1), sec: g[0].sec, start: g[0].start,
      end: g[g.length - 1].end, dur: g[g.length - 1].end - g[0].start, int: Math.max(...g.map((x) => x.int)),
      xfade: g[0].xfade, members: g, stillId: g[0].stillId, line: g[0].line });
    p.clips = p.settings.staging === "scene" ? p.units : shots;
    p.sectionSpans = p.sections.map((sec) => {
      const idx = p.lines.map((ln, i) => ln.sec === sec.id ? i : -1).filter((i) => i >= 0);
      if (!idx.length) return { sec, start: 0, end: 0, lines: 0 };
      const a = idx[0] === 0 ? 0 : tl[idx[0]].start - 0.8;
      const b = idx[idx.length - 1] === p.lines.length - 1 ? p.total : tl[idx[idx.length - 1] + 1].start - 0.8;
      return { sec, start: a, end: b, lines: idx.length };
    });
    return p;
  };
  // ---- craft metrics: what can be measured from the script and the shot plan
  A.metrics = function (p) {
    const words = (x) => x.trim().split(/\s+/).filter(Boolean).length;
    const tl = p.timeline, n = p.lines.length;
    if (!n || !p.shots.length) return null;
    const speak = tl.reduce((a, s) => a + s.end - s.start, 0), W = p.lines.reduce((a, l) => a + words(l.text), 0);
    const durs = p.shots.map((s) => s.dur), sorted = durs.slice().sort((a, b) => a - b);
    const mean = (xs) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0);
    const longest = p.shots.reduce((a, b) => (b.dur > a.dur ? b : a));
    let pause = { gap: 0, after: 0 };
    for (let i = 1; i < n; i++) { const g = tl[i].start - tl[i - 1].end; if (g > pause.gap) pause = { gap: g, after: i }; }
    const within = (T) => p.lines.reduce((a, l, i) => {
      const s = tl[i]; if (s.start >= T) return a;
      return a + words(l.text) * Math.min(1, (T - s.start) / Math.max(0.01, s.end - s.start)); }, 0);
    const byInt = [1, 2, 3, 4, 5].map((v) => { const xs = p.shots.filter((s) => s.int === v).map((s) => s.dur); return { int: v, n: xs.length, asl: mean(xs) }; });
    const calm = mean(p.shots.filter((s) => s.int <= 2).map((s) => s.dur)), hot = mean(p.shots.filter((s) => s.int >= 4).map((s) => s.dur));
    const peakLine = p.lines.reduce((a, l, i) => (l.int > p.lines[a].int ? i : a), 0);
    const lastPeak = p.lines.reduce((a, l, i) => (l.int >= p.lines[peakLine].int ? i : a), 0);
    const title = p.shots.find((s) => s.title);
    const sections = p.sectionSpans.filter((sp) => sp.lines).map((sp) => {
      const ls = p.lines.map((l, i) => [l, i]).filter(([l]) => l.sec === sp.sec.id), sh = p.shots.filter((s) => s.sec === sp.sec.id);
      const sp_t = ls.reduce((a, [, i]) => a + tl[i].end - tl[i].start, 0);
      return { sec: sp.sec, dur: sp.end - sp.start, share: (sp.end - sp.start) / p.total, asl: mean(sh.map((s) => s.dur)),
        wpm: sp_t ? ls.reduce((a, [l]) => a + words(l.text), 0) / sp_t * 60 : 0, int: mean(ls.map(([l]) => l.int)) };
    });
    return { words: W, speak, wpm: W / speak * 60, wpmAll: W / p.total * 60, silence: 1 - speak / p.total, pause,
      asl: mean(durs), median: sorted[Math.floor(sorted.length / 2)], longest, over8: p.shots.filter((s) => s.dur > 8).length,
      over12: p.shots.filter((s) => s.dur > 12).length, cutsPerMin: p.shots.length / (p.total / 60),
      firstWord: tl[0].start, words15: within(15), words30: within(30), shots15: p.shots.filter((s) => s.start < 15).length,
      shots30: p.shots.filter((s) => s.start < 30).length, firstShot: p.shots[0].dur, titleAt: title ? title.start : null,
      byInt, calm, hot, peakAt: tl[lastPeak].end / p.total, peakLine: lastPeak, tailAfterPeak: p.total - tl[lastPeak].end,
      lastLineWords: words(p.lines[n - 1].text), sections, measured: p.measured };
  };
  // ---- what belongs to one film: its own words for effects, its test shots, its music briefs, its package block
  const ownFx = (p) => ((p && p.production) || {}).sfx || [];
  A.sfxName = (p, id) => (ownFx(p).find((e) => e.id === id) || {}).name || ((p && p.sfxNames) || {})[id] || A.SFX[id] || id;
  // every effect a line of this film can name: the film's own first, then the ones the mixer synthesises itself
  A.sfxList = (p) => ownFx(p).map((e) => [e.id, e.name || e.id]).concat(Object.keys(A.SFX).filter((k) => !ownFx(p).some((e) => e.id === k)).map((k) => [k, A.SFX[k]]));
  // the background sound under each section (synthesised by the mixer on molab)
  A.AMBIENCE = { none: "Không có", outdoor: "Ngoài trời", rain: "Mưa", wind: "Gió", indoor: "Trong nhà" };
  A.ambienceOf = (p, sec) => { const own = ((p.production || {}).ambience || {})[sec]; return A.AMBIENCE[own] ? own : (A.isBuiltin(p.id) ? ([1, 4, 7].includes(+sec) ? "rain" : "outdoor") : "none"); };
  A.setFilm = function (patch) {                // edit film-level fields (title, style, production...)
    const id = A.state.projectId;
    if (A.isBuiltin(id)) {
      const ov = (A.state.overrides[id] = A.state.overrides[id] || {});
      ov.meta = Object.assign({}, ov.meta || {}, patch);
    } else Object.assign(A.state.custom[id], patch);
    A.save();
  };
  A.setProduction = (patch) => A.setFilm({ production: Object.assign({}, A.project().production || {}, patch) });
  A.setEdit = function (kind, id, recipe) {     // kind: "clips" | "stills" | "mix"
    const pid = A.state.projectId, e = (A.state.edits[pid] = A.state.edits[pid] || {});
    if (kind === "mix") { if (recipe) e.mix = recipe; else delete e.mix; }
    else { e[kind] = e[kind] || {}; if (recipe) e[kind][id] = recipe; else delete e[kind][id]; }
    A.save();
  };
  A.setPick = function (kind, id, src) {
    const pid = A.state.projectId, k = (A.state.picks[pid] = A.state.picks[pid] || {});
    k[kind] = k[kind] || {}; if (src) k[kind][id] = src; else delete k[kind][id];
    A.save();
  };
  // three shots that show quickly whether a film's look and motion work: its most intense shot, a shot with a
  // lead character, and a calm one. A film can name its own in production.testIds.
  A.testShots = function (p) {
    const own = ((p.production || {}).testIds || []).filter((id) => p.shotById[id]);
    if (own.length) return own;
    if (!p.shots.length) return [];
    const real = p.shots.filter((s) => s.stillId === s.id), pool = real.length ? real : p.shots, out = [];
    const add = (s) => { if (s && !out.includes(s.id)) out.push(s.id); };
    add(pool.reduce((a, b) => (b.int > a.int ? b : a)));
    const lead = (p.characters || [])[0];
    add(pool.find((s) => lead && lead.prompt && (s.picture || "").includes(lead.prompt) && !out.includes(s.id)));
    add(pool.slice().sort((a, b) => a.int - b.int || Math.abs(a.start - p.total / 2) - Math.abs(b.start - p.total / 2))[0]);
    for (const s of pool) { if (out.length >= 3) break; add(s); }
    return out.slice(0, 3);
  };
  const MOOD = ["", "Still and sparse; a held drone, a few single notes, a lot of air. About 56 BPM.",
    "Calm and warm; a simple melody over a soft pad, unhurried. About 68 BPM.",
    "Steady and curious; a measured pulse, the melody moving forward. About 84 BPM.",
    "Tense and driving; a fast ostinato, drums pushing, low strings swelling. About 112 BPM, minor key.",
    "Full force; pounding drums, wide swells, relentless, then falling away at the end. About 132 BPM, minor key."];
  A.scoreBrief = function (p) {                 // one music brief per section; the film's own text wins
    const own = (p.production || {}).scoreBrief || {}, out = {};
    p.sections.forEach((sec) => {
      const ls = p.lines.filter((l) => l.sec === sec.id);
      if (!ls.length) return;
      const lvl = Math.max(1, Math.min(5, Math.round(ls.reduce((a, l) => a + (+l.int || 3), 0) / ls.length)));
      out[sec.id] = own[sec.id] || own[String(sec.id)] || ((sec.en || sec.name) + ". " + MOOD[lvl]);
    });
    return out;
  };
  A.production = function (p) {
    const P = p.production || {}, st = p.style || {};
    const style = P.style || (st.prompt ? st.prompt.replace(/\s*\.?\s*$/, ".") + " Full-bleed composition: the picture fills the whole frame from "
      + "edge to edge. The picture contains no text, no letters, no signature, no watermark, no border and no frame." : "");
    return Object.assign({}, P, { title: P.title || p.titleEn || p.title, subtitle: P.subtitle || p.subtitle || "",
      videoTitle: P.videoTitle || "", style, thumbShot: p.thumbShot || P.thumbShot || "", thumbText: p.thumbText || P.thumbText || "",
      testIds: A.testShots(p), scoreBrief: A.scoreBrief(p),
      linesVi: Array.isArray(P.linesVi) && P.linesVi.length === p.lines.length ? P.linesVi : null });
  };
  // what must be filled in before a film other than the built-in one can go to molab
  A.packageGaps = function (p) {
    const gaps = [], P = A.production(p);
    if (!p.lines.length) gaps.push("Chưa có câu thuyết minh nào.");
    // a line without a shot is fine (the picture before it holds); a shot without a description is not
    const bare = p.shots.filter((s) => !A.picText(p, s)).map((s) => s.id);
    if (bare.length) gaps.push("Chưa có lời tả tranh cho " + bare.length + " cảnh: " + bare.slice(0, 8).join(", ") + (bare.length > 8 ? "…" : "") + ".");
    if (!P.style) gaps.push("Chưa có lời tả phong cách hình ảnh (màn Mỹ thuật).");
    if (!P.linesVi) gaps.push("Chưa có bản dịch phụ đề tiếng Việt: phụ đề thứ hai sẽ lặp lại lời gốc.");
    return gaps;
  };
  A.picText = (p, s) => (s.picture && s.picture[0] === "@") ? ((p.shotById[s.stillId] || {}).picture || "") : (s.picture || "");

  // ---- backend adapter. Nothing is connected yet: every call that needs a render machine queues a job
  // locally instead. To connect one later, replace `A.backend` with an object of the same shape.
  A.backend = {
    connected: false, name: "Chưa kết nối", detail: "Máy tạo hình (GPU) chưa được nối với giao diện này.",
    async status() { return { connected: false }; },
    async submit(job) { throw new Error("NOT_CONNECTED"); },
    async assets(projectId) { return { stills: {}, clips: {}, narration: null, mix: null, final: null }; },
  };
  A.JOB_KINDS = { narration: "Giọng kể", still: "Vẽ tranh", clip: "Tạo clip", director: "Viết kịch bản clip",
    score: "Soạn lại nhạc", mix: "Trộn âm thanh", render: "Dựng phim", checks: "Kiểm tra tự động" };
  A.queue = function (kind, target, note) {
    const job = { id: "j" + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), project: A.state.projectId,
      kind, target: target || "", note: note || "", at: Date.now(), status: "waiting" };
    A.state.jobs.unshift(job); A.save();
    return job;
  };
  A.dropJob = function (id) { A.state.jobs = A.state.jobs.filter((j) => j.id !== id); A.save(); };
  A.clearJobs = function () { A.state.jobs = A.state.jobs.filter((j) => j.project !== A.state.projectId); A.save(); };
  A.jobsOf = (pid) => A.state.jobs.filter((j) => j.project === (pid || A.state.projectId));

  // ---- formatting
  A.tc = function (t, frames) {
    t = Math.max(0, t);
    const m = Math.floor(t / 60), s = Math.floor(t % 60);
    const base = String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
    return frames ? base + ":" + String(Math.floor((t % 1) * FPS)).padStart(2, "0") : base;
  };
  A.dur = function (t) {
    if (t < 59.95) return t.toFixed(1).replace(".", ",") + " giây";
    const r = Math.round(t);
    return Math.floor(r / 60) + " phút " + String(r % 60).padStart(2, "0") + " giây";
  };
  A.secColor = (id) => A.SECTION_COLORS[(id - 1) % A.SECTION_COLORS.length];
})(window.AVP = window.AVP || {});

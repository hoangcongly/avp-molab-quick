// estimate.js - how long one film takes on the render machine (molab), step by step.
// Every default below is an ESTIMATE: nothing of this pipeline's video, director or music steps has been timed yet.
// As soon as a result package comes back, its run_log gives real seconds per picture and per clip, and those
// replace the defaults row by row ("đo thật").
(function (A) {
  "use strict";
  // seconds per unit [low, high] and where the figure comes from
  const R = {
    voice: { kokoro: [0.08, 0.3, "ước tính: Kokoro nhanh hơn thời gian thực nhiều lần"], voxcpm: [0.6, 2.0, "ước tính, chưa chạy thử"] },   // per second of audio
    still: [3.4, 6, "3,4 giây/tranh là số ghi trong notebook cho Z-Image-Turbo 9 bước"],
    sheet: [5, 10, "ước tính"],
    director: [8, 25, "ước tính cho Qwen3-VL-32B, chưa chạy thử"],
    clip: {                                         // per 5 seconds of clip
      pika768: [60, 90, "nhãn của notebook: 1 đến 1,5 phút một clip"], pika480: [25, 45, "ước tính: ít hơn khoảng 2,6 lần số token so với 768p"],
      pikaref480: [35, 60, "ước tính, chưa chạy thử"], pikaref768: [80, 130, "ước tính, sát giới hạn VRAM"],
      h3base: [360, 540, "nhãn của notebook: 6 đến 9 phút một clip"], wan5b: [120, 300, "ước tính"] },
    music: { music3: [30, 90, "ước tính cho MiniMax Music 3, chưa chạy thử"], synth: [2, 5, "tổng hợp bằng code"], upload: [0, 0, "file có sẵn"] },
    mix: [60, 150, "ước tính"], render: [180, 420, "ước tính: dựng 1080p trên 4 CPU"], checks: [20, 60, "ước tính"],
    upscale: [60, 180, "ước tính từ số của tác giả model trên H100 (53–85 giây cho 121 khung 480p); chưa đo trên máy này"],   // per clip
    load: [40, 150, "ước tính: nạp một model lên GPU"],
  };
  // what has to be downloaded at the start of EVERY molab session: files written by a notebook are wiped at shutdown
  const GB = { kokoro: 0.4, voxcpm: 5, zimage: 33, pika768: 80, pika480: 80, pikaref480: 149, pikaref768: 149, h3base: 80, wan5b: 30,
    director: 66, music3: 29, k6sr: 17.5 };
  const MBPS = [50, 200];                           // download speed, an assumption
  const CLIP_MODEL = { pika768: ["pika_h3", "768"], pika480: ["pika_h3", "480"], pikaref480: ["pika_ref", "480"], pikaref768: ["pika_ref", "768"],
    h3base: ["h3", "768"], wan5b: ["wan5b", ""] };

  // real figures from the runs already received: { "clip|pika_h3|768": {median_s, s_per_frame, n}, "still||": {...} }
  A.measured = function (pid) {
    const f = A.store && A.store.films[pid || A.state.projectId], out = {};
    ((f && f.runs) || []).forEach((r) => Object.keys(r.timings || {}).forEach((k) => { out[k] = Object.assign({ run: r.id }, r.timings[k]); }));
    return out;
  };

  // scope: "full" = the whole film from nothing; "queue" = only what is in the queue now
  A.estimate = function (p, scope, freshSession) {
    const st = p.settings, M = A.measured(p.id), rows = [];
    const jobs = A.jobsOf(p.id), full = scope !== "queue";
    const stillIds = [...new Set(p.shots.map((s) => s.stillId))];
    const tp = full ? null : A.buildMolabBundle(p.id).testPlan;
    const unitById = Object.fromEntries(p.units.map((u) => [u.id, u]));
    const pick = (ids) => ids.map((id) => unitById[id] || p.shotById[id]).filter(Boolean);
    const clips = full ? p.clips : (tp.wantAllClips ? p.clips : pick([...new Set(tp.clipIds.concat(tp.directorIds))]));
    // pictures that already exist travel inside the source file and are not drawn again, unless a redraw was asked for
    const redraw = new Set();
    jobs.filter((j) => j.kind === "still").forEach((j) => (j.target.match(/\bL\d+[a-f]?\b/gi) || []).forEach((x) => redraw.add(x[0].toUpperCase() + x.slice(1).toLowerCase())));
    const have = (id) => !redraw.has(id) && A.versionInUse && A.versionInUse("stills", id, p.id);
    const stills = full ? stillIds.length : (tp.wantAllStills ? stillIds.length : tp.stillIds.filter((id) => !have(id)).length);
    const add = (key, label, n, unit, lo, hi, basis, measured) => { if (n > 0) rows.push({ key, label, n, unit, lo, hi, basis, measured: !!measured }); };
    const need = new Set();

    if (full || tp.wantNarration) {
      const speak = p.timeline.reduce((a, s) => a + s.end - s.start, 0), r = R.voice[st.voice] || R.voice.kokoro;
      const m = Object.values(M).find((x) => x.stage === "narration");
      if (m) add("voice", "Giọng kể", 1, "lần", m.median_s, m.median_s, "đo thật ở " + m.run, true);
      else add("voice", "Giọng kể", 1, "lần", speak * r[0], speak * r[1], r[2]);
      need.add(st.voice === "voxcpm" ? "voxcpm" : "kokoro");
    }
    if (stills) {
      const m = M["still||"];
      if (m) add("still", "Tranh khởi đầu", stills, "tranh", stills * m.median_s, stills * m.median_s, "đo thật ở " + m.run + ": " + String(m.median_s).replace(".", ",") + " giây mỗi tranh", true);
      else add("still", "Tranh khởi đầu", stills, "tranh", stills * R.still[0], stills * R.still[1], R.still[2]);
      need.add("zimage");
    }
    if (/^pikaref/.test(st.video) && clips.length) { add("sheet", "Bảng nhân vật", p.characters.length, "bảng", p.characters.length * R.sheet[0], p.characters.length * R.sheet[1], R.sheet[2]); need.add("zimage"); }
    if (st.director !== "off" && clips.length) { add("director", "Đạo diễn AI viết kịch bản clip", clips.length, "clip", clips.length * R.director[0], clips.length * R.director[1], R.director[2]); need.add("director"); }
    if (clips.length) {
      const r = R.clip[st.video] || R.clip.pika768, cm = CLIP_MODEL[st.video] || [], m = M["clip|" + cm.join("|")];
      const units5 = clips.reduce((a, c) => a + Math.max(1, c.dur / 5), 0), frames = clips.reduce((a, c) => a + Math.max(121, Math.round(c.dur * 24)), 0);
      if (m && m.s_per_frame) add("clip", "Clip có tiếng", clips.length, "clip", frames * m.s_per_frame, frames * m.s_per_frame, "đo thật ở " + m.run + ": " + String(m.median_s).replace(".", ",") + " giây mỗi clip", true);
      else add("clip", "Clip có tiếng", clips.length, "clip", units5 * r[0], units5 * r[1], r[2]);
      need.add(st.video);
    }
    if (full || tp.wantMix || tp.wantRender) {
      const secs = p.sectionSpans.filter((sp) => sp.lines).length, r = R.music[st.music] || R.music.music3;
      add("music", "Nhạc nền", secs, "phần", secs * r[0], secs * r[1], r[2]);
      if (st.music === "music3") need.add("music3");
      add("mix", "Trộn âm thanh", 1, "lần", R.mix[0], R.mix[1], R.mix[2]);
    }
    if ((full || tp.wantRender) && st.finish === "sr") {
      // every clip of the film is upscaled once per session (the copies live on molab's disk only)
      const n = p.clips.length, m = M["upscale||"];
      if (m && m.median_s) add("upscale", "Tăng nét clip bằng model", n, "clip", n * m.median_s, n * m.median_s, "đo thật ở " + m.run + ": " + String(m.median_s).replace(".", ",") + " giây mỗi clip", true);
      else add("upscale", "Tăng nét clip bằng model", n, "clip", n * R.upscale[0], n * R.upscale[1], R.upscale[2]);
      need.add("k6sr");
    }
    if (full || tp.wantRender) {
      add("render", "Dựng 1080p, phụ đề, ảnh bìa", 1, "lần", R.render[0], R.render[1], R.render[2]);
      add("checks", "Kiểm tra tự động", 1, "lần", R.checks[0], R.checks[1], R.checks[2]);
    }
    const work = { lo: rows.reduce((a, r) => a + r.lo, 0), hi: rows.reduce((a, r) => a + r.hi, 0) };
    const models = [...need], gb = models.reduce((a, k) => a + (GB[k] || 0), 0);
    const setup = { models, gb, lo: 0, hi: 0 };
    if (freshSession !== false && models.length) {
      setup.lo = gb * 1024 / MBPS[1] + models.length * R.load[0];
      setup.hi = gb * 1024 / MBPS[0] + models.length * R.load[1];
    }
    return { rows, work, setup, total: { lo: work.lo + setup.lo, hi: work.hi + setup.hi }, clips: clips.length, stills,
      measured: rows.filter((r) => r.measured).length, jobs: jobs.length };
  };
  A.span = function (lo, hi) {                       // 95..140 s -> "2 đến 2 phút 20 giây"; hours for long work
    const f = (t) => (t < 90 ? Math.round(t) + " giây" : t < 5400 ? Math.round(t / 60) + " phút" : (t / 3600).toFixed(1).replace(".", ",") + " giờ");
    return Math.abs(hi - lo) < 1 ? f(lo) : f(lo) + " – " + f(hi);
  };
})(window.AVP);

// store.js - the link to studio.py, the local server that keeps one folder per film.
// When the page is opened through it (http://127.0.0.1:8765), films, results, edits and takes live on disk under
// films/<CODE>_<name>/ and result packages from molab are taken in without a click. When the page is opened
// straight from disk the studio still works: sync.js keeps imported results in the browser instead.
(function (A) {
  "use strict";
  const S = A.state;
  const ST = (A.store = { on: false, info: null, cfg: null, films: {}, jobs: [], events: [], status: {}, versions: {},
    skew: 0, pending: false, lastPush: {}, booted: false });
  const HTTP = typeof location !== "undefined" && /^https?:$/.test(location.protocol);

  async function api(path, opts) {
    const r = await fetch(path, opts);
    let j = {};
    try { j = await r.json(); } catch (e) { /* not json */ }
    if (!r.ok || j.error) throw new Error(j.error || ("Máy chủ trả lời " + r.status));
    return j;
  }
  const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  A.api = api;
  const codeOf = (pid) => (A.rawProject(pid || S.projectId) || {}).code;
  const mediaUrl = (code, src) => "/media/" + code + "/" + String(src).split("/").map(encodeURIComponent).join("/");
  A.mediaUrl = (src, pid) => mediaUrl(codeOf(pid), src);

  // ---- one film's slice of the state, as it is written to films/<film>/film.json
  function slice(pid) {
    return { id: pid, def: A.isBuiltin(pid) ? null : S.custom[pid] || null, overrides: S.overrides[pid] || {},
      settings: S.settings[pid] || {}, jobs: S.jobs.filter((j) => j.project === pid), edits: S.edits[pid] || {},
      picks: S.picks[pid] || {} };
  }
  function adopt(pid, st) {
    if (st.def) S.custom[pid] = st.def;
    S.overrides[pid] = st.overrides || {};
    S.settings[pid] = st.settings || {};
    S.edits[pid] = st.edits || {};
    S.picks[pid] = st.picks || {};
    S.jobs = S.jobs.filter((j) => j.project !== pid).concat((st.jobs || []).map((j) => Object.assign({}, j, { project: pid })));
    S.stamp[pid] = st.stamp || Date.now();
  }
  let pushTimer = 0;
  async function push(pid) {
    const raw = A.rawProject(pid);
    if (!ST.on || !raw) return;
    const body = slice(pid), text = JSON.stringify(body);
    if (ST.lastPush[pid] === text) return;
    if (ST.lastPush[pid] !== undefined) S.stamp[pid] = Date.now();
    body.stamp = S.stamp[pid] || Date.now();
    try {
      const res = await post("/api/film/" + raw.code + "/save", { title: raw.title, state: body });
      ST.lastPush[pid] = text;
      if (ST.films[pid]) ST.films[pid].dirName = res.dirName;
      else await loadFilm(raw.code, pid);
      ST.saveError = "";
    } catch (e) { ST.saveError = e.message; }
    A.renderStatus && A.renderStatus();
  }
  A.afterSave = function () {
    if (!ST.on || !ST.booted) return;
    clearTimeout(pushTimer);
    pushTimer = setTimeout(() => A.projectIds().forEach((pid) => push(pid)), 700);
  };

  // ---- the asset index of a film -> the shape every view already reads through A.media()
  const EMPTY = () => ({ importedAt: 0, sourceName: "", stills: {}, sheets: {}, clips: {}, scores: {}, narrationAudio: null,
    mixAudio: null, finalVideo: null, narration: null, mixInfo: null, checks: null, h3Prompts: {},
    counts: { stills: 0, sheets: 0, clips: 0, scores: 0, hasNarration: false, hasMix: false, hasFinal: false, hasChecks: false } });
  function chosen(kind, id, vers, picks) {
    const want = ((picks || {})[kind] || {})[id];
    return (want && vers.find((v) => v.src === want)) || vers[vers.length - 1];
  }
  function build(pid) {
    const f = ST.films[pid];
    if (!f) return null;
    const picks = S.picks[pid] || {}, key = f.version + "|" + JSON.stringify(picks);
    if (f._key === key) return f._media;
    const ix = f.index, c = f.code, m = EMPTY();
    const last = (list) => (list && list.length ? list[list.length - 1] : null);
    Object.keys(ix.stills).forEach((id) => { m.stills[id] = mediaUrl(c, chosen("stills", id, ix.stills[id], picks).src); });
    Object.keys(ix.sheets).forEach((id) => { m.sheets[id] = mediaUrl(c, chosen("sheets", id, ix.sheets[id], picks).src); });
    Object.keys(ix.scores).forEach((id) => { m.scores[id] = mediaUrl(c, chosen("scores", id, ix.scores[id], picks).src); });
    Object.keys(ix.clips).forEach((id) => {
      const v = chosen("clips", id, ix.clips[id], picks);
      m.clips[id] = { video: mediaUrl(c, v.src), audio: v.audio ? mediaUrl(c, v.audio) : null, mode: v.run === "local" ? "đã chỉnh trên máy" : v.run,
        prompt: v.prompt || ix.h3Prompts[id] || null, run: v.run, src: v.src, audioSrc: v.audio || null, takes: ix.clips[id].length };
    });
    const mix = last(ix.mix), narrA = last(ix.narrationAudio), fin = last(ix.final);
    m.mixAudio = mix ? mediaUrl(c, mix.src) : null;
    m.mixSrc = mix ? mix.src : null; m.narrSrc = narrA ? narrA.src : null; m.mixRecipe = mix && mix.recipe ? mix.recipe : null;
    m.finalAt = fin ? fin.at : 0; m.finalRun = fin ? fin.run : "";
    m.mixInfo = (ix.mix.slice().reverse().find((x) => x.run !== "local" && x.info && x.info.loudness) || {}).info || null;
    m.mixLocal = !!(mix && mix.run === "local");
    m.mixLocalInfo = m.mixLocal ? mix.info || null : null;
    m.sfxFiles = ix.sfx || {}; m.library = ix.library || null;
    m.narrationAudio = narrA ? mediaUrl(c, narrA.src) : null;
    m.narration = f.narration || null;
    m.finalVideo = fin ? mediaUrl(c, fin.src) : null;
    m.finalKind = fin ? fin.kind : "";
    m.checks = ix.checks; m.h3Prompts = ix.h3Prompts || {};
    m.srt = ix.srt || {}; m.thumbs = (ix.thumbs || []).map((t) => mediaUrl(c, t)); m.notes = ix.notes ? mediaUrl(c, ix.notes) : null;
    m.stems = ix.stems; m.exports = ix.exports || []; m.sources = ix.sources || [];
    const lastRun = last(f.runs);
    m.importedAt = lastRun ? (lastRun.updatedAt || lastRun.at) * 1000 : 0;
    m.sourceName = lastRun ? lastRun.id + " (" + f.dirName + ")" : f.dirName;
    m.counts = { stills: Object.keys(m.stills).length, sheets: Object.keys(m.sheets).length, clips: Object.keys(m.clips).length,
      scores: Object.keys(m.scores).length, hasNarration: !!(m.narration || m.narrationAudio), hasMix: !!m.mixAudio,
      hasFinal: !!m.finalVideo, hasChecks: !!m.checks };
    m.onDisk = true;
    f._key = key; f._media = m;
    return m;
  }
  const fileMedia = A.media;
  A.media = function (pid) { pid = pid || S.projectId; return (ST.on && build(pid)) || fileMedia(pid); };
  // every version of one asset, newest last: [{run, at, src, url, recipe?, upload?}]
  A.versions = function (kind, id, pid) {
    pid = pid || S.projectId;
    const f = ST.films[pid];
    if (!ST.on || !f) return [];
    return ((f.index[kind] || {})[id] || []).map((v) => Object.assign({}, v, { url: mediaUrl(f.code, v.src) }));
  };
  A.versionInUse = function (kind, id, pid) {
    pid = pid || S.projectId;
    const vers = A.versions(kind, id, pid);
    return vers.length ? chosen(kind, id, vers, S.picks[pid] || {}) : null;
  };
  // the newest version that came from molab (the thing an edit on this machine starts from)
  A.sourceVersion = function (kind, id, pid) {
    const vers = A.versions(kind, id, pid).filter((v) => v.run !== "local" || v.upload);
    return vers.length ? vers[vers.length - 1] : null;
  };

  async function loadFilm(code, pid) {
    const f = await api("/api/film/" + code);
    const st = (f.film || {}).state;
    pid = pid || (st && st.id) || A.projectIds().find((k) => A.rawProject(k).code === code);
    if (!pid) {
      if (!st || !st.def) return null;           // a folder with results only: nothing to show it with
      pid = st.def.id;
    }
    if (st && (!A.rawProject(pid) || (st.stamp || 0) >= (S.stamp[pid] || 0)) && ST.lastPush[pid] === undefined) adopt(pid, st);
    if (!A.rawProject(pid)) return null;
    const old = ST.films[pid];
    f.pid = pid;
    f.narration = old ? old.narration : null;
    f.narrationSrc = old ? old.narrationSrc : null;
    ST.films[pid] = f;
    ST.versions[code] = f.version;
    if (f.status) ST.status[code] = f.status;
    const narr = f.index.narration[f.index.narration.length - 1];
    if (narr && narr.src !== f.narrationSrc) {
      try {
        const j = await (await fetch(mediaUrl(code, narr.src))).json();
        f.narration = j; f.narrationSrc = narr.src;
        const keep = S.projectId;
        S.projectId = pid; A.setTiming(j); S.projectId = keep;
        f._key = null;
      } catch (e) { /* timings stay estimated */ }
    }
    return f;
  }
  A.reloadFilm = async function (pid) {
    pid = pid || S.projectId;
    const code = codeOf(pid);
    if (!ST.on || !code) return;
    await loadFilm(code, pid);
    A.dataChanged();
  };
  // re-render when new data arrives, unless the operator is typing or a preview is playing
  A.dataChanged = function () {
    const el = document.activeElement, tag = el ? (el.tagName || "").toLowerCase() : "";
    const busy = S.playing || tag === "input" || tag === "textarea" || tag === "select";
    if (busy) { ST.pending = true; A.renderStatus && A.renderStatus(); }
    else { ST.pending = false; A.render(); }
  };

  // ---- light work on this machine
  A.localJob = async function (kind, body, pid) {
    pid = pid || S.projectId;
    const job = await post("/api/film/" + codeOf(pid) + "/job", Object.assign({ kind }, body));
    ST.jobs = ST.jobs.filter((j) => j.id !== job.id).concat([job]);
    A.renderStatus && A.renderStatus();
    return job;
  };
  A.jobFor = (kind, target, pid) => ST.jobs.slice().reverse().find((j) => j.kind === kind && j.film === codeOf(pid) &&
    (target == null || j.target === target) && (j.status === "waiting" || j.status === "running"));
  A.dropLocal = async function (kind, id) {
    await post("/api/film/" + codeOf() + "/drop-local", { kind, id });
    await A.reloadFilm();
  };
  A.uploadTo = async function (action, file, query) {
    const q = new URLSearchParams(Object.assign({ name: file.name }, query || {}));
    const res = await api("/api/film/" + codeOf() + "/" + action + "?" + q, { method: "POST", body: file });
    await A.reloadFilm();
    return res;
  };
  A.pickFile = function (accept, onfile) {
    const inp = A.h("input", { type: "file", accept, style: { display: "none" }, onchange: async (e) => {
      const f = e.target.files[0]; inp.remove();
      if (f) { try { await onfile(f); } catch (err) { A.toast(err.message); } }
    } });
    document.body.appendChild(inp); inp.click();
  };

  // ---- the single source for molab
  A.exportSource = async function (opts) {
    opts = opts || {};
    const p = A.project(), bundle = A.buildMolabBundle(p.id), attach = [];
    // Shots the operator asked to draw again: those must not travel as approved frames.
    const redraw = new Set();
    A.jobsOf(p.id).filter((j) => j.kind === "still").forEach((j) =>
      (j.target.match(/\bL\d+[a-f]?\b/gi) || []).forEach((x) => redraw.add(x[0].toUpperCase() + x.slice(1).toLowerCase())));
    const unitById = Object.fromEntries(p.units.map((u) => [u.id, u]));
    const stillsOf = (id) => { const u = unitById[id], sh = p.shotById[id]; return (u && u.members ? u.members : [u || sh]).filter(Boolean).map((m) => m.stillId || m.id); };
    if (opts.stills !== false) {
      // The approved start frame of every clip in the queue travels inside the file, so molab makes the clip from
      // exactly that picture (also one retouched on this machine) and does not draw it again.
      const ids = new Set();
      bundle.testPlan.clipIds.concat(bundle.testPlan.directorIds).forEach((id) => stillsOf(id).forEach((x) => ids.add(x)));
      ids.forEach((id) => { const v = A.versionInUse("stills", id); if (v && !redraw.has(id)) attach.push({ kind: "still", id, src: v.src }); });
    }
    // molab forgets its counters between sessions: say which take comes next, or "again" would give the same result
    const fromMolab = (kind, id) => A.versions(kind, id).filter((v) => v.run !== "local").length;
    const redo = { clips: {}, stills: {}, scores: {} };
    bundle.testPlan.clipIds.forEach((id) => { const n = fromMolab("clips", id); if (n) redo.clips[id] = n; });
    redraw.forEach((id) => { const n = fromMolab("stills", id); if (n) redo.stills[id] = n; });
    bundle.testPlan.scoreIds.forEach((sec) => { const n = fromMolab("scores", String(sec)); if (n) redo.scores[sec] = n; });
    // "read it again" is asked for by name; the narration step of a whole-film run only fills in what is missing
    const haveNarr = (((ST.films[p.id] || {}).index || {}).narration || []).length;
    if (haveNarr && A.jobsOf(p.id).some((j) => j.kind === "narration" && /đọc lại/i.test(j.target))) redo.narration = haveNarr;
    bundle.testPlan.redo = redo;
    // the film's own effect files travel inside the source too
    const fxFiles = A.media(p.id).sfxFiles || {};
    ((p.production || {}).sfx || []).forEach((e) => { if (fxFiles[e.id]) attach.push({ kind: "sfx", id: e.id, src: fxFiles[e.id].src }); });
    const res = await post("/api/film/" + p.code + "/source", { bundle, attach });
    const a = A.h("a", { href: mediaUrl(p.code, res.src) + "?dl=1", download: res.name });
    document.body.appendChild(a); a.click(); setTimeout(() => a.remove(), 500);
    await A.reloadFilm();
    return res;
  };

  // ---- the library pack: the versions in use of everything this film has, for the next molab session
  A.libraryItems = function (pid) {
    pid = pid || S.projectId;
    const f = ST.films[pid], items = { stills: {}, sheets: {}, clips: {}, scores: {} };
    if (!ST.on || !f) return items;
    ["stills", "sheets", "scores"].forEach((kind) => Object.keys(f.index[kind] || {}).forEach((id) => { const v = A.versionInUse(kind, id, pid); if (v) items[kind][id] = v.src; }));
    Object.keys(f.index.clips || {}).forEach((id) => { const v = A.versionInUse("clips", id, pid); if (v) items.clips[id] = { src: v.src, audio: v.audio || null, from: v.from || null }; });
    return items;
  };
  A.makeLibrary = async function () {
    const p = A.project();
    try { await A.localJob("library", { items: A.libraryItems(p.id), settings: Object.assign({}, p.settings) }); A.toast("Đang ghi gói thư viện của " + p.code + " trên máy này."); }
    catch (e) { A.toast(e.message); }
    A.render();
  };

  // take a film off the list. Its folder and every result in it stay on disk.
  A.removeFilm = async function (pid) {
    const raw = A.rawProject(pid);
    if (ST.on && raw) {
      try { await post("/api/film/" + raw.code + "/save", { title: raw.title, state: null }); } catch (e) { A.toast(e.message); return; }
      delete ST.films[pid]; delete ST.lastPush[pid];
    }
    A.deleteProject(pid);
  };
  A.reveal = async function (where) {              // open a folder of the film in the file manager of this machine
    try { await post("/api/film/" + codeOf() + "/reveal", { where }); } catch (e) { A.toast(e.message); }
  };
  A.saveConfig = async function (patch) {
    await post("/api/config", patch);
    ST.cfg = await api("/api/config");
    A.render();
  };

  // ---- file-mode bridge stays available; with the server on, an import goes to disk instead of the browser
  const fileImport = A.importMolabFiles;
  A.importMolabFiles = async function (fileList, pid) {
    if (!ST.on) return fileImport(fileList, pid);
    const files = Array.from(fileList || []), zips = files.filter((f) => /\.zip$/i.test(f.name));
    if (!zips.length) { A.toast("Khi chạy qua máy chủ, hãy nạp file .zip kết quả (hoặc thả nó vào thư mục inbox của phim)."); return { ok: false }; }
    let ok = 0;
    for (const f of zips) {
      try {
        const res = await api("/api/film/" + codeOf(pid) + "/ingest?" + new URLSearchParams({ name: f.name }), { method: "POST", body: f });
        ok += res.skipped ? 0 : 1;
        if (res.skipped) A.toast("Gói " + f.name + " đã có trong " + res.run + ".");
      } catch (e) { A.toast(e.message); }
    }
    await A.reloadFilm(pid);
    return { ok: ok > 0 };
  };

  // ---- poll: jobs on this machine, new result packages, the status the molab notebook writes out
  async function poll() {
    try {
      const r = await api("/api/poll");
      ST.skew = r.now - Date.now() / 1000;
      const before = JSON.stringify([ST.jobs.map((j) => j.status + j.progress + j.msg), ST.events.length && ST.events[ST.events.length - 1].t]);
      const done = r.jobs.filter((j) => (j.status === "done" || j.status === "error") && (ST.jobs.find((o) => o.id === j.id) || {}).status !== j.status && ST.jobs.some((o) => o.id === j.id));
      ST.jobs = r.jobs; ST.events = r.events;
      const stKey = (s) => Object.keys(s || {}).map((k) => k + ":" + (s[k] || {}).updatedAt).join(",");
      const statusChanged = stKey(r.status) !== stKey(ST.status);
      ST.status = r.status || {};
      let reload = false;
      for (const pid of Object.keys(ST.films)) {
        const f = ST.films[pid];
        if ((r.versions[f.code] || 0) !== (ST.versions[f.code] || 0)) { ST.versions[f.code] = r.versions[f.code]; await loadFilm(f.code, pid); reload = true; }
      }
      for (const c of Object.keys(r.versions)) {            // a film folder that appeared while the page was open
        if (ST.versions[c] === undefined) { ST.versions[c] = r.versions[c]; const pid = A.projectIds().find((k) => A.rawProject(k).code === c); if (pid) { await loadFilm(c, pid); reload = true; } }
      }
      done.forEach((j) => A.toast(j.status === "done" ? "Xong trên máy này: " + (j.msg === "Xong" ? (A.LOCAL_KINDS[j.kind] || j.kind) + " " + j.target : j.msg) : "Lỗi: " + j.msg));
      if (reload) A.dataChanged();
      else if (statusChanged && S.view === "queue" && (S.sub.queue || "track") === "track") A.dataChanged();
      else if (before !== JSON.stringify([ST.jobs.map((j) => j.status + j.progress + j.msg), ST.events.length && ST.events[ST.events.length - 1].t]) || statusChanged) A.renderStatus && A.renderStatus();
      ST.lost = false;
    } catch (e) {
      if (!ST.lost) { ST.lost = true; A.renderStatus && A.renderStatus(); }
    }
  }
  A.LOCAL_KINDS = { clip: "chỉnh clip", still: "chỉnh tranh", remix: "trộn lại âm thanh", assemble: "dựng bản xem thử", library: "ghi gói thư viện" };

  A.boot = async function () {
    if (!HTTP) { ST.booted = true; return; }
    try {
      ST.info = await api("/api/ping");
      ST.cfg = await api("/api/config");
      ST.on = true;
      const list = (await api("/api/films")).films;
      for (const it of list) { try { await loadFilm(it.code); } catch (e) { /* skip a broken folder */ } }
      ST.booted = true;
      A.projectIds().forEach((pid) => { ST.lastPush[pid] = ST.films[pid] ? JSON.stringify(slice(pid)) : undefined; });
      A.projectIds().forEach((pid) => { if (!ST.films[pid]) push(pid); });       // a film that has no folder yet gets one
      if (!A.rawProject(S.projectId)) S.projectId = A.projectIds()[0];
      setInterval(poll, 2500);
    } catch (e) { ST.on = false; ST.booted = true; }
    A.render();
  };
  // the status the notebook on molab last wrote for this film, with its age in seconds on this machine's clock
  A.molabStatus = function (pid) {
    const st = ST.status[codeOf(pid)];
    if (!st) return null;
    return Object.assign({}, st, { age: Math.max(0, Date.now() / 1000 + ST.skew - (st.updatedAt || 0)) });
  };
})(window.AVP);

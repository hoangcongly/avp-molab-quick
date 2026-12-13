// sync.js - file-based bridge between this studio frontend and notebooks/molab_clips_A.py.
// Zero dependencies, no servers or tunnels: exports one JSON bundle for molab, imports back
// results (.zip, unzipped folder, or loose files), and persists imported media in IndexedDB.
(function (A) {
  "use strict";

  const DB_NAME = "avp.studio.media.v1";
  const STORE_NAME = "bundles";
  const liveCache = {};        // projectId -> { urls: [...], stills, sheets, clips, ... }
  const rawRecords = {};       // projectId -> persisted record (in-memory mirror)
  let dbPromise = null;

  // ---- IndexedDB persistence (gracefully falls back to memory-only if unavailable)
  function openDB() {
    if (dbPromise) return dbPromise;
    dbPromise = new Promise((resolve) => {
      try {
        if (!window.indexedDB) return resolve(null);
        const req = indexedDB.open(DB_NAME, 1);
        req.onupgradeneeded = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(STORE_NAME)) db.createObjectStore(STORE_NAME, { keyPath: "projectId" });
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => resolve(null);
      } catch (e) { resolve(null); }
    });
    return dbPromise;
  }

  async function dbPut(record) {
    const db = await openDB();
    if (!db) return;
    return new Promise((resolve) => {
      try {
        const tx = db.transaction(STORE_NAME, "readwrite");
        tx.objectStore(STORE_NAME).put(record);
        tx.oncomplete = () => resolve(true);
        tx.onerror = () => resolve(false);
      } catch (e) { resolve(false); }
    });
  }

  async function dbDelete(projectId) {
    const db = await openDB();
    if (!db) return;
    return new Promise((resolve) => {
      try {
        const tx = db.transaction(STORE_NAME, "readwrite");
        tx.objectStore(STORE_NAME).delete(projectId);
        tx.oncomplete = () => resolve(true);
        tx.onerror = () => resolve(false);
      } catch (e) { resolve(false); }
    });
  }

  async function dbGetAll() {
    const db = await openDB();
    if (!db) return [];
    return new Promise((resolve) => {
      try {
        const tx = db.transaction(STORE_NAME, "readonly");
        const req = tx.objectStore(STORE_NAME).getAll();
        req.onsuccess = () => resolve(req.result || []);
        req.onerror = () => resolve([]);
      } catch (e) { resolve([]); }
    });
  }

  // ---- Pure-JS ZIP reader: supports method 0 (STORE, used by molab) and method 8 (DEFLATE)
  function mimeFor(path) {
    const ext = (path.split(".").pop() || "").toLowerCase();
    return ({
      png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", webp: "image/webp",
      mp4: "video/mp4", webm: "video/webm",
      wav: "audio/wav", mp3: "audio/mpeg", m4a: "audio/mp4", ogg: "audio/ogg", flac: "audio/flac",
      json: "application/json", srt: "text/plain", md: "text/markdown", txt: "text/plain",
    })[ext] || "application/octet-stream";
  }

  async function inflateRaw(bytes) {
    if (typeof DecompressionStream !== "function") {
      throw new Error("Trình duyệt không hỗ trợ giải nén DEFLATE.");
    }
    const ds = new DecompressionStream("deflate-raw");
    const stream = new Blob([bytes]).stream().pipeThrough(ds);
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }

  async function unzip(arrayBuffer) {
    const u8 = new Uint8Array(arrayBuffer);
    const dv = new DataView(arrayBuffer);
    let eocd = -1;
    const minOff = Math.max(0, u8.length - 65557);
    for (let i = u8.length - 22; i >= minOff; i--) {
      if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error("File .zip không hợp lệ.");
    const total = dv.getUint16(eocd + 10, true);
    const cdSize = dv.getUint32(eocd + 12, true);
    let off = dv.getUint32(eocd + 16, true);
    const end = off + cdSize;
    const dec = new TextDecoder("utf-8");
    const entries = [];
    for (let k = 0; k < total && off + 46 <= end; k++) {
      if (dv.getUint32(off, true) !== 0x02014b50) break;
      const method = dv.getUint16(off + 10, true);
      const compSize = dv.getUint32(off + 20, true);
      const nameLen = dv.getUint16(off + 28, true);
      const extraLen = dv.getUint16(off + 30, true);
      const cmtLen = dv.getUint16(off + 32, true);
      const localOff = dv.getUint32(off + 42, true);
      const name = dec.decode(u8.subarray(off + 46, off + 46 + nameLen)).replace(/\\/g, "/");
      off += 46 + nameLen + extraLen + cmtLen;
      if (!name || name.endsWith("/")) continue;
      if (dv.getUint32(localOff, true) !== 0x04034b50) continue;
      const lName = dv.getUint16(localOff + 26, true);
      const lExtra = dv.getUint16(localOff + 28, true);
      const dataStart = localOff + 30 + lName + lExtra;
      const raw = u8.subarray(dataStart, dataStart + compSize);
      let bytes;
      if (method === 0) bytes = raw;
      else if (method === 8) bytes = await inflateRaw(raw);
      else continue;
      entries.push({ path: name, blob: new Blob([bytes], { type: mimeFor(name) }) });
    }
    return entries;
  }

  // ---- Media URL hydration
  function emptyRecord(projectId) {
    return {
      projectId,
      importedAt: 0,
      sourceName: "",
      meta: { narration: null, mixInfo: null, checks: null, h3Prompts: {}, clipModes: {} },
      blobs: {
        stills: {}, sheets: {}, clipVideos: {}, clipAudios: {}, scores: {},
        narrationAudio: null, mixAudio: null, finalVideo: null,
      },
    };
  }

  function revokeLive(pid) {
    const cur = liveCache[pid];
    if (cur && cur._urls) cur._urls.forEach((u) => { try { URL.revokeObjectURL(u); } catch (e) {} });
    delete liveCache[pid];
  }

  function hydrateRecord(rec) {
    const pid = rec.projectId;
    revokeLive(pid);
    rawRecords[pid] = rec;
    const urls = [];
    const mk = (blob) => {
      if (!blob) return null;
      const u = URL.createObjectURL(blob);
      urls.push(u);
      return u;
    };
    const b = rec.blobs || {};
    const m = rec.meta || {};
    const stills = {}, sheets = {}, clips = {}, scores = {};
    Object.keys(b.stills || {}).forEach((k) => { stills[k] = mk(b.stills[k]); });
    Object.keys(b.sheets || {}).forEach((k) => { sheets[k] = mk(b.sheets[k]); });
    const clipIds = new Set([...Object.keys(b.clipVideos || {}), ...Object.keys(b.clipAudios || {})]);
    clipIds.forEach((k) => {
      clips[k] = {
        video: mk((b.clipVideos || {})[k]),
        audio: mk((b.clipAudios || {})[k]),
        mode: (m.clipModes || {})[k] || "",
        prompt: (m.h3Prompts || {})[k] || null,
      };
    });
    Object.keys(b.scores || {}).forEach((k) => { scores[k] = mk(b.scores[k]); });
    const live = {
      _urls: urls,
      importedAt: rec.importedAt || 0,
      sourceName: rec.sourceName || "",
      stills,
      sheets,
      clips,
      scores,
      narrationAudio: mk(b.narrationAudio),
      mixAudio: mk(b.mixAudio),
      finalVideo: mk(b.finalVideo),
      narration: m.narration || null,
      mixInfo: m.mixInfo || null,
      checks: m.checks || null,
      h3Prompts: m.h3Prompts || {},
      counts: {
        stills: Object.keys(stills).length,
        sheets: Object.keys(sheets).length,
        clips: Object.keys(clips).filter((k) => clips[k].video).length,
        scores: Object.keys(scores).length,
        hasNarration: !!(m.narration || b.narrationAudio),
        hasMix: !!(m.mixInfo || b.mixAudio),
        hasFinal: !!b.finalVideo,
        hasChecks: !!m.checks,
      },
    };
    liveCache[pid] = live;
    return live;
  }

  A.media = function (pid) {
    pid = pid || A.state.projectId;
    return liveCache[pid] || {
      importedAt: 0, sourceName: "", stills: {}, sheets: {}, clips: {}, scores: {},
      narrationAudio: null, mixAudio: null, finalVideo: null,
      narration: null, mixInfo: null, checks: null, h3Prompts: {},
      counts: { stills: 0, sheets: 0, clips: 0, scores: 0, hasNarration: false, hasMix: false, hasFinal: false, hasChecks: false },
    };
  };

  A.hasMedia = function (pid) {
    const c = A.media(pid).counts;
    return c.stills + c.sheets + c.clips + c.scores > 0 || c.hasNarration || c.hasMix || c.hasFinal || c.hasChecks;
  };

  // Find a loaded clip matching a shot or sequence unit
  A.clipFor = function (p, shotOrUnit) {
    const med = A.media(p && p.id);
    if (!shotOrUnit) return null;
    if (med.clips[shotOrUnit.id] && med.clips[shotOrUnit.id].video) return { id: shotOrUnit.id, ...med.clips[shotOrUnit.id] };
    // If looking up a single shot inside a sequence clip (e.g. L08 inside S07-09), return the parent sequence clip + offset
    if (p && p.units) {
      for (const u of p.units) {
        if (u.members && med.clips[u.id] && med.clips[u.id].video) {
          const hit = u.members.find((m) => m.id === shotOrUnit.id);
          if (hit) return { id: u.id, offset: hit.start - u.start, ...med.clips[u.id] };
        }
      }
    }
    return null;
  };

  A.stillFor = function (p, shot) {
    const med = A.media(p && p.id);
    if (!shot) return null;
    return med.stills[shot.stillId] || med.stills[shot.id] || null;
  };

  // ---- Build & export bundle for molab_clips_A.py
  function parseTargets(str, p) {
    const out = { shots: [], sheets: [], all: false };
    const s = String(str || "").trim();
    if (!s || /cả phim/i.test(s)) { out.all = true; return out; }
    const mSheet = s.match(/bảng nhân vật\s*:\s*(.+)/i);
    if (mSheet) {
      const name = mSheet[1].trim().toLowerCase();
      const ch = (p.characters || []).find((c) => c.id.toLowerCase() === name || c.name.toLowerCase() === name);
      if (ch) out.sheets.push(ch.id);
      return out;
    }
    s.split(/[,;\s]+/).map((x) => x.trim()).filter(Boolean).forEach((tok) => {
      const up = tok.toUpperCase();
      if (/^(L|S)\d+[A-F]?(-\d+[A-F]?)?$/.test(up)) out.shots.push(up);
      else if (/^\d+[A-F]?$/.test(up)) out.shots.push("L" + up.padStart(2, "0"));
      else {
        const ch = (p.characters || []).find((c) => c.id.toLowerCase() === tok.toLowerCase());
        if (ch) out.sheets.push(ch.id);
      }
    });
    return out;
  }

  A.buildMolabBundle = function (pid) {
    const p = A.project(pid || A.state.projectId);
    const jobs = A.jobsOf(p.id);
    const shotById = p.shotById || {};
    const unitById = Object.fromEntries((p.units || []).map((u) => [u.id, u]));
    const stillSet = new Set();
    const sheetSet = new Set();
    const clipSet = new Set();
    const dirSet = new Set();
    const scoreSet = new Set();
    let wantAllStills = false, wantAllClips = false, wantNarration = false, wantMix = false, wantRender = false;

    const addStillForUnit = (id) => {
      const u = unitById[id];
      if (u && u.members) {
        u.members.forEach((m) => stillSet.add(m.stillId || m.id));
        return;
      }
      const sh = shotById[id];
      stillSet.add(sh ? (sh.stillId || sh.id) : id);
    };

    jobs.forEach((j) => {
      const t = parseTargets(j.target, p);
      if (j.kind === "narration") wantNarration = true;
      else if (j.kind === "mix") wantMix = true;
      else if (j.kind === "score") (String(j.target).match(/\d+/g) || []).forEach((x) => scoreSet.add(+x));
      else if (j.kind === "render" || j.kind === "checks") wantRender = true;
      else if (j.kind === "still") {
        if (t.all) wantAllStills = true;
        t.shots.forEach((id) => addStillForUnit(id));
        t.sheets.forEach((cid) => sheetSet.add(cid));
      } else if (j.kind === "clip") {
        if (t.all) wantAllClips = true;
        t.shots.forEach((id) => { clipSet.add(id); addStillForUnit(id); });
      } else if (j.kind === "director") {
        t.shots.forEach((id) => { dirSet.add(id); addStillForUnit(id); });
      }
    });

    // Also include shots marked "redo" (Làm lại) if no explicit clip jobs were added yet
    const redoShots = Object.keys(p.shotNotes || {}).filter((id) => (p.shotNotes[id] || {}).review === "redo");
    redoShots.forEach((id) => {
      clipSet.add(id);
      addStillForUnit(id);
    });

    // Build clean serializable shotNotes (only non-empty entries)
    const shotNotes = {};
    Object.keys(p.shotNotes || {}).forEach((id) => {
      const n = p.shotNotes[id];
      if (n && (n.review || (n.note && n.note.trim()))) {
        shotNotes[id] = { review: n.review || "", note: (n.note || "").trim() };
      }
    });

    return {
      schema: "avp.molab.bundle.v1",
      exportedAt: new Date().toISOString(),
      project: {
        id: p.id,
        code: p.code,
        title: p.title,
        titleEn: p.titleEn || p.title,
        subtitle: p.subtitle || "",
        titleAfterLine: p.titleAfterLine || 0,
        dissolveInto: p.dissolveInto || null,
        production: A.production ? A.production(p) : (p.production || {}),
        sections: p.sections || [],
        style: p.style || {},
        characters: (p.characters || []).map((c) => ({ id: c.id, name: c.name, role: c.role || "", prompt: c.prompt || "" })),
      },
      settings: Object.assign({}, p.settings),
      lines: p.lines.map((ln) => ({
        sec: ln.sec,
        text: ln.text,
        voice: ln.voice,
        pause: +ln.pause || 0,
        int: +ln.int || 3,
        sfx: Array.isArray(ln.sfx) ? ln.sfx.slice() : [],
        shots: Array.isArray(ln.shots) && ln.shots.length
          ? ln.shots.map((sh) => ({ phrase: sh.phrase == null ? null : sh.phrase, picture: sh.picture || "", motion: sh.motion || "" }))
          : [],
      })),
      shotNotes,
      jobs: jobs.map((j) => ({ id: j.id, kind: j.kind, target: j.target, note: j.note || "" })),
      testPlan: {
        wantNarration: wantNarration || jobs.length > 0 || redoShots.length > 0,
        wantAllStills,
        stillIds: [...stillSet],
        sheetIds: [...sheetSet],
        wantAllClips,
        clipIds: [...clipSet],
        directorIds: [...dirSet],
        scoreIds: [...scoreSet].sort((a, b) => a - b),
        wantMix,
        wantRender,
        wantUpscale: wantRender && p.settings.finish === "sr",
      },
    };
  };

  A.exportMolabBundle = function (pid) {
    const bundle = A.buildMolabBundle(pid);
    const filename = (bundle.project.code || "AVP") + "_gui_molab.json";
    const blob = new Blob([JSON.stringify(bundle, null, 2)], { type: "application/json" });
    const a = A.h("a", { href: URL.createObjectURL(blob), download: filename });
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    const tp = bundle.testPlan;
    const parts = [];
    if (tp.stillIds.length) parts.push(tp.stillIds.length + " tranh");
    if (tp.clipIds.length) parts.push(tp.clipIds.length + " clip");
    if (tp.wantMix) parts.push("trộn âm");
    if (tp.wantRender) parts.push("dựng phim");
    A.toast("Đã xuất " + filename + (parts.length ? " (" + parts.join(", ") + ")" : "") + ". Thả file này vào ô 0b trên molab.");
    return bundle;
  };

  // ---- Import results from molab (.zip, folder, or individual files)
  A.importMolabFiles = async function (fileList, pid) {
    pid = pid || A.state.projectId;
    const files = Array.from(fileList || []);
    if (!files.length) return { ok: false, msg: "Chưa chọn file nào." };

    const entries = [];
    const errors = [];
    for (const f of files) {
      if (/\.zip$/i.test(f.name)) {
        try {
          const buf = await f.arrayBuffer();
          const zEntries = await unzip(buf);
          zEntries.forEach((e) => entries.push(e));
        } catch (err) {
          errors.push(f.name + ": " + err.message);
        }
      } else {
        const rel = (f.webkitRelativePath || f.name).replace(/\\/g, "/");
        entries.push({ path: rel, blob: f });
      }
    }
    if (!entries.length) {
      const msg = errors.length ? errors.join("; ") : "Không tìm thấy file hợp lệ trong gói đã chọn.";
      A.toast(msg);
      return { ok: false, msg };
    }

    const byPath = new Map();
    entries.forEach((e) => {
      const norm = e.path.replace(/^\.?\//, "");
      byPath.set(norm.toLowerCase(), e);
      // Also index without leading top folder (when user picks an unzipped folder like avp_full/...)
      const slash = norm.indexOf("/");
      if (slash > 0) {
        const sub = norm.slice(slash + 1);
        if (!byPath.has(sub.toLowerCase())) byPath.set(sub.toLowerCase(), e);
      }
    });

    const base = rawRecords[pid] ? rawRecords[pid] : emptyRecord(pid);
    const rec = {
      projectId: pid,
      importedAt: Date.now(),
      sourceName: files.length === 1 ? files[0].name : files.length + " file từ molab",
      meta: {
        narration: base.meta.narration || null,
        mixInfo: base.meta.mixInfo || null,
        checks: base.meta.checks || null,
        h3Prompts: Object.assign({}, base.meta.h3Prompts || {}),
        clipModes: Object.assign({}, base.meta.clipModes || {}),
      },
      blobs: {
        stills: Object.assign({}, base.blobs.stills || {}),
        sheets: Object.assign({}, base.blobs.sheets || {}),
        clipVideos: Object.assign({}, base.blobs.clipVideos || {}),
        clipAudios: Object.assign({}, base.blobs.clipAudios || {}),
        scores: Object.assign({}, base.blobs.scores || {}),
        narrationAudio: base.blobs.narrationAudio || null,
        mixAudio: base.blobs.mixAudio || null,
        finalVideo: base.blobs.finalVideo || null,
      },
    };

    const readJsonEntry = async (e) => {
      try { return JSON.parse(await e.blob.text()); } catch (err) { return null; }
    };

    const used = new Set();
    let addedStills = 0, addedSheets = 0, addedClips = 0, addedAudio = 0, addedJson = 0;

    // 1. Prefer manifest.json if present (generated by molab_clips_A.py Frontend results zip)
    const mfEntry = byPath.get("manifest.json");
    if (mfEntry) {
      const mf = await readJsonEntry(mfEntry);
      used.add(mfEntry);
      if (mf && mf.schema === "avp.molab.results.v1") {
        const lookup = (rel) => rel ? byPath.get(String(rel).replace(/^\.?\//, "").toLowerCase()) : null;
        if (mf.narration) {
          const ne = lookup(mf.narration);
          if (ne) {
            const j = await readJsonEntry(ne);
            if (j) { rec.meta.narration = j; A.setTiming(j); addedJson++; }
            used.add(ne);
          }
        }
        if (mf.narrationAudio) {
          const ae = lookup(mf.narrationAudio);
          if (ae) { rec.blobs.narrationAudio = ae.blob; addedAudio++; used.add(ae); }
        }
        if (mf.mixAudio) {
          const me = lookup(mf.mixAudio);
          if (me) { rec.blobs.mixAudio = me.blob; addedAudio++; used.add(me); }
        }
        if (mf.mixInfo) rec.meta.mixInfo = mf.mixInfo;
        if (mf.checks) { rec.meta.checks = mf.checks; addedJson++; }
        if (mf.h3Prompts && typeof mf.h3Prompts === "object") {
          Object.assign(rec.meta.h3Prompts, mf.h3Prompts);
          addedJson++;
        }
        if (mf.finalVideo) {
          const fe = lookup(mf.finalVideo);
          if (fe) { rec.blobs.finalVideo = fe.blob; addedClips++; used.add(fe); }
        }
        Object.keys(mf.stills || {}).forEach((id) => {
          const e = lookup(mf.stills[id]);
          if (e) { rec.blobs.stills[id] = e.blob; addedStills++; used.add(e); }
        });
        Object.keys(mf.sheets || {}).forEach((cid) => {
          const e = lookup(mf.sheets[cid]);
          if (e) { rec.blobs.sheets[cid] = e.blob; addedSheets++; used.add(e); }
        });
        Object.keys(mf.clips || {}).forEach((uid) => {
          const info = mf.clips[uid] || {};
          if (info.video) {
            const ve = lookup(info.video);
            if (ve) { rec.blobs.clipVideos[uid] = ve.blob; addedClips++; used.add(ve); }
          }
          if (info.audio) {
            const ae = lookup(info.audio);
            if (ae) { rec.blobs.clipAudios[uid] = ae.blob; used.add(ae); }
          }
          if (info.mode) rec.meta.clipModes[uid] = info.mode;
          if (info.prompt) rec.meta.h3Prompts[uid] = info.prompt;
        });
        Object.keys(mf.scores || {}).forEach((secId) => {
          const se = lookup(mf.scores[secId]);
          if (se) { rec.blobs.scores[String(secId)] = se.blob; addedAudio++; used.add(se); }
        });
      }
    }

    // 2. Pattern matching fallback for raw zips (stills_logs.zip, clips.zip) or loose files/folders
    for (const e of entries) {
      if (used.has(e)) continue;
      const p = e.path.replace(/^\.?\//, "");
      const low = p.toLowerCase();
      const baseName = p.split("/").pop();
      const baseLow = baseName.toLowerCase();

      if (baseLow === "narration.json" || baseLow === "narration_voxcpm.json") {
        const j = await readJsonEntry(e);
        if (j && Array.isArray(j.timeline)) {
          rec.meta.narration = j;
          A.setTiming(j);
          addedJson++;
        }
      } else if (baseLow === "checks.json") {
        const j = await readJsonEntry(e);
        if (j && Array.isArray(j.rows)) { rec.meta.checks = j; addedJson++; }
      } else if (baseLow === "h3_prompts.json") {
        const j = await readJsonEntry(e);
        if (j && typeof j === "object") { Object.assign(rec.meta.h3Prompts, j); addedJson++; }
      } else if (baseLow === "mix.json") {
        const j = await readJsonEntry(e);
        if (j && j.loudness) { rec.meta.mixInfo = j; addedJson++; }
      } else if (/^sheet_([a-z0-9]+)(?:_[a-f0-9]+)?\.(png|jpe?g|webp)$/i.test(baseName)) {
        const m = baseName.match(/^sheet_([a-z0-9]+)/i);
        rec.blobs.sheets[m[1].toLowerCase()] = e.blob;
        addedSheets++;
      } else if (/(?:^|\/)sheets\/([a-z0-9]+)\.(png|jpe?g|webp)$/i.test(low)) {
        const m = low.match(/sheets\/([a-z0-9]+)\./i);
        rec.blobs.sheets[m[1].toLowerCase()] = e.blob;
        addedSheets++;
      } else if (/^(L\d+[a-f]?)(?:_[a-f0-9]+)?\.(png|jpe?g|webp)$/i.test(baseName)) {
        const m = baseName.match(/^(L\d+[a-f]?)/i);
        const sid = m[1][0].toUpperCase() + m[1].slice(1);
        rec.blobs.stills[sid] = e.blob;
        addedStills++;
      } else if (!baseLow.endsWith(".part.mp4") && /^((?:L|S)\d+[a-f]?(?:-\d+[a-f]?)?)(?:_p0_.*)?\.mp4$/i.test(baseName)) {
        const m = baseName.match(/^((?:L|S)\d+[a-f]?(?:-\d+[a-f]?)?)/i);
        const uid = m[1][0].toUpperCase() + m[1].slice(1);
        rec.blobs.clipVideos[uid] = e.blob;
        addedClips++;
      } else if (/^((?:L|S)\d+[a-f]?(?:-\d+[a-f]?)?)(?:_p0_.*)?\.(wav|m4a|mp3|ogg)$/i.test(baseName)) {
        const m = baseName.match(/^((?:L|S)\d+[a-f]?(?:-\d+[a-f]?)?)/i);
        const uid = m[1][0].toUpperCase() + m[1].slice(1);
        rec.blobs.clipAudios[uid] = e.blob;
      } else if (/^sec(\d+)(?:_[a-f0-9]+)?(?:\.preview)?\.(wav|m4a|mp3|ogg)$/i.test(baseName)) {
        const m = baseName.match(/^sec(\d+)/i);
        rec.blobs.scores[m[1]] = e.blob;
        addedAudio++;
      } else if (/^(?:narration|narration_voxcpm|voice)(?:_preview)?\.(wav|m4a|mp3|ogg)$/i.test(baseName)) {
        rec.blobs.narrationAudio = e.blob;
        addedAudio++;
      } else if (/^mix(?:_preview)?\.(wav|m4a|mp3|ogg)$/i.test(baseName)) {
        rec.blobs.mixAudio = e.blob;
        addedAudio++;
      } else if (/^(?:preview_540p|final.*)\.mp4$/i.test(baseName)) {
        rec.blobs.finalVideo = e.blob;
        addedClips++;
      }
    }

    hydrateRecord(rec);
    await dbPut(rec);

    const bits = [];
    if (addedStills) bits.push(addedStills + " tranh");
    if (addedSheets) bits.push(addedSheets + " bảng nhân vật");
    if (addedClips) bits.push(addedClips + " video");
    if (addedAudio) bits.push(addedAudio + " âm thanh");
    if (addedJson) bits.push(addedJson + " dữ liệu JSON");
    const msg = bits.length
      ? "Đã nạp từ molab: " + bits.join(", ") + "."
      : (errors.length ? errors.join("; ") : "Không nhận diện được tranh/clip/JSON nào trong các file đã chọn.");
    A.toast(msg);
    if (typeof A.render === "function") A.render();
    return { ok: bits.length > 0, msg, counts: A.media(pid).counts };
  };

  A.clearMedia = async function (pid) {
    pid = pid || A.state.projectId;
    revokeLive(pid);
    delete rawRecords[pid];
    await dbDelete(pid);
    A.toast("Đã xóa kết quả molab đã nạp cho phim này.");
    if (typeof A.render === "function") A.render();
  };

  // ---- Helper UI picker to import zip/files or folder from any view
  A.pickMolabResults = function (opts) {
    opts = opts || {};
    const inp = A.h("input", {
      type: "file",
      multiple: true,
      accept: opts.folder ? undefined : ".zip,.json,.png,.jpg,.jpeg,.webp,.mp4,.wav,.m4a,.mp3,.ogg",
      style: { display: "none" },
      onchange: async (e) => {
        if (e.target.files && e.target.files.length) {
          A.toast("Đang đọc gói kết quả từ molab...");
          await A.importMolabFiles(e.target.files);
        }
        inp.remove();
      },
    });
    if (opts.folder) { inp.webkitdirectory = true; inp.directory = true; }
    document.body.appendChild(inp);
    inp.click();
  };

  // ---- Quick test presets for Queue
  A.queueTestPreset = function (ids, note) {
    const p = A.project();
    const list = (ids && ids.length ? ids : A.testShots(p)).filter((id) => p.shotById[id]);
    if (!list.length) { A.toast("Phim này chưa có cảnh phù hợp để xếp hàng thử."); return; }
    const target = list.join(", ");
    // a clip job already brings its start frame along; a still job is only needed where no picture exists yet,
    // otherwise an approved picture would be drawn again
    const bare = list.filter((id) => !A.stillFor(p, p.shotById[id]));
    if (bare.length) A.queue("still", bare.join(", "), note || "Tranh khởi đầu cho gói thử nhanh");
    A.queue("clip", target, note || "Tạo clip thử nghiệm trên molab");
    A.toast("Đã xếp hàng thử " + list.length + " cảnh (" + target + ").");
    A.render();
  };

  A.queueRedoShots = function () {
    const p = A.project();
    const ids = Object.keys(p.shotNotes || {}).filter((id) => (p.shotNotes[id] || {}).review === "redo");
    if (!ids.length) { A.toast("Chưa có cảnh nào được đánh dấu \"Làm lại\"."); return; }
    const target = ids.join(", ");
    A.queue("clip", target, "Tạo lại clip theo đánh dấu Làm lại");
    A.toast("Đã xếp hàng " + ids.length + " cảnh đánh dấu Làm lại.");
    A.render();
  };

  // ---- Wire AVP.backend adapter to the molab file-sync bridge
  A.backend = {
    mode: "molab-file",
    get connected() { return A.hasMedia(); },
    get name() {
      const c = A.media().counts;
      if (!A.hasMedia()) return "molab (đồng bộ file)";
      const bits = [];
      if (c.stills) bits.push(c.stills + " tranh");
      if (c.clips) bits.push(c.clips + " clip");
      if (c.hasNarration) bits.push("giọng đọc");
      if (c.hasMix) bits.push("bản trộn");
      return "molab: " + (bits.slice(0, 2).join(" · ") || "đã nạp");
    },
    get detail() {
      const m = A.media();
      if (!A.hasMedia()) return "Đồng bộ với molab qua gói file: xuất *_gui_molab.json để chạy trên molab, rồi nạp *_ket_qua_frontend.zip về đây.";
      return "Đã nạp kết quả từ " + (m.sourceName || "molab") + " lúc " + new Date(m.importedAt).toLocaleString("vi-VN") + ".";
    },
    async status() {
      const m = A.media();
      return { connected: A.hasMedia(), mode: "molab-file", counts: m.counts, importedAt: m.importedAt };
    },
    async submit(job) {
      return { queued: true, mode: "molab-file", job };
    },
    async assets(projectId) {
      return A.media(projectId);
    },
  };

  // Hydrate persisted media from IndexedDB on startup
  dbGetAll().then((records) => {
    if (!records || !records.length) return;
    records.forEach((rec) => {
      hydrateRecord(rec);
      if (rec.meta && rec.meta.narration) {
        const cur = A.state.overrides[rec.projectId];
        if (!cur || !cur.timing) {
          const prevId = A.state.projectId;
          A.state.projectId = rec.projectId;
          A.setTiming(rec.meta.narration);
          A.state.projectId = prevId;
        }
      }
    });
    if (typeof A.render === "function") A.render();
  });

  // Expose zip helper for testing
  A._unzip = unzip;
})(window.AVP);

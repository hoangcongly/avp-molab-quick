// views-b.js - the edit page (viewer and timeline), art direction, sound.
(function (A) {
  "use strict";
  const h = A.h, S = A.state, U = A.util;

  // ------------------------------------------------------------------ timeline
  let raf = 0, lastTs = 0, live = null;
  const LAB = 88;                                    // width of the track labels, as in app.css
  function stopMedia() {
    if (!live) return;
    if (live.audio) { try { live.audio.pause(); } catch (e) {} }
    if (live.vidEl) { try { live.vidEl.pause(); } catch (e) {} }
  }
  A.stopPlay = function () { S.playing = false; cancelAnimationFrame(raf); raf = 0; stopMedia(); };
  const shotAt = (p, t) => { let r = p.shots[0]; for (const s of p.shots) { if (s.start <= t) r = s; else break; } return r; };
  const lineAt = (p, t) => p.timeline.find((s) => t >= s.start && t < s.end);
  function syncAudioTo(t, playNow) {
    if (!live || !live.audio || !live.audioSrc) return;
    const a = live.audio;
    a.playbackRate = S.speed || 1;
    if (Math.abs((a.currentTime || 0) - t) > 0.22 || !S.playing) {
      try { a.currentTime = Math.max(0, Math.min(a.duration || t, t)); } catch (e) {}
    }
    if (playNow && a.paused) { a.play().catch(() => {}); }
  }
  function syncVideoTo(s, t, playNow) {
    if (!live || !live.vidEl || !live.vidClip) return;
    const v = live.vidEl;
    const rel = Math.max(0, (t - s.start) + (live.vidClip.offset || 0));
    v.playbackRate = S.speed || 1;
    v.muted = !!live.audioSrc;
    if (Math.abs((v.currentTime || 0) - rel) > 0.25 || !S.playing) {
      try { v.currentTime = Math.min(v.duration || rel, rel); } catch (e) {}
    }
    if (playNow && v.paused) { v.play().catch(() => {}); }
    else if (!playNow && !v.paused) { try { v.pause(); } catch (e) {} }
  }
  function sync(force) {
    if (!live) return;
    const p = live.p, t = S.t, z = S.zoom, x = LAB + t * z;
    live.head.style.left = x + "px";
    live.tc.textContent = live.tcode.textContent = A.tc(t, true);
    const s = shotAt(p, t), seg = lineAt(p, t);
    if (force || s !== live.shot) {
      live.shot = s;
      const clip = A.clipFor(p, s);
      if (clip && clip.video) {
        const sameSrc = live.vidEl && live.vidClip && live.vidClip.video === clip.video;
        if (!sameSrc) {
          const v = h("video", { src: clip.video, playsInline: true, preload: "auto", muted: !!live.audioSrc });
          live.vidEl = v;
          live.vidClip = clip;
          live.frame.replaceChildren(h("div.frame.media.big", v, h("span.frame-badge.vid", clip.id)));
        } else {
          live.vidClip = clip;
        }
        syncVideoTo(s, t, S.playing);
      } else {
        if (live.vidEl) { try { live.vidEl.pause(); } catch (e) {} }
        live.vidEl = null; live.vidClip = null;
        live.frame.replaceChildren(U.frameOf(p, s, { cls: "big" }));
      }
      const ln = p.lines[s.line];
      live.now.replaceChildren(
        h("div.row", { style: { gap: "10px" } }, U.secChip(p, s.sec), h("span.dim", A.dur(s.dur)), A.dots(s.int),
          clip && clip.video ? h("span.chip.open", clip.run === "local" ? "clip đã chỉnh trên máy" : "có clip") : h("span.dim", A.stillFor(p, s) ? "mới có tranh" : "chưa có hình")),
        h("h3", "Cảnh " + s.id + " · câu " + (s.line + 1)),
        h("div.quote", ln.text),
        h("label.field", "Chuyển động"), h("div.muted", s.motion || "Chưa mô tả chuyển động."),
        h("div.row", { style: { marginTop: "12px" } },
          A.btn("Chỉnh clip", { onclick: () => { A.stopPlay(); S.sel = s.id; S.insTab = "clip"; A.render(); } }),
          A.btn("Chỉnh tranh", { onclick: () => { A.stopPlay(); S.sel = s.id; S.insTab = "still"; A.render(); } }),
          A.btn("Lời tả và ghi chú", { kind: "ghost", onclick: () => { A.stopPlay(); S.sel = s.id; S.insTab = "text"; A.render(); } })));
      if (live.onEl) live.onEl.classList.remove("on");
      live.onEl = live.clipEls[s.id]; if (live.onEl) live.onEl.classList.add("on");
    } else if (live.vidEl) {
      syncVideoTo(s, t, S.playing);
    }
    const txt = seg ? p.lines[seg.i].text : "";
    if (txt !== live.subTxt) { live.subTxt = txt; live.sub.textContent = txt; }
    if (S.playing) {
      const w = live.wrap, rel = x - w.scrollLeft;
      if (rel > w.clientWidth - 80 || rel < LAB) w.scrollLeft = Math.max(0, x - 160);
    }
  }
  function loop(ts) {
    if (!S.playing || !live) return;
    if (live.audio && live.audioSrc && !live.audio.paused && !live.audio.ended) {
      S.t = live.audio.currentTime;
    } else {
      S.t += ((ts - lastTs) / 1000) * (S.speed || 1);
    }
    lastTs = ts;
    if (S.t >= live.p.total) { S.t = live.p.total; A.stopPlay(); live.playBtn(); }
    sync(false);
    if (S.playing) raf = requestAnimationFrame(loop);
  }
  A.togglePlay = function () {
    if (!live) return;
    if (S.playing) A.stopPlay();
    else {
      if (S.t >= live.p.total - 0.05) S.t = 0;
      S.playing = true; lastTs = performance.now();
      syncAudioTo(S.t, true);
      if (live.shot) syncVideoTo(live.shot, S.t, true);
      raf = requestAnimationFrame(loop);
    }
    live.playBtn();
  };
  A.seek = function (t) {
    if (!live) return;
    S.t = Math.max(0, Math.min(live.p.total, t));
    syncAudioTo(S.t, S.playing);
    sync(false);
  };
  A.stepShot = function (d) {
    if (!live) return;
    const k = live.p.shots.indexOf(shotAt(live.p, S.t)), n = live.p.shots[Math.max(0, Math.min(live.p.shots.length - 1, k + d))];
    A.seek(n.start + 0.001);
  };
  A.views.timeline = function (p) {
    if (!p.shots.length) { live = null; return h("div.view", A.empty("timeline", p.title + " chưa có cảnh nào", "Bàn dựng hiện ra khi kịch bản có câu và cảnh.", A.btn("Viết kịch bản", { kind: "primary", onclick: () => A.go("script") }))); }
    const on = A.store && A.store.on, cutJob = on ? A.jobFor("assemble") : null;
    const med = A.media(p.id);
    const tracks = [];
    if (med.mixAudio) tracks.push(["mix", "Bản trộn"]);
    if (med.narrationAudio) tracks.push(["narr", "Giọng kể"]);
    if (tracks.length) tracks.push(["mute", "Tắt tiếng"]);
    if (!S.audioTrack || !tracks.some((x) => x[0] === S.audioTrack)) S.audioTrack = tracks.length ? tracks[0][0] : "mute";
    const audioSrc = S.audioTrack === "mix" ? med.mixAudio : S.audioTrack === "narr" ? med.narrationAudio : null;
    const audio = audioSrc ? h("audio", { src: audioSrc, preload: "auto", style: { display: "none" } }) : null;
    const z = S.zoom, W = p.total * z, px = (t) => t * z + "px";
    const frame = h("div"), sub = h("div.sub"), tcode = h("div.tcode"), tc = h("span.tc"), now = h("div.now");
    const play = h("span");
    const playBtn = () => play.replaceChildren(A.btn(S.playing ? "Dừng" : "Xem thử", { kind: "primary", icon: S.playing ? "pause" : "play", onclick: A.togglePlay }));
    const track = (cls, label, height, kids) => h("div.track." + cls, { style: { height: height + "px", width: W + "px" } },
      h("div.tlab", { style: { height: height + "px" } }, label), kids);
    const clipEls = {};
    const ruler = []; for (let t = 0; t < p.total; t += z >= 16 ? 5 : z >= 8 ? 10 : 30) ruler.push(h("span", { style: { left: px(t) } }, A.tc(t)));
    const secs = p.sectionSpans.filter((sp) => sp.lines).map((sp) => h("div.clip", { title: sp.sec.name,
      style: { left: px(sp.start), width: px(sp.end - sp.start - 0.15), "--c": A.secColor(sp.sec.id) }, onclick: (e) => { e.stopPropagation(); A.seek(sp.start + 0.01); } }, sp.sec.name));
    const pics = p.shots.map((s) => {
      const hasClip = !!A.clipFor(p, s), hasStill = !!A.stillFor(p, s);
      const ed = (p.edits.clips || {})[s.id] || (p.edits.stills || {})[s.stillId];
      const cls = "div.clip" + (s.xfade ? ".x" : "") + (ed ? ".edited" : hasClip ? ".has-clip" : hasStill ? ".has-still" : "");
      return (clipEls[s.id] = h(cls, { title: s.id + " · " + A.dur(s.dur) + (hasClip ? " · đã có clip" : hasStill ? " · đã có tranh" : "") + (s.xfade ? " · vào bằng chuyển mờ" : ""),
        style: { left: px(s.start), width: "calc(" + px(s.dur) + " - 2px)" }, onclick: (e) => { e.stopPropagation(); A.seek(s.start + 0.001); } }, s.id));
    });
    const units = p.settings.staging === "scene" ? p.units.filter((u) => u.members).map((u) => h("div.clip.unit" + (A.clipFor(p, u) ? ".has-clip" : ""), { title: "Phân đoạn " + u.id + " · " + u.members.length + " cảnh · " + A.dur(u.dur),
      style: { left: px(u.start), width: "calc(" + px(u.dur) + " - 2px)" } }, u.id)) : null;
    const voice = p.timeline.map((seg) => { const ln = p.lines[seg.i]; return h("div.clip." + ln.voice, { title: "Câu " + (seg.i + 1) + " · " + A.VOICES[ln.voice].name + " · " + ln.text,
      style: { left: px(seg.start), width: px(seg.end - seg.start) }, onclick: (e) => { e.stopPropagation(); A.seek(seg.start + 0.001); } }, ln.text); });
    const fx = []; p.timeline.forEach((seg) => p.lines[seg.i].sfx.forEach((x, k) => fx.push(h("div.fx", { style: { left: px(seg.start), top: 6 + (k % 2) * 22 + "px" } }, A.sfxName(p, x)))));
    let d = ""; p.timeline.forEach((seg, k) => { const y = 44 - (p.lines[seg.i].int / 5) * 38; d += (k ? " L" : "M") + seg.start * z + " " + y + " L" + seg.end * z + " " + y; });
    const tension = h("div", { html: `<svg width="${W}" height="48" style="display:block"><path d="${d} L${p.total * z} 48 L${p.timeline[0].start * z} 48Z" fill="var(--text)" opacity=".06"/><path d="${d}" fill="none" stroke="var(--text)" stroke-width="1.5" stroke-linejoin="round"/></svg>` });
    const head = h("div.playhead");
    const tl = h("div.tl", { style: { width: W + LAB + "px" }, onclick: (e) => { if (e.target.closest(".tlab")) return; A.seek((e.clientX - tl.getBoundingClientRect().left - LAB) / z); } },
      track("ruler", "", 26, ruler), track("t-sec", "Phần", 32, secs),
      units ? track("t-pic", "Phân đoạn", 30, units) : null,
      track("t-pic", "Hình", 46, pics), track("t-voice", "Giọng kể", 36, voice), track("t-fx", "Hiệu ứng", 56, fx), track("", "Độ căng", 48, tension), head);
    const wrap = h("div.tl-wrap", { "data-keep": "tl" }, tl);
    live = { p, head, tc, tcode, frame, sub, now, wrap, clipEls, shot: null, subTxt: null, onEl: null, playBtn, audio, audioSrc, vidEl: null, vidClip: null };
    playBtn(); A.after(() => { sync(true); if (S.t > 0) wrap.scrollLeft = Math.max(0, S.t * z - 200); });
    const hint = (audioSrc ? "Đang phát " + (S.audioTrack === "mix" ? (med.mixLocal ? "bản trộn lại trên máy" : "bản trộn") : "giọng kể") + ". "
      : med.counts.clips ? "Chưa có giọng kể hay bản trộn: cảnh có clip phát tiếng của clip. " : "Chưa có âm thanh. ") +
      "Phím cách: chạy hoặc dừng. Mũi tên trái, phải: đổi cảnh. Vạch dưới mỗi ô hình: xám là có tranh, xanh là có clip, màu của phim là đã chỉnh trên máy.";
    return h("div.view.flush",
      audio,
      h("div.tl-top",
        h("div", h("div.monitor", frame, sub, tcode),
          h("div.transport", play,
            A.btn("", { icon: "back", title: "Cảnh trước (←)", onclick: () => A.stepShot(-1) }),
            h("span", { style: { transform: "scaleX(-1)", display: "inline-flex" } }, A.btn("", { icon: "back", title: "Cảnh sau (→)", onclick: () => A.stepShot(1) })),
            tc, h("span.dim.mono", "/ " + A.tc(p.total)), h("span", { style: { flex: 1 } }),
            tracks.length ? A.seg(tracks, S.audioTrack, (v) => { A.stopPlay(); S.audioTrack = v; A.render(); }) : null,
            A.seg([[1, "1×"], [2, "2×"], [4, "4×"]], S.speed || 1, (v) => { S.speed = v; if (live && live.audio) live.audio.playbackRate = v; if (live && live.vidEl) live.vidEl.playbackRate = v; A.render(); }),
            A.seg([[5, "Xa"], [10, "Vừa"], [22, "Gần"]], S.zoom, (v) => { S.zoom = v; A.save(); A.render(); }),
            on ? A.btn(cutJob ? "Đang dựng…" : "Dựng bản xem thử", { disabled: !!cutJob, title: "Nối mọi cảnh đang dùng thành một file 540p trên máy này (cắt thẳng, có tiếng)", onclick: () => A.roughCut(540) }) : null),
          h("div.dim", { style: { fontSize: "11.5px", marginTop: "8px" } }, hint)),
        now),
      wrap);
  };

  // ------------------------------------------------------------------ art direction
  // Everything here belongs to one film: its look, its palette, its accent in this tool, its people and things.
  const area = (value, rows, onchange, ph) => h("textarea.input", { rows, value: value || "", placeholder: ph || "", onchange: (e) => { onchange(e.target.value.trim()); A.renderSoon(); } });
  const line = (value, onchange, ph) => h("input.input", { value: value || "", placeholder: ph || "", onchange: (e) => { onchange(e.target.value.trim()); A.renderSoon(); } });
  A.field = { area, line };
  A.views.bible = function (p) {
    const uses = (prompt) => p.shots.filter((s) => prompt && A.picText(p, s).includes(prompt)).length;
    const st = p.style || {}, P = A.production(p), med = A.media(p.id), acc = A.filmAccent(p);
    const setStyle = (patch) => A.setFilm({ style: Object.assign({}, p.style || {}, patch) });
    const setList = (key, list) => A.setFilm({ [key]: list });
    const palText = (st.palette || []).map(([n, c]) => n + " " + c).join("\n");
    const readPal = (text) => text.split("\n").map((l) => { const m = l.match(/^(.*?)\s*(#[0-9a-fA-F]{6})\s*$/); return m ? [m[1].trim() || m[2], m[2].toLowerCase()] : null; }).filter(Boolean);
    const person = (c, k, key, list) => h("div.card.pad",
      h("div.char-head", c.color ? h("i.sw", { style: { background: c.color } }) : null,
        h("input.input", { style: { width: "150px", fontWeight: 600 }, value: c.name, onchange: (e) => { setList(key, list.map((x, j) => (j === k ? Object.assign({}, x, { name: e.target.value.trim() || x.name }) : x))); A.renderSoon(); } }),
        key === "characters" ? h("input.input", { style: { flex: 1, minWidth: "120px" }, value: c.role || "", placeholder: "Vai trò trong phim", onchange: (e) => { setList(key, list.map((x, j) => (j === k ? Object.assign({}, x, { role: e.target.value.trim() }) : x))); A.renderSoon(); } }) : null,
        h("span.dim", uses(c.prompt) + " cảnh dùng")),
      key === "characters" && med.sheets[c.id] ? h("img.sheet-img", { src: med.sheets[c.id], alt: c.name }) : null,
      h("label.field", "Lời tả cố định (tiếng Anh), chép nguyên văn vào các cảnh có " + c.name),
      area(c.prompt, 5, (v) => setList(key, list.map((x, j) => (j === k ? Object.assign({}, x, { prompt: v }) : x)))),
      key === "characters" ? h("div.sheet", h("div", { style: { flex: 1 } }, med.sheets[c.id] ? "Đã có bảng nhân vật." : "Chưa có bảng nhân vật. Chế độ video tham chiếu dùng bảng này để giữ mặt và trang phục."),
        A.btn(med.sheets[c.id] ? "Vẽ lại bảng" : "Vẽ bảng", { small: true, onclick: () => A.needMachine("still", "Bảng nhân vật: " + c.name) }), A.where("molab")) : null);
    const adder = (key, list, label) => {
      const name = h("input.input", { placeholder: label + ": tên", style: { width: "200px" } });
      return h("div.row", { style: { padding: "8px 14px 12px" } }, name, A.btn("Thêm " + label.toLowerCase(), { icon: "plus", onclick: () => {
        const n = name.value.trim(); if (!n) return;
        const id = n.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/[^a-z0-9]+/g, "").slice(0, 16) || "x" + list.length;
        setList(key, list.concat([{ id, name: n, role: "", kind: key === "characters" ? "nhân vật" : "đồ vật", color: A.SECTION_COLORS[list.length % 8], prompt: "" }])); A.render(); } }));
    };
    return h("div",
      A.toolbar("Mỹ thuật của " + p.code + " " + p.title + ". Sửa ở đây đi theo file nguồn của phim này và không ảnh hưởng phim khác."),
      h("div.two",
        h("div.card.pad", h("h3", "Phong cách hình ảnh"),
          h("label.field", "Mô tả bằng lời (cho người làm phim)"), area(st.look, 3, (v) => setStyle({ look: v }), "Chất liệu, màu, ánh sáng, cảm giác chung."),
          h("label.field", "Câu tả phong cách cho model vẽ (tiếng Anh, chép vào mọi tranh)"), area(P.style, 6, (v) => A.setProduction({ style: v }), "Ví dụ: Traditional ink-wash and gouache illustration, muted earth palette…"),
          h("label.field", "Câu giữ phong cách khi tranh chuyển động (tiếng Anh, cho model video)"), area(P.videoStyle, 3, (v) => A.setProduction({ videoStyle: v }), "Để trống: notebook dùng câu mặc định của nó."),
          h("label.field", "Chất liệu hình trong kịch bản từng clip (tiếng Anh, vài chữ)"), area((p.production || {}).clipLook, 2, (v) => A.setProduction({ clipLook: v }), "Để trống: lấy phần đầu của câu tả phong cách ở trên. Ví dụ: hand-painted ink-wash and gouache illustration"),
          h("label.field", "Điều phải tránh (bằng lời)"), area(st.avoid, 2, (v) => setStyle({ avoid: v })),
          h("label.field", "Từ khóa loại trừ cho model video (tiếng Anh)"), area(P.negative, 3, (v) => A.setProduction({ negative: v }), "Để trống: notebook dùng danh sách mặc định.")),
        h("div.card.pad", h("h3", "Bảng màu và màu nhận diện"),
          (st.palette || []).length ? h("div.swatches", st.palette.map(([n, c]) => h("div.swatch", h("i", { style: { background: c } }), n, h("em", c)))) : h("div.dim", "Chưa có bảng màu."),
          h("label.field", "Mỗi dòng một màu: tên rồi mã, ví dụ: Chàm #2f4a6b"), area(palText, 6, (v) => setStyle({ palette: readPal(v) })),
          h("label.field", "Màu nhận diện của phim trong xưởng"),
          h("div.row", h("input", { type: "color", value: /^#[0-9a-f]{6}$/i.test(p.accent || "") ? p.accent : acc.accent, onchange: (e) => { A.setFilm({ accent: e.target.value }); A.render(); } }),
            h("span.dim", p.accent ? "tự chọn" : "lấy từ bảng màu của phim"), p.accent ? A.btn("Lấy lại từ bảng màu", { small: true, kind: "ghost", onclick: () => { A.setFilm({ accent: "" }); A.render(); } }) : null),
          h("div.dim", { style: { marginTop: "6px" } }, "Dải màu mảnh dưới thanh trên cùng là bảng màu của phim đang mở; nút chính và vạch đánh dấu lấy màu nhận diện này."))),
      h("h3.sub", "Nhân vật"), h("p.note", "Lời tả của mỗi nhân vật được chép nguyên văn vào các cảnh có họ để hình dáng không đổi. Sửa lời tả ở đây không tự sửa các cảnh đã viết: tìm và sửa trong lời tả tranh của cảnh nếu cần."),
      p.characters.length ? h("div.grid.cols-3", p.characters.map((c, k) => person(c, k, "characters", p.characters))) : h("div.empty", h("div.empty-text", "Phim này chưa khai báo nhân vật nào.")),
      adder("characters", p.characters, "Nhân vật"),
      h("h3.sub", "Đồ vật và bối cảnh lặp lại"), h("p.note", "Những thứ phải giống nhau giữa các cảnh: một tòa thành, một món vũ khí, một con vật."),
      p.props.length ? h("div.grid.cols-3", p.props.map((c, k) => person(c, k, "props", p.props))) : h("div.empty", h("div.empty-text", "Chưa có đồ vật hay bối cảnh lặp lại nào.")),
      adder("props", p.props, "Đồ vật"));
  };

  // ------------------------------------------------------------------ sound
  const MIX_TOOLS = [["voice", "Giọng kể", -24, 12, 0.5, 0, " dB"], ["music", "Nhạc nền", -24, 12, 0.5, 0, " dB"], ["effects", "Tiếng nền và hiệu ứng", -24, 12, 0.5, 0, " dB"],
    ["scene", "Tiếng cảnh của clip", -24, 12, 0.5, 0, " dB"],
    ["musicFade", "Nhạc vào dần", 0, 10, 0.5, 0, " s"], ["target", "Âm lượng đích", -18, -12, 0.5, -14, " LUFS"]];
  let mixDraft = { key: "", recipe: {} };
  A.views.sound = function (p) {
    const byVoice = {}, fxUse = {}, med = A.media(p.id), P = A.production(p), own = p.production || {}, on = A.store && A.store.on;
    p.timeline.forEach((seg) => {
      const ln = p.lines[seg.i]; const v = (byVoice[ln.voice] = byVoice[ln.voice] || { n: 0, t: 0 }); v.n++; v.t += seg.end - seg.start;
      ln.sfx.forEach((x) => (fxUse[x] = fxUse[x] || []).push(seg.start));
    });
    const speak = Object.values(byVoice).reduce((a, b) => a + b.t, 0) || 1;
    const loud = med.mixInfo && med.mixInfo.loudness ? med.mixInfo.loudness : null;
    const n1 = (v) => String(v.toFixed(1)).replace(".", ",");
    const lex = (P.lexicon || []).map((x) => x[0] + " = " + x[1]).join("\n");
    const readLex = (text) => text.split("\n").map((l) => l.split("=").map((x) => x.trim())).filter((x) => x.length === 2 && x[0] && x[1]);
    const briefs = A.scoreBrief(p);
    const localLoud = med.mixLocal && med.mixLocalInfo && med.mixLocalInfo.loudness ? med.mixLocalInfo.loudness : null;
    // ---- a new mix on this machine from the separate tracks of the last molab run
    if (mixDraft.key !== p.id) mixDraft = { key: p.id, recipe: JSON.parse(JSON.stringify((p.edits || {}).mix || {})) };
    const r = mixDraft.recipe, stems = med.stems && med.stems.files, job = on ? A.jobFor("remix") : null;
    // packages made by the current notebook keep the sound of the clips apart from the effects
    const split = !!(stems && stems.scene);
    const tools = MIX_TOOLS.filter((sp) => sp[0] !== "scene" || split).map((sp) => (sp[0] === "effects" && !split ? ["effects", "Tiếng cảnh và hiệu ứng"].concat(sp.slice(2)) : sp));
    const sceneSegs = () => {
      const by = Object.assign({}, p.shotById, Object.fromEntries(p.units.map((u) => [u.id, u])));
      return Object.keys(med.clips).filter((id) => by[id] && med.clips[id].src).map((id) => { const u = by[id], c = med.clips[id];
        return { id, startFrame: Math.round(u.start * 24), frames: Math.max(1, Math.round(u.end * 24) - Math.round(u.start * 24)), video: c.src, audio: c.audioSrc || null,
          int: u.int || (p.lines[u.line] || {}).int || 3 }; });
    };
    const remix = async () => {
      const rec = JSON.parse(JSON.stringify(r)), body = { recipe: rec, stems };
      if (rec.rebuildScene && split) body.scene = { totalFrames: Math.round(p.total * 24), segments: sceneSegs() };
      A.setEdit("mix", null, Object.keys(rec).length ? rec : null);
      try { await A.localJob("remix", body); } catch (e) { A.toast(e.message); }
      A.render();
    };
    const ownFx = own.sfx || [], fxFiles = med.sfxFiles || {};
    const setFx = (list) => A.setProduction({ sfx: list });
    const fxPatch = (k, patch) => setFx(ownFx.map((e, j) => (j === k ? Object.assign({}, e, patch) : e)));
    const fxName = h("input.input", { placeholder: "Tên hiệu ứng, ví dụ: Tiếng chiêng", style: { width: "230px" } });
    const addFx = () => {
      const name = fxName.value.trim(); if (!name) return;
      const id = (name.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 24)) || "fx" + (ownFx.length + 1);
      if (ownFx.some((e) => e.id === id)) { A.toast("Phim này đã có hiệu ứng tên đó."); return; }
      setFx(ownFx.concat([{ id, name, words: "", gain: 0, offset: 0 }])); A.render();
    };
    const fxRow = (e, k) => { const file = fxFiles[e.id];
      return h("tr", h("td", { style: { verticalAlign: "top" } }, h("b", e.name || e.id), h("div.dim", e.id + " · " + ((fxUse[e.id] || []).length) + " lần")),
        h("td", A.field.area(e.words, 2, (v) => fxPatch(k, { words: v }), "Tả tiếng này bằng tiếng Anh để model video cũng tạo tiếng khớp, ví dụ: A bronze gong rings out.")),
        h("td", h("input.input", { type: "number", step: 1, min: -24, max: 12, value: e.gain || 0, title: "Mức so với giọng kể (dB)", style: { width: "64px" }, onchange: (ev) => { fxPatch(k, { gain: Math.max(-24, Math.min(12, +ev.target.value || 0)) }); A.renderSoon(); } })),
        h("td", h("input.input", { type: "number", step: 0.1, min: -3, max: 5, value: e.offset || 0, title: "Lệch so với cuối câu (giây)", style: { width: "64px" }, onchange: (ev) => { fxPatch(k, { offset: Math.max(-3, Math.min(5, +ev.target.value || 0)) }); A.renderSoon(); } })),
        h("td", { style: { verticalAlign: "top" } }, file ? [h("audio.audio-mini", { src: A.mediaUrl(file.src), controls: true }), h("div.dim", A.size(file.size))] : h("div.dim", "chưa có file: chỉ dùng lời tả làm gợi ý tiếng cho model video"),
          on ? h("div.row", { style: { gap: "6px", marginTop: "4px" } },
            A.btn(file ? "Đổi file" : "Chọn file", { small: true, icon: "upload", onclick: () => A.pickFile(".mp3,.wav,.m4a,.ogg,.flac", async (f) => { await A.uploadTo("upload-sfx", f, { id: e.id }); A.toast("Đã nhận " + f.name + ". File đi theo lần xuất nguồn tới."); }) }),
            A.btn("Gỡ", { small: true, kind: "ghost", title: "Bỏ hiệu ứng này khỏi phim (file trên máy cũng bị bỏ)", onclick: async () => { setFx(ownFx.filter((x, j) => j !== k)); if (file) { try { await A.dropLocal("sfx", e.id); } catch (err) { A.toast(err.message); } } A.render(); } })) : null));
    };
    const mixTools = !on ? null : !stems || !stems.voice ? h("div.dim", { style: { marginTop: "10px" } }, "Chưa có các rãnh tiếng riêng (giọng, nhạc, hiệu ứng). Chúng nằm trong gói kết quả sau khi bước âm thanh chạy trên molab; có rồi thì trộn lại được ngay trên máy này.")
      : h("div.tools", h("h4", "Trộn lại từ các rãnh riêng của lần chạy " + med.stems.run), tools.map((sp) => A.slider(r, sp)),
        h("div.checks", A.check(r, "mute_music", "Tắt nhạc"), A.check(r, "mute_effects", split ? "Tắt tiếng nền và hiệu ứng" : "Tắt tiếng cảnh và hiệu ứng"),
          split ? A.check(r, "mute_scene", "Tắt tiếng cảnh") : null,
          split ? A.check(r, "rebuildScene", "Dựng lại tiếng cảnh từ các clip đang dùng") : null,
          A.check(r, "duck", "Nhạc tự lùi khi có giọng kể")),
        h("div.row", { style: { marginTop: "6px" } },
          A.btn(r.musicFile ? "Đổi file nhạc" : "Dùng file nhạc của tôi", { icon: "upload", onclick: () => A.pickFile(".mp3,.wav,.m4a,.ogg,.flac", async (f) => { const res = await A.uploadTo("upload-music", f); r.musicFile = res.src; A.toast("Đã nhận " + f.name + ". Bấm Trộn lại để dùng."); A.render(); }) }),
          r.musicFile ? [h("span.dim", "đang thay nhạc bằng file của bạn"), A.btn("Dùng lại nhạc của molab", { small: true, kind: "ghost", onclick: () => { delete r.musicFile; A.render(); } })] : null),
        h("div.row", { style: { marginTop: "10px" } }, A.btn(job ? "Đang trộn…" : "Trộn lại", { kind: "primary", disabled: !!job, onclick: remix }),
          med.mixLocal ? A.btn("Bỏ bản trộn lại", { kind: "danger", onclick: async () => { mixDraft.key = ""; A.setEdit("mix", null, null); try { await A.dropLocal("mix", "mix"); } catch (e) { A.toast(e.message); } } }) : null, A.where("local")),
        h("div.dim", { style: { marginTop: "6px" } }, split
          ? "Giọng, nhạc, tiếng nền và hiệu ứng là của lần chạy âm thanh gần nhất. Tiếng cảnh thì dựng lại được ngay ở đây từ các clip đang dùng (clip mới nhận về, bản khác được chọn, clip đã chỉnh trên máy): đánh dấu ô ở trên rồi bấm Trộn lại. Mỗi clip được đưa về một mức theo độ căng của cảnh; chỗ nối giữa hai clip là cắt thẳng có làm mềm, không chồng nửa giây như bản của molab."
          : "Các rãnh này là của gói kiểu cũ: tiếng cảnh nằm chung với hiệu ứng, nên clip tạo lại sau đó chưa có tiếng mới ở đây. Chạy bước âm thanh trên molab một lần bằng notebook hiện tại, từ đó tiếng cảnh dựng lại được trên máy này."));
    return h("div",
      h("div.grid.cols-2",
        h("div.card.pad", h("h3", "Giọng kể", h("small", U.optName("voice", p.settings.voice))),
          Object.keys(A.VOICES).filter((v) => byVoice[v]).map((v) => h("div.meter",
            h("div", h("b", A.VOICES[v].name), h("div.dim", { style: { fontSize: "11.5px" } }, A.VOICES[v].hint)),
            h("div.bar", h("i", { style: { width: (byVoice[v].t / speak) * 100 + "%" } })),
            h("div", { style: { textAlign: "right" } }, byVoice[v].n + " câu"))),
          h("div.dim", { style: { marginTop: "8px" } }, "Có lời " + A.dur(speak) + " trên " + A.dur(p.total) + ". Thanh ngang là phần thời gian nói của mỗi cách đọc."),
          med.narrationAudio ? [h("label.field", "Bản đọc gần nhất"), h("audio.audio-bar", { src: med.narrationAudio, controls: true })] : null,
          h("div.two", { style: { background: "none", border: 0, gap: "10px", marginTop: "4px" } },
            h("div", { style: { background: "none" } }, h("label.field", "Giọng Kokoro của phim này"), A.field.line(own.voice, (v) => A.setProduction({ voice: v }), "Để trống: bm_george")),
            h("div", { style: { background: "none" } }, h("label.field", "Mã ngôn ngữ của giọng"), A.field.line(own.voiceLang, (v) => A.setProduction({ voiceLang: v }), "Để trống: b (tiếng Anh giọng Anh)"))),
          h("label.field", "Cách đọc tên riêng, mỗi dòng: từ = cách đọc"), A.field.area(lex, 4, (v) => A.setProduction({ lexicon: readLex(v) }), "Thánh Gióng = Tine Zom"),
          h("div.row", { style: { marginTop: "10px" } }, A.btn("Đọc lại cả phim", { onclick: () => A.needMachine("narration", "Đọc lại cả phim") }), A.where("molab")),
          h("div.dim", { style: { marginTop: "6px" } }, "Sửa câu chữ, cách đọc tên riêng hoặc giọng thì notebook tự đọc lại. Nút này buộc đọc lại khi không sửa gì (với VoxCPM là một lượt đọc khác). Đọc lại làm đổi độ dài từng câu, nên clip của những cảnh đổi độ dài và bản trộn phải làm lại theo.")),
        h("div.card.pad", h("h3", "Bản trộn", h("small", med.mixLocal ? "đang dùng bản trộn lại trên máy này" : loud ? "số đo của lần chạy trên molab" : "đích của bước trộn")),
          h("table.tbl", h("tbody",
            h("tr", h("td", "Âm lượng cả phim"), h("td.num", localLoud ? n1(localLoud.I) + " LUFS, đỉnh " + n1(localLoud.TP) + " dBTP (đo trên máy này)"
              : loud && !med.mixLocal ? n1(loud.I) + " LUFS" : (med.mixLocal && med.mixRecipe ? "đích " + n1(med.mixRecipe.target == null ? -14 : med.mixRecipe.target) + " LUFS" : "đích −14 LUFS"))),
            med.mixLocalInfo && med.mixLocalInfo.sceneRebuilt ? h("tr", h("td", "Tiếng cảnh dựng lại trên máy này"), h("td.num", med.mixLocalInfo.sceneRebuilt + " clip")) : null,
            loud ? h("tr", h("td", "Đỉnh thật và dải động của bản molab"), h("td.num", n1(loud.TP) + " dBTP · LRA " + n1(loud.LRA))) : null,
            loud ? h("tr", h("td", "Cảnh dùng tiếng do model video tạo"), h("td.num", (med.mixInfo.h3_sound_shots || 0) + " cảnh")) : null,
            loud ? h("tr", h("td", "Nguồn nhạc"), h("td.num", med.mixInfo.music || "–")) : null)),
          med.mixAudio ? [h("label.field", "Nghe bản đang dùng"), h("audio.audio-bar", { src: med.mixAudio, controls: true })] : h("div.dim", { style: { marginTop: "8px" } }, "Chưa có bản trộn."),
          mixTools,
          h("div.tools", h("h4", "Cần model: làm trên molab"), h("div.row", A.btn("Soạn nhạc và trộn lại", { onclick: () => A.needMachine("mix", "Cả phim") }), A.where("molab")))),
        h("div.card.pad", h("h3", "Nhạc nền", h("small", U.optName("music", p.settings.music))),
          h("label.field", "Chất nhạc chung của phim (tiếng Anh, cho model soạn nhạc)"), A.field.area(P.scoreStyle, 3, (v) => A.setProduction({ scoreStyle: v }), "Để trống: notebook dùng mô tả mặc định. Ví dụ: Instrumental film score, no vocals…"),
          h("table.tbl", { style: { marginTop: "10px" } }, h("thead", h("tr", h("th", "Phần"), h("th", "Yêu cầu nhạc cho phần này"), h("th", "Tiếng nền"), h("th", "Nghe"))),
            h("tbody", p.sectionSpans.filter((sp) => sp.lines).map((sp) => {
              const scUrl = med.scores[String(sp.sec.id)], mine = (own.scoreBrief || {})[sp.sec.id] || (own.scoreBrief || {})[String(sp.sec.id)];
              return h("tr", h("td", { style: { verticalAlign: "top", whiteSpace: "nowrap" } }, h("span.row", { style: { gap: "8px", flexWrap: "nowrap" } }, h("i.sw", { style: { background: A.secColor(sp.sec.id) } }), sp.sec.name), h("div.dim", A.dur(sp.end - sp.start))),
                h("td", A.field.area(briefs[sp.sec.id], 2, (v) => A.setProduction({ scoreBrief: Object.assign({}, own.scoreBrief || {}, { [sp.sec.id]: v }) })), mine ? null : h("div.dim", "gợi ý tự sinh từ độ căng của phần; sửa để đặt riêng")),
                h("td", { style: { verticalAlign: "top" } }, h("select", { title: "Tiếng nền chạy dưới cả phần này (máy trộn trên molab tự tổng hợp)", onchange: (e) => { A.setProduction({ ambience: Object.assign({}, own.ambience || {}, { [sp.sec.id]: e.target.value }) }); A.renderSoon(); } },
                  Object.keys(A.AMBIENCE).map((k) => h("option", { value: k, selected: k === A.ambienceOf(p, sp.sec.id) }, A.AMBIENCE[k])))),
                h("td", { style: { verticalAlign: "top" } }, scUrl ? [h("audio.audio-mini", { src: scUrl, controls: true }),
                  h("div", { style: { marginTop: "4px" } }, A.btn("Soạn lại", { small: true, title: "Xếp hàng soạn lại riêng nhạc của phần này trên molab; các phần khác giữ nguyên", onclick: () => A.needMachine("score", "Phần " + sp.sec.id) }))] : h("span.dim", "chưa có")));
            }))),
          h("div.dim", { style: { marginTop: "6px" } }, "Sửa yêu cầu nhạc của một phần thì phần đó tự được soạn lại ở lần trộn tới. Nút Soạn lại dùng khi giữ nguyên yêu cầu nhưng muốn một bản khác.")),
        h("div.card.pad", h("h3", "Hiệu ứng điểm nhấn", h("small", Object.keys(fxUse).length + " loại trong kịch bản của phim này")),
          Object.keys(fxUse).length ? h("table.tbl", h("thead", h("tr", h("th", "Hiệu ứng"), h("th.num", "Số lần"), h("th", "Vị trí"))),
            h("tbody", Object.keys(fxUse).sort((a, b) => fxUse[b].length - fxUse[a].length).map((x) => h("tr", h("td", A.sfxName(p, x)), h("td.num", fxUse[x].length),
              h("td", h("div.row", { style: { gap: "8px" } }, fxUse[x].slice(0, 6).map((t) => h("button.chip", { onclick: () => A.go("timeline", { t }) }, A.tc(t))),
                fxUse[x].length > 6 ? h("span.dim", "+" + (fxUse[x].length - 6)) : null))))))
            : h("div.dim", "Kịch bản của phim này chưa gắn hiệu ứng nào. Gắn ở trang Kịch bản: mỗi câu có ô \"+ hiệu ứng\"."),
          h("div.tools", h("h4", "Hiệu ứng riêng của phim này"),
            ownFx.length ? h("table.tbl", h("thead", h("tr", h("th", "Tên"), h("th", "Lời tả tiếng (tiếng Anh)"), h("th", "Mức dB"), h("th", "Lệch giây"), h("th", "File âm thanh"))), h("tbody", ownFx.map(fxRow)))
              : h("div.dim", "Chưa có. Thêm một hiệu ứng, chọn file âm thanh ngắn của bạn (dưới 4 MB; máy trộn dùng 15 giây đầu), rồi gắn nó vào câu ở trang Kịch bản. File đi trong file nguồn lên molab."),
            h("div.row", { style: { marginTop: "8px" } }, fxName, A.btn("Thêm hiệu ứng", { icon: "plus", onclick: addFx })),
            h("div.dim", { style: { marginTop: "6px" } }, "Các hiệu ứng có sẵn (sấm, mưa, lũ, trống…) do máy trộn tự tổng hợp và dùng được cho mọi phim. Bạn chịu trách nhiệm về bản quyền của file tự đưa vào.")))));
  };
})(window.AVP);

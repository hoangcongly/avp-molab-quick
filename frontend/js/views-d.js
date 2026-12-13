// views-d.js - the inspector of a shot (text, clip tools, picture tools, takes), the run centre for molab
// (tracking, queue and single-source export, models, past runs, sync) and the time estimate panel.
(function (A) {
  "use strict";
  const h = A.h, S = A.state, U = A.util;
  const num = (v, d) => (v == null || isNaN(v) ? "–" : (+v).toFixed(d == null ? 1 : d).replace(".", ","));
  const store = () => A.store || {};
  const needServer = (what) => h("div.banner", h("div", h("b", what + " cần mở xưởng qua máy chủ trên máy này. "),
    "Chạy file ", h("code.k", "mo_xuong_phim.bat"), " trong thư mục dự án rồi mở lại trang; khi đó mỗi phim có thư mục riêng trên ổ đĩa và các công cụ chỉnh sửa hoạt động."));

  // ------------------------------------------------------------------ edit tools
  const CLIP_TOOLS = [
    ["Cắt và tốc độ", [["trimStart", "Cắt đầu", 0, 8, 0.05, 0, " s"], ["trimEnd", "Cắt cuối", 0, 8, 0.05, 0, " s"], ["speed", "Tốc độ", 0.25, 4, 0.05, 1, "×"]]],
    ["Khung hình", [["zoom", "Phóng to", 1, 2.5, 0.01, 1, "×"], ["x", "Lệch ngang", -1, 1, 0.02, 0, ""], ["y", "Lệch dọc", -1, 1, 0.02, 0, ""]]],
    ["Màu và độ nét", [["bright", "Độ sáng", -0.5, 0.5, 0.01, 0, ""], ["contrast", "Tương phản", 0.5, 1.6, 0.01, 1, ""], ["sat", "Độ đậm màu", 0, 2, 0.01, 1, ""],
      ["warm", "Lạnh / ấm", -1, 1, 0.02, 0, ""], ["denoise", "Khử nhiễu", 0, 1, 0.05, 0, ""], ["sharpen", "Làm nét", 0, 1, 0.05, 0, ""]]],
    ["Vào, ra và tiếng cảnh", [["fadeIn", "Mờ dần vào", 0, 2, 0.05, 0, " s"], ["fadeOut", "Mờ dần ra", 0, 2, 0.05, 0, " s"], ["vol", "Âm lượng", -40, 12, 0.5, 0, " dB"]]]];
  const STILL_TOOLS = [
    ["Khung hình", [["zoom", "Phóng to", 1, 2.5, 0.01, 1, "×"], ["x", "Lệch ngang", -1, 1, 0.02, 0, ""], ["y", "Lệch dọc", -1, 1, 0.02, 0, ""], ["rotate", "Xoay", -15, 15, 0.5, 0, "°"]]],
    ["Màu", [["bright", "Độ sáng", -0.5, 0.5, 0.01, 0, ""], ["contrast", "Tương phản", 0.5, 1.6, 0.01, 1, ""], ["sat", "Độ đậm màu", 0, 2, 0.01, 1, ""], ["warm", "Lạnh / ấm", -1, 1, 0.02, 0, ""]]],
    ["Chi tiết", [["blur", "Làm mờ", 0, 1, 0.05, 0, ""], ["sharpen", "Làm nét", 0, 1, 0.05, 0, ""], ["vignette", "Tối bốn góc", 0, 1, 0.05, 0, ""]]]];
  let draft = { key: "", recipe: {} };                 // the recipe being adjusted; survives a re-render
  function draftOf(key, saved) {
    if (draft.key !== key) draft = { key, recipe: JSON.parse(JSON.stringify(saved || {})) };
    return draft.recipe;
  }
  // a close look at the result before it is rendered for real: CSS only, so colour and framing are approximate
  function preview(el, r) {
    if (!el) return;
    const z = r.zoom || 1, rot = r.rotate || 0, a = Math.abs(rot) * Math.PI / 180;
    const zz = z * (rot ? Math.cos(a) + (16 / 9) * Math.sin(a) : 1), w = r.warm || 0;
    el.style.transform = "translate(" + -(r.x || 0) * (zz - 1) * 50 + "%," + -(r.y || 0) * (zz - 1) * 50 + "%) scale(" + zz + ")" +
      (rot ? " rotate(" + rot + "deg)" : "") + (r.flip ? " scaleX(-1)" : "");
    el.style.filter = "brightness(" + (1 + (r.bright || 0)) + ") contrast(" + (r.contrast == null ? 1 : r.contrast) + ") saturate(" + (r.sat == null ? 1 : r.sat) + ")" +
      (w > 0 ? " sepia(" + w * 0.3 + ")" : w < 0 ? " hue-rotate(" + w * 14 + "deg)" : "") + (r.blur ? " blur(" + r.blur * 3 + "px)" : "");
    if (el.tagName === "VIDEO") { try { el.playbackRate = Math.max(0.25, Math.min(4, r.speed || 1)); el.muted = !!r.mute; } catch (e) { /* not ready */ } }
  }
  function tools(groups, r, onchange) {
    return groups.map(([title, specs]) => [h("h4", title), specs.map((sp) => A.slider(r, sp, onchange))]);
  }
  function takes(kind, id, tag) {
    const vers = A.versions(kind, id), inUse = A.versionInUse(kind, id);
    if (vers.length < 2) return null;
    const name = (v) => (v.run === "local" ? (v.upload ? "file của bạn" : "chỉnh trên máy") : "molab " + v.run);
    return [h("h4", "Các bản đã có (" + vers.length + ") · bấm để chọn bản dùng trong phim"),
      h("div.takes", vers.slice().reverse().map((v, k) => h("button.take" + (inUse && inUse.src === v.src ? ".on" : ""), { type: "button",
        title: v.src, onclick: () => { A.setPick(kind, id, k === 0 ? null : v.src); A.render(); } },
        tag === "video" ? h("video", { src: v.url + "#t=0.4", preload: "metadata", muted: true }) : h("img", { src: v.url, loading: "lazy" }),
        h("span", name(v) + " · " + A.when(v.at)))))];
  }
  const busyNote = (job) => (job ? h("div.banner", h("i.dot.live", { style: { marginTop: "6px" } }), h("div", "Máy này đang làm: " + job.msg)) : null);

  function clipTab(p, s, note) {
    const clip = A.clipFor(p, s), on = store().on;
    const queueRow = h("div.row", { style: { marginTop: "8px" } },
      A.btn(clip ? "Tạo lại clip" : "Tạo clip", { kind: clip ? "" : "primary", onclick: () => A.needMachine("clip", s.id, note.note) }),
      A.btn("Viết lại kịch bản clip", { onclick: () => A.needMachine("director", s.id, note.note) }), A.where("molab"));
    if (!clip || !clip.video) {
      return [h("div.empty", { style: { padding: "6px 0 10px" } }, h("div.empty-title", "Chưa có clip cho " + s.id),
        h("div.empty-text", "Clip được tạo trên molab từ tranh khởi đầu của cảnh. Xếp việc vào hàng đợi rồi xuất nguồn ở trang Chạy máy.")), queueRow];
    }
    const cid = clip.id, unit = p.clips.find((x) => x.id === cid) || p.units.find((x) => x.id === cid) || s;
    const src = on ? A.sourceVersion("clips", cid) : null, inUse = on ? A.versionInUse("clips", cid) : null;
    const r = draftOf("clips:" + cid, (p.edits.clips || {})[cid]);
    const video = h("video", { src: inUse ? inUse.url : clip.video, controls: true, loop: true, playsInline: true });
    const upd = () => preview(video, r);
    A.after(upd);
    const out = [h("div.viewer", video, h("span.tag", inUse && inUse.run === "local" ? "bản chỉnh trên máy" : "bản từ molab" + (clip.run && clip.run !== "local" ? " " + clip.run : ""))),
      cid !== s.id ? h("div.dim", { style: { marginTop: "6px" } }, "Cảnh " + s.id + " nằm trong clip phân đoạn " + cid + ": chỉnh ở đây là chỉnh cả phân đoạn.") : null,
      clip.audio ? [h("label.field", "Tiếng cảnh riêng"), h("audio.audio-bar", { src: clip.audio, controls: true })] : null];
    if (!on || !src) out.push(needServer("Công cụ chỉnh clip"));
    else {
      const job = A.jobFor("clip", cid), saved = (p.edits.clips || {})[cid];
      const fit = h("select", { onchange: (e) => { if (e.target.value === "hold") delete r.fit; else r.fit = e.target.value; } },
        [["hold", "Thiếu thì giữ khung cuối, thừa thì cắt"], ["speed", "Đổi tốc độ cho vừa khít"], ["none", "Để nguyên độ dài clip"]].map(([v, t]) => h("option", { value: v, selected: (r.fit || "hold") === v }, t)));
      const apply = async () => {
        const rec = JSON.parse(JSON.stringify(r));
        A.setEdit("clips", cid, Object.keys(rec).length ? rec : null); A.setPick("clips", cid, null);
        try { await A.localJob("clip", { id: cid, src: src.src, audio: src.audio, recipe: rec, slot: unit.dur }); } catch (e) { A.toast(e.message); }
        A.render();
      };
      const drop = async () => { draft = { key: "", recipe: {} }; A.setEdit("clips", cid, null); A.setPick("clips", cid, null); try { await A.dropLocal("clip", cid); } catch (e) { A.toast(e.message); } };
      out.push(busyNote(job), h("div.tools",
        tools(CLIP_TOOLS, r, upd),
        h("div.ctl", h("span", "Khớp " + A.dur(unit.dur)), fit),
        h("div.checks", A.check(r, "reverse", "Chạy ngược", upd), A.check(r, "flip", "Lật ngang", upd), A.check(r, "mute", "Tắt tiếng cảnh", upd)),
        h("div.row", { style: { marginTop: "10px" } },
          A.btn("Áp dụng", { kind: "primary", disabled: !!job, onclick: apply, title: "Dựng lại clip này bằng ffmpeg trên máy, vài giây" }),
          saved || (inUse && inUse.run === "local") ? A.btn("Bỏ bản chỉnh", { kind: "danger", disabled: !!job, onclick: drop }) : null,
          A.btn("Đặt lại thanh trượt", { kind: "ghost", onclick: () => { draft = { key: "", recipe: {} }; A.render(); } }), A.where("local")),
        h("div.dim", { style: { marginTop: "6px" } }, "Khung xem ở trên chỉ gần đúng về màu và khung hình. Bản gốc từ molab luôn được giữ; mỗi lần áp dụng thay bản chỉnh trước đó."),
        takes("clips", cid, "video")));
    }
    out.push(h("div.tools", h("h4", "Cần model: làm trên molab"), queueRow,
      h("div.dim", { style: { marginTop: "6px" } }, "Clip mới được tạo từ tranh đang dùng của cảnh, kể cả tranh bạn đã chỉnh hoặc thay ở thẻ Tranh.")));
    return out;
  }

  function stillTab(p, s, mem, note) {
    const on = store().on;
    if (S.insMem == null || S.insMem >= mem.length) S.insMem = 0;
    const m = mem[S.insMem], sid = m.stillId, url = A.stillFor(p, m);
    const chooser = mem.length > 1 ? h("div", { style: { marginBottom: "8px" } }, A.seg(mem.map((x, k) => [k, x.id]), S.insMem, (v) => { S.insMem = v; A.render(); })) : null;
    const queueRow = h("div.row", { style: { marginTop: "8px" } },
      A.btn(url ? "Vẽ lại tranh" : "Vẽ tranh", { kind: url ? "" : "primary", onclick: () => A.needMachine("still", sid, note.note) }), A.where("molab"));
    const uploadBtn = on ? A.btn("Thay bằng ảnh của tôi", { icon: "upload", onclick: () => A.pickFile("image/png,image/jpeg,image/webp", async (f) => {
      await A.uploadTo("upload-still", f, { id: sid }); A.setPick("stills", sid, null); A.setEdit("stills", sid, null); A.toast("Đã thay tranh " + sid + " bằng " + f.name + "."); }) }) : null;
    if (!url) {
      return [chooser, h("div.empty", { style: { padding: "6px 0 10px" } }, h("div.empty-title", "Chưa có tranh " + sid),
        h("div.empty-text", "Tranh được vẽ trên molab từ lời tả ở thẻ Nội dung. Bạn cũng có thể đưa ảnh của mình vào làm tranh khởi đầu.")),
        h("div.row", uploadBtn), queueRow, on ? null : needServer("Thay tranh bằng ảnh của bạn")];
    }
    const src = on ? A.sourceVersion("stills", sid) : null, inUse = on ? A.versionInUse("stills", sid) : null;
    const r = draftOf("stills:" + sid, (p.edits.stills || {})[sid]);
    // the picture adjusted is always the untouched one, so the preview does not stack on an earlier edit
    const img = h("img", { src: src ? src.url : url, alt: sid });
    const upd = () => preview(img, r);
    A.after(upd);
    const out = [chooser, h("div.viewer", img, h("span.tag", sid + (m.stillId !== m.id ? " · dùng chung với " + m.id : ""))),
      inUse && inUse.run === "local" && !inUse.upload ? h("div.dim", { style: { marginTop: "6px" } }, "Phim đang dùng bản đã chỉnh trên máy. Khung trên là bản gốc cộng với các thanh trượt hiện tại.") : null];
    if (!on || !src) out.push(needServer("Công cụ chỉnh tranh"));
    else {
      const job = A.jobFor("still", sid), saved = (p.edits.stills || {})[sid];
      const apply = async () => {
        const rec = JSON.parse(JSON.stringify(r));
        A.setEdit("stills", sid, Object.keys(rec).length ? rec : null); A.setPick("stills", sid, null);
        try { await A.localJob("still", { id: sid, src: src.src, recipe: rec }); } catch (e) { A.toast(e.message); }
        A.render();
      };
      const drop = async () => { draft = { key: "", recipe: {} }; A.setEdit("stills", sid, null); A.setPick("stills", sid, null); try { await A.dropLocal("still", sid); } catch (e) { A.toast(e.message); } };
      out.push(busyNote(job), h("div.tools", tools(STILL_TOOLS, r, upd),
        h("div.checks", A.check(r, "flip", "Lật ngang", upd)),
        h("div.row", { style: { marginTop: "10px" } },
          A.btn("Áp dụng", { kind: "primary", disabled: !!job, onclick: apply }),
          saved || (inUse && inUse.run === "local") ? A.btn("Bỏ bản chỉnh", { kind: "danger", disabled: !!job, onclick: drop }) : null,
          uploadBtn, A.where("local")),
        h("div.dim", { style: { marginTop: "6px" } }, "Tranh đang dùng được gửi kèm trong file nguồn khi cảnh này nằm trong hàng đợi tạo clip, nên molab tạo clip đúng từ tranh này."),
        takes("stills", sid, "img")));
    }
    out.push(h("div.tools", h("h4", "Cần model: làm trên molab"), queueRow,
      h("div.dim", { style: { marginTop: "6px" } }, "Mỗi lần vẽ lại cho một tranh khác. Muốn đổi nội dung tranh, sửa lời tả ở thẻ Nội dung trước.")));
    return out;
  }

  function textTab(p, s, mem, note) {
    const lineIdx = [...new Set(mem.map((m) => m.line))], clip = A.clipFor(p, s), med = A.media(p.id);
    const h3p = (clip && clip.prompt) || (med.h3Prompts || {})[s.id] || null;
    const editShot = (m, patch) => {
      const ln = p.lines[m.line], n = p.shots.filter((x) => x.line === m.line).indexOf(p.shotById[m.id]);
      A.editLine(m.line, { shots: ln.shots.map((sh, j) => (j === n ? Object.assign({}, sh, patch) : sh)) });
      A.renderSoon();
    };
    return [
      h("dl.kv", h("dt", "Phần"), h("dd", U.secChip(p, s.sec)), h("dt", "Vị trí"), h("dd", A.tc(s.start, true) + " → " + A.tc(s.end, true)),
        h("dt", "Độ dài"), h("dd", A.dur(s.dur) + " · " + Math.round(s.dur * 24) + " khung"), h("dt", "Vào cảnh"), h("dd", s.xfade ? "chuyển mờ" : "cắt thẳng")),
      lineIdx.map((i) => h("div.quote", p.lines[i].text)),
      h("label.field", "Đánh giá"),
      A.seg(A.REVIEW, note.review || "", (v) => { A.editShot(s.id, { review: v }); A.render(); }),
      mem.map((m, j) => h("div", mem.length > 1 ? h("label.field", { style: { color: "var(--text)", fontWeight: 600 } }, "Cảnh " + (j + 1) + " · " + m.id + " · " + A.dur(m.dur)) : null,
        h("label.field", "Lời tả tranh khởi đầu"),
        m.stillId !== m.id ? h("div.prompt", "Dùng lại tranh của " + m.stillId + ": " + A.picText(p, m))
          : h("textarea.input", { rows: 6, value: m.picture, placeholder: "Tả bằng tiếng Anh: ai, ở đâu, đang làm gì, ánh sáng, góc nhìn.", onchange: (e) => editShot(m, { picture: e.target.value.trim() }) }),
        h("label.field", "Chuyển động"),
        h("textarea.input", { rows: 3, value: m.motion || "", placeholder: "Nhân vật làm gì, máy quay đi thế nào", onchange: (e) => editShot(m, { motion: e.target.value.trim() }) }))),
      h("label.field", "Ghi chú đạo diễn (đi kèm vào molab)"),
      h("textarea.input", { rows: 2, value: note.note || "", placeholder: "Điều cần sửa ở lần tạo sau; đạo diễn AI trên molab đọc ghi chú này", onchange: (e) => A.editShot(s.id, { note: e.target.value }) }),
      h3p ? [h("label.field", "Kịch bản clip của lần chạy gần nhất (" + (h3p.by === "director" ? "đạo diễn AI viết" : "từ kịch bản gốc") + ")"),
        h("div.prompt", (h3p.visual || "") + (h3p.sound ? "\n\nSOUND: " + h3p.sound : ""))] : null];
  }

  A.drawerContent = function (p) {
    const s = p.clips.find((x) => x.id === S.sel) || p.shotById[S.sel];
    if (!s) return null;
    const mem = s.members || [s], note = p.shotNotes[s.id] || {}, list = p.clips, k = list.indexOf(s);
    const tab = S.insTab || "text", stt = A.shotState(p, s);
    const tabs = h("div.subtabs", [["text", "Nội dung"], ["clip", "Clip" + (stt.clip ? "" : " (chưa có)")], ["still", "Tranh" + (stt.still ? "" : " (chưa có)")]].map(([id, label]) =>
      h("button" + (tab === id ? ".on" : ""), { type: "button", onclick: () => { S.insTab = id; A.render(); } }, label)));
    const body = h("div.drawer-body", tab === "clip" ? clipTab(p, s, note) : tab === "still" ? stillTab(p, s, mem, note) : textTab(p, s, mem, note));
    const move = (d) => { const n = list[k + d]; if (n) { S.sel = n.id; A.render(); } };
    return [h("div.drawer-head", h("h3", (s.members ? "Phân đoạn " : "Cảnh ") + s.id),
      A.btn("", { icon: "back", small: true, kind: "ghost", title: "Cảnh trước", disabled: k <= 0, onclick: () => move(-1) }),
      h("span.dim", k + 1 + "/" + list.length),
      h("span", { style: { transform: "scaleX(-1)", display: "inline-flex" } }, A.btn("", { icon: "back", small: true, kind: "ghost", title: "Cảnh sau", disabled: k >= list.length - 1, onclick: () => move(1) })),
      S.view === "timeline" ? null : A.btn("Bàn dựng", { small: true, title: "Mở bàn dựng tại cảnh này", onclick: () => A.go("timeline", { t: s.start + 0.01, sel: s.id }) }),
      A.btn("", { icon: "close", small: true, kind: "ghost", title: "Đóng (Esc)", onclick: () => { S.sel = null; A.render(); } })), tabs, body];
  };

  // ------------------------------------------------------------------ time estimate
  A.estPanel = function (p, scope) {
    const e = A.estimate(p, scope);
    const title = scope === "queue" ? "Thời gian chạy cho hàng đợi này" : "Thời gian chạy cả phim trên molab";
    if (!e.rows.length) return h("div.card.pad", h("h3", title), h("div.dim", "Hàng đợi chưa có việc nào cần model."));
    return h("div.card.pad", h("h3", title, h("small", e.measured ? e.measured + "/" + e.rows.length + " dòng đã đo thật, còn lại là ước tính" : "ước tính, chưa có lần chạy nào để đo")),
      h("div.est-total", A.span(e.total.lo, e.total.hi)),
      h("div.dim", { style: { margin: "2px 0 8px" } }, "gồm " + A.span(e.work.lo, e.work.hi) + " chạy model" + (e.setup.hi ? " và " + A.span(e.setup.lo, e.setup.hi) + " tải, nạp model" : "")),
      h("table.tbl", h("thead", h("tr", h("th", "Bước"), h("th.num", "Số lượng"), h("th.num", "Thời gian"), h("th", "Căn cứ"))),
        h("tbody", e.rows.map((r) => h("tr", h("td", r.label), h("td.num", r.n + " " + r.unit), h("td.num", A.span(r.lo, r.hi)),
          h("td", r.measured ? h("span.row", { style: { gap: "6px", flexWrap: "nowrap" } }, h("i.rev.ok"), r.basis) : h("span.dim", r.basis)))),
          e.setup.hi ? h("tr", h("td", "Tải và nạp model", h("div.dim", "mỗi phiên molab mới đều phải tải lại")), h("td.num", num(e.setup.gb, 0) + " GB"), h("td.num", A.span(e.setup.lo, e.setup.hi)),
            h("td.dim", "giả định tốc độ tải 50–200 MB mỗi giây; chưa đo trên molab")) : null)));
  };

  // ------------------------------------------------------------------ export of the single source
  A.exportDialog = function () {
    const p = A.project(), on = store().on, gaps = A.packageGaps(p), b = A.buildMolabBundle(p.id), tp = b.testPlan, jobs = A.jobsOf(p.id);
    const what = [];
    if (!jobs.length && !tp.clipIds.length) what.push("Hàng đợi trống: file nguồn chỉ mang kịch bản và lựa chọn model. Trên molab bạn tự bấm từng bước, hoặc quay lại xếp việc trước.");
    else {
      if (tp.wantNarration) what.push("Giọng kể cả phim (cần để biết độ dài từng cảnh)");
      if (tp.wantAllStills) what.push("Tất cả tranh"); else if (tp.stillIds.length) what.push("Tranh: " + tp.stillIds.join(", "));
      if (tp.sheetIds.length) what.push("Bảng nhân vật: " + tp.sheetIds.join(", "));
      if (tp.directorIds.length) what.push("Viết lại kịch bản clip: " + tp.directorIds.join(", "));
      if (tp.wantAllClips) what.push("Tất cả clip"); else if (tp.clipIds.length) what.push("Clip: " + tp.clipIds.join(", "));
      if (tp.scoreIds.length) what.push("Soạn lại nhạc phần " + tp.scoreIds.join(", ") + ", rồi trộn lại");
      if (tp.wantMix) what.push("Nhạc và trộn âm thanh");
      if (tp.wantUpscale) what.push("Tăng nét mọi clip bằng model (thử nghiệm, chậm)");
      if (tp.wantRender) what.push("Dựng 1080p, phụ đề, ảnh bìa, kiểm tra");
    }
    const withStills = h("input", { type: "checkbox", checked: true });
    const go = async () => {
      A.closeModal();
      if (!on) { A.exportMolabBundle(); return; }
      try {
        const res = await A.exportSource({ stills: withStills.checked });
        A.toast("Đã xuất " + res.name + " (" + A.size(res.size) + (res.attached.length ? ", kèm " + res.attached.length + " tranh" : "") + "). File cũng nằm trong thư mục source của phim.");
        S.sub.queue = "queue"; A.go("queue");
      } catch (e) { A.toast("Chưa xuất được: " + e.message); }
    };
    A.modal("Xuất nguồn cho molab · " + p.code + " " + p.title, h("div",
      h("div.muted", on ? "Một file notebook duy nhất, trong đó đã có kịch bản, phong cách, lựa chọn model, hàng đợi và các tranh đang dùng của phim này."
        : "Bạn đang mở thẳng từ file nên chỉ xuất được gói .json để thả vào mục 0b của notebook. Mở xưởng qua mo_xuong_phim.bat để xuất một file nguồn duy nhất."),
      h("label.field", "Lần chạy này sẽ làm"), h("ol.steps", what.map((w) => h("li", w))),
      gaps.length ? [h("label.field", "Còn thiếu"), gaps.map((g) => h("div.banner.warn", A.icon("warn", 14), h("div", g)))] : null,
      on ? h("div.checks", { style: { marginTop: "8px" } }, h("label", withStills, "Gửi kèm tranh đang dùng của các cảnh trong hàng đợi (molab không vẽ lại các tranh này)")) : null,
      h("label.field", "Sau khi tải file về"),
      h("ol.steps",
        h("li", "Nếu trình duyệt hỏi có giữ file .py không, chọn Giữ. File cũng được ghi sẵn vào thư mục source của phim (trang Chạy máy có nút mở thư mục đó)."),
        h("li", "Mở molab, tạo notebook mới bằng file vừa tải (hoặc thay nội dung notebook cũ bằng file này)."),
        h("li", "Bấm chạy trong molab. Xưởng không gửi lệnh nào tới molab; bạn là người bấm."),
        h("li", "Kết quả tự về thư mục của phim nếu đã đặt nơi đồng bộ (thẻ Đồng bộ). Nếu chưa, tải gói .zip ở cuối notebook: xưởng tự nhặt nó từ thư mục Downloads."))),
      [A.btn("Hủy", { kind: "ghost", onclick: A.closeModal }), A.btn(on ? "Xuất file nguồn" : "Xuất gói .json", { kind: "primary", onclick: go })]);
  };

  // ------------------------------------------------------------------ run centre
  const STAGE = { narration: "Giọng kể", sheet: "Bảng nhân vật", still: "Tranh", director: "Kịch bản clip", clip: "Clip", music: "Nhạc", score: "Soạn lại nhạc", mix: "Trộn âm thanh",
    upscale: "Tăng nét clip",
    render: "Dựng phim", checks: "Kiểm tra", package: "Đóng gói", queue: "Hàng đợi" };
  const stageName = (k) => STAGE[k] || k;
  function localJobs(p) {
    const jobs = (store().jobs || []).filter((j) => j.film === p.code).slice().reverse();
    if (!jobs.length) return null;
    return h("div.card.pad", h("h3", "Việc trên máy này", h("small", "chỉnh clip, chỉnh tranh, trộn lại, dựng bản xem thử")),
      h("table.tbl", h("tbody", jobs.slice(0, 8).map((j) => h("tr", h("td", A.when(j.at)), h("td", (A.LOCAL_KINDS[j.kind] || j.kind) + (j.target ? " " + j.target : "")),
        h("td", j.status === "done" ? h("span.row", { style: { gap: "6px" } }, h("i.rev.ok"), "xong sau " + num(j.took) + " giây") : j.status === "error" ? h("span.row", { style: { gap: "6px" } }, h("i.rev.redo"), j.msg)
          : h("span.row", { style: { gap: "8px", flexWrap: "nowrap" } }, h("i.dot.live"), j.msg, h("div.prog", h("i", { style: { width: (j.progress || 0) * 100 + "%" } })))))))));
  }
  function syncGuide(p, short) {
    return h("div.card.pad", h("h3", "Để tiến trình và kết quả tự về máy này"),
      h("ol.steps",
        h("li", h("div", "Trong notebook trên molab, mở bảng Secrets và thêm một dòng: ", h("code.k", "AVP_SYNC=gdrive:AVP_sync"),
          ". Notebook sẽ ghi vào thư mục AVP_sync trong Google Drive của bạn.")),
        h("li", h("div", "Chạy ô ", h("b", "0d"), " rồi bấm nút ", h("b", "Đăng nhập Google Drive cho phiên này"), " và làm theo hướng dẫn hiện ra trong ô đó. Việc đăng nhập do bạn tự làm.")),
        h("li", h("div", "Trên máy này, cài Google Drive cho máy tính (nếu chưa có) rồi vào thẻ ", h("b", "Đồng bộ"), " và điền đường dẫn thư mục AVP_sync, ví dụ ", h("code.k", "G:\\My Drive\\AVP_sync"), ".")),
        h("li", h("div", "Từ đó notebook ghi ", h("code.k", p.code + "/status.json"), " khoảng 20 giây một lần và các gói ", h("code.k", p.code + "/results/*.zip"),
          " mỗi khi xong một đợt; xưởng đọc chúng và hiện ở đây."))),
      short ? null : h("div.dim", { style: { marginTop: "8px" } }, "Chưa đặt đồng bộ thì vẫn làm được: tải gói .zip bằng nút ở cuối notebook, xưởng tự nhặt nó từ thư mục Downloads. Khi đó trang này không có tiến trình trực tiếp."));
  }
  function trackTab(p) {
    const ST = store();
    if (!ST.on) return h("div", needServer("Bảng theo dõi"));
    const st = A.molabStatus(p.id);
    const oneWay = h("div.banner", h("div", "Trang này chỉ đọc những gì notebook ghi ra. Xưởng không gửi lệnh nào tới molab: chạy, dừng hay chạy lại đều do bạn bấm trong molab."));
    if (!st) {
      return h("div", h("div.track-head", h("div", h("div.lbl", "molab · " + p.code), h("div.big", "Chưa có tín hiệu nào từ molab cho phim này")),
        h("div.lbl", ST.cfg && ST.cfg.sync_dir ? (ST.cfg.syncFound ? "Đang đọc " + ST.cfg.sync_dir : "Không thấy thư mục " + ST.cfg.sync_dir) : "Chưa đặt nơi đồng bộ")),
        oneWay, syncGuide(p), localJobs(p));
    }
    const j = st.job, live = st.age < 150, run = j && !j.finished, pct = j && j.total ? Math.min(100, (j.done / j.total) * 100) : 0;
    const stages = Object.keys(st.stages || {}), events = (st.events || []).slice().reverse(), errors = (st.errors || []).slice().reverse();
    const maxWall = Math.max(1, ...events.map((e) => e.wall_s || 0));
    return h("div",
      h("div.track-head",
        h("div", h("div.lbl", "Phiên " + st.session + (st.source ? " · nguồn " + st.source : " · notebook gốc, không qua file nguồn") + " · bắt đầu " + A.when(st.startedAt)),
          h("div.big", j ? j.label + (j.finished ? (j.ok === false ? " · dừng vì lỗi" : " · đã xong") : "") : "Notebook đang mở, chưa chạy hàng đợi nào"),
          j ? [h("div.prog.big", { style: { margin: "8px 0 6px", maxWidth: "720px" } }, h("i", { style: { width: pct + "%", background: j.finished && j.ok === false ? "var(--critical)" : null } })),
            h("div", h("b", j.done + "/" + j.total), j.current ? " · vừa xong " + j.current : "", j.avgS ? " · trung bình " + num(j.avgS) + " giây mỗi cái" : "",
              run && j.etaS ? " · còn khoảng " + A.fmtAge(j.etaS) : "", j.finished && j.note ? " · " + j.note : "")] : null),
        h("div", { style: { textAlign: "right" } },
          h("div", h("span.row", { style: { gap: "6px", justifyContent: "flex-end" } }, h("i.dot" + (live ? ".live" : run ? ".warn" : "")), "Tín hiệu cuối " + A.fmtAge(st.age) + " trước")),
          h("div.lbl", { style: { marginTop: "4px", maxWidth: "420px" } }, st.gpu || ""))),
      run && !live ? h("div.banner.warn", A.icon("warn", 16), h("div", h("b", "Đã " + A.fmtAge(st.age) + " không có tín hiệu mới. "),
        "Hoặc phiên molab đã tắt (molab tắt phiên sau 90 phút không thao tác và sau tối đa 12 giờ), hoặc nơi đồng bộ chưa cập nhật. Mở molab để xem; phần đã xong vẫn nằm trong các gói đã gửi.")) : null,
      errors.length ? h("div.card.pad", h("h3", "Lỗi trong phiên này", h("small", errors.length + " lỗi gần nhất")),
        errors.map((e) => h("div", h("div", h("b", stageName(e.stage)), h("span.dim", " · " + A.when(e.at))), h("pre.log", e.text)))) : null,
      h("div.two",
        h("div.card.pad", h("h3", "Tốc độ theo từng bước", h("small", "đo trong phiên này")),
          stages.length ? h("table.tbl", h("thead", h("tr", h("th", "Bước"), h("th.num", "Đã xong"), h("th.num", "Trung bình"), h("th.num", "Cái gần nhất"), h("th.num", "Tổng"), h("th.num", "VRAM đỉnh"))),
            h("tbody", stages.map((k) => { const g = st.stages[k]; return h("tr", h("td", stageName(k), g.model ? h("span.dim", " · " + g.model) : null), h("td.num", g.n),
              h("td.num", g.wall && g.n ? num(g.wall / g.n) + " s" : "–"), h("td.num", g.lastWall != null ? num(g.lastWall) + " s" + (g.last ? " (" + g.last + ")" : "") : (g.last || "–")),
              h("td.num", g.wall ? A.fmtAge(g.wall) : "–"), h("td.num", g.vram ? num(g.vram) + " GB" : "–")); })))
            : h("div.dim", "Chưa có bước nào chạy xong.")),
        h("div.card.pad", h("h3", "Gói kết quả đã gửi đi", h("small", "nơi đồng bộ: " + (st.sync || "chưa đặt"))),
          (st.packages || []).length ? h("table.tbl", h("tbody", st.packages.slice().reverse().map((k) => h("tr", h("td", k.name), h("td.num", A.size(k.size)), h("td", A.when(k.at)), h("td.dim", k.note || k.state || "")))))
            : h("div.dim", "Chưa gửi gói nào."),
          (st.syncLog || []).length ? [h("label.field", "Nhật ký ghi ra ngoài"), h("table.tbl", h("tbody", st.syncLog.slice().reverse().map((l) => h("tr", h("td", A.when(l.at)),
            h("td", h("span.row", { style: { gap: "6px", flexWrap: "nowrap" } }, h("i.rev" + (l.state === "ok" ? ".ok" : ".redo")), l.what))))))] : null)),
      h("div.card.pad", h("h3", "Diễn biến gần nhất", h("small", events.length + " việc vừa xong, mới nhất ở trên")),
        events.length ? h("table.tbl", h("thead", h("tr", h("th", "Lúc"), h("th", "Bước"), h("th", "Cảnh"), h("th.num", "Mất"), h("th", ""), h("th.num", "Khung"), h("th.num", "VRAM"), h("th.num", "GPU"))),
          h("tbody", events.slice(0, 20).map((e) => h("tr", h("td", String(e.ts || "").slice(11)), h("td", stageName(e.stage)), h("td", e.shot || "–"),
            h("td.num", e.wall_s != null ? num(e.wall_s) + " s" : "–"), h("td", e.wall_s ? h("div.bar", h("i", { style: { width: (e.wall_s / maxWall) * 100 + "%" } })) : null),
            h("td.num", e.frames || "–"), h("td.num", e.peak_vram_gib ? num(e.peak_vram_gib) + " GB" : "–"), h("td.num", e.gpu_util != null ? e.gpu_util + "%" : "–")))))
          : h("div.dim", "Chưa có gì.")),
      oneWay, localJobs(p));
  }

  function queueTab(p) {
    const jobs = A.jobsOf(), ST = store(), med = A.media(p.id), gaps = A.packageGaps(p), test = A.testShots(p);
    const redoCount = Object.values(p.shotNotes || {}).filter((n) => n.review === "redo").length;
    const sources = (med.sources || []).slice().reverse();
    return h("div",
      A.toolbar(jobs.length ? jobs.length + " việc trong hàng đợi của " + p.code : "Hàng đợi của " + p.code + " đang trống",
        test.length ? A.btn("Thử nhanh " + test.length + " cảnh (" + test.join(", ") + ")", { title: "Ba cảnh cho thấy nhanh phong cách và chuyển động của phim này có ổn không", onclick: () => A.queueTestPreset() }) : null,
        redoCount ? A.btn("Xếp " + redoCount + " cảnh đánh dấu làm lại", { onclick: () => A.queueRedoShots() }) : null,
        A.btn("Cả phim", { title: "Xếp mọi bước cho cả phim", onclick: () => { ["narration", "still", "clip", "mix", "render"].forEach((k) => A.queue(k, "Cả phim")); A.render(); } }),
        jobs.length ? A.btn("Xóa hàng đợi", { kind: "danger", icon: "trash", onclick: () => { A.clearJobs(); A.render(); } }) : null,
        A.btn("Xuất nguồn cho molab", { kind: "primary", onclick: () => A.exportDialog() })),
      gaps.map((g) => h("div.banner.warn", A.icon("warn", 16), h("div", g))),
      h("div.two",
        h("div.card", h("h3", "Sẽ chạy trên molab"), jobs.length ? jobs.map((j) => h("div.job",
          h("div", h("b", A.JOB_KINDS[j.kind] || j.kind)), h("div", h("div", j.target), j.note ? h("div.dim", "Ghi chú: " + j.note) : null),
          h("span.dim", A.when(j.at / 1000)), A.btn("", { icon: "close", small: true, kind: "ghost", title: "Bỏ việc này", onclick: () => { A.dropJob(j.id); A.render(); } })))
          : A.empty("queue", "Chưa có việc nào", "Xếp việc từ thẻ Clip hoặc Tranh của một cảnh, từ trang Tổng quan, hoặc bằng các nút ở trên. Việc nhẹ (cắt, chỉnh màu, trộn lại, bản xem thử) không vào đây: chúng chạy ngay trên máy này.")),
        A.estPanel(p, "queue")),
      h("div.card.pad", h("h3", "File nguồn đã xuất", h("small", ST.on ? "thư mục source của phim; mỗi lần xuất một file mới, không ghi đè" : ""),
          ST.on ? h("span", { style: { marginLeft: "auto" } }, A.btn("Mở thư mục source", { small: true, onclick: () => A.reveal("source") })) : null),
        !ST.on ? needServer("Xuất một file nguồn duy nhất")
          : sources.length ? h("table.tbl", h("thead", h("tr", h("th", "File"), h("th", "Lúc"), h("th.num", "Cỡ"), h("th", ""))),
            h("tbody", sources.slice(0, 8).map((s) => h("tr", h("td", s.src.split("/").pop()), h("td", A.when(s.at)), h("td.num", A.size(s.size)),
              h("td", { style: { textAlign: "right" } }, h("a.src", { href: A.mediaUrl(s.src) + "?dl=1", download: s.src.split("/").pop() }, "tải lại"))))))
            : h("div.dim", "Chưa xuất file nào.")),
      libraryCard(p));
  }

  // the library pack: what a new molab session needs to pick up where the last one stopped
  function libraryCard(p) {
    const ST = store(), med = A.media(p.id);
    if (!ST.on) return h("div.card.pad", h("h3", "Gói thư viện cho phiên molab sau"), needServer("Ghi gói thư viện"));
    const it = A.libraryItems(p.id), lib = med.library, job = A.jobFor("library");
    const n = { stills: Object.keys(it.stills).length, sheets: Object.keys(it.sheets).length, clips: Object.keys(it.clips).length, scores: Object.keys(it.scores).length };
    const local = Object.values(it.clips).filter((c) => /^local\//.test(c.src)).length;
    const cnt = (c) => [c.stills ? c.stills + " tranh" : "", c.sheets ? c.sheets + " bảng nhân vật" : "", c.clips ? c.clips + " clip" : "", c.scores ? c.scores + " đoạn nhạc" : "", c.narration ? "giọng kể" : ""].filter(Boolean).join(" · ");
    const empty = !(n.stills + n.sheets + n.clips + n.scores);
    return h("div.card.pad", h("h3", "Gói thư viện cho phiên molab sau", h("small", "để phiên mới không làm lại những gì đã có"),
        h("span", { style: { marginLeft: "auto" } }, A.btn("Mở thư mục exports", { small: true, onclick: () => A.reveal("exports") }))),
      h("p.note", "molab xóa sạch đĩa khi một phiên tắt. Gói này gom bản đang dùng của mọi tranh, clip kèm tiếng (cả clip đã chỉnh trên máy này), nhạc và giọng kể. Ở phiên mới, bấm nút ở ô 0e của notebook để lấy lại: sau đó chỉ những việc trong hàng đợi phải chạy, còn trộn âm thanh và dựng 1080p vẫn làm cho cả phim."),
      h("div", empty ? h("span.dim", "Phim này chưa có kết quả nào để đóng gói.") : ["Sẽ đóng gói: ", h("b", cnt(n) || "–"), local ? h("span.dim", " (" + local + " clip là bản đã chỉnh trên máy này)") : null]),
      lib ? h("div", { style: { marginTop: "6px" } }, "Gói gần nhất: ", h("span.path", lib.name), " · " + A.size(lib.size) + " · " + A.when(lib.at) + " · " + cnt(lib.counts || {}),
        h("div.dim", { style: { marginTop: "3px" } }, lib.synced ? "Đã chép sang thư mục đồng bộ: " + lib.synced + ". Notebook tự tìm thấy nó khi bạn bấm nút ở ô 0e."
          : "Chưa chép sang nơi đồng bộ (" + (lib.notSynced || "không rõ lý do") + "). Hoặc đặt thư mục đồng bộ ở thẻ Đồng bộ rồi ghi lại, hoặc tự kéo file này vào thư mục avp_full/library_in của notebook qua bảng Files trên molab."))
        : h("div.dim", { style: { marginTop: "6px" } }, "Chưa ghi gói nào. Không có gói này notebook vẫn lấy lại được từ các gói kết quả cũ ở nơi đồng bộ, nhưng không biết bạn đã chọn bản nào và không có các clip đã chỉnh trên máy."),
      h("div.row", { style: { marginTop: "10px" } }, A.btn(job ? "Đang ghi…" : "Ghi gói thư viện", { disabled: !!job || empty, onclick: () => A.makeLibrary() }), A.where("local"),
        h("span.dim", "Mỗi lần ghi thay gói cũ. Ghi lại sau khi nhận kết quả mới hoặc đổi lựa chọn bản dùng.")));
  }

  function modelsTab(p) {
    const st = p.settings, limited = [];
    Object.keys(A.ENGINES).forEach((k) => { const o = A.ENGINES[k].options.find((x) => x.id === st[k]); if (o && o.lic === "limited") limited.push(o.name + " (" + o.licName + ")"); });
    const card = (key) => { const e = A.ENGINES[key];
      return h("div.card", h("h3", e.label), e.options.map((o) => h("button.opt" + (st[key] === o.id ? ".on" : "") + (o.soon ? ".soon" : ""),
        { type: "button", disabled: o.soon, onclick: () => { A.setSetting(key, o.id); A.render(); } }, h("i.radio"),
        h("span", h("b", o.name), o.note ? h("span.n", o.note) : null),
        o.licName ? A.chip(o.licName, o.lic === "limited" ? "limited" : o.lic === "open" ? "open" : "", o.lic === "limited" ? "Chỉ dùng thử nghiệm, chưa dùng để kiếm tiền" : o.lic === "cond" ? "Được dùng thương mại có điều kiện: phải ghi tên model" : "") : h("span")))); };
    return h("div",
      A.toolbar("Lựa chọn model của " + p.code + ". Chúng đi theo file nguồn và được điền sẵn trong notebook."),
      limited.length ? h("div.banner.warn", A.icon("warn", 16),
        h("div", h("b", "Đang chọn model chỉ dùng cho thử nghiệm: "), limited.join(", ") + ". Giấy phép này không cho hiển thị sản phẩm ở Mỹ, EU, Anh và Hàn Quốc; phải rà lại trước khi đăng kiếm tiền.")) : null,
      h("div.grid.cols-2", Object.keys(A.ENGINES).map(card)));
  }

  function runsTab(p) {
    const ST = store(), f = ST.on && ST.films[p.id], med = A.media(p.id);
    const drop = h("div.dropzone", {
      onclick: () => A.pickMolabResults(),
      ondragover: (e) => { e.preventDefault(); drop.classList.add("over"); },
      ondragleave: () => drop.classList.remove("over"),
      ondrop: async (e) => { e.preventDefault(); drop.classList.remove("over"); if (e.dataTransfer.files && e.dataTransfer.files.length) await A.importMolabFiles(e.dataTransfer.files); },
    }, h("b", "Thả gói .zip kết quả vào đây để nạp tay"), h("div.dim", { style: { marginTop: "3px" } }, ST.on ? "Bình thường không cần: gói tự vào từ nơi đồng bộ, thư mục Downloads hoặc thư mục inbox của phim." : "Kết quả được giữ trong trình duyệt này."));
    if (!f) {
      return h("div", needServer("Lịch sử các lần chạy"), h("div.card.pad", drop,
        A.hasMedia(p.id) ? h("div.row", { style: { marginTop: "10px" } }, h("span.dim", "Đang giữ trong trình duyệt: " + (med.sourceName || "kết quả molab")),
          A.btn("Xóa dữ liệu đã nạp", { kind: "danger", icon: "trash", small: true, onclick: () => A.clearMedia(p.id) })) : null));
    }
    const runs = f.runs.slice().reverse();
    const tm = (r) => Object.values(r.timings || {}).filter((g) => g.median_s).map((g) => stageName(g.stage) + " " + num(g.median_s) + " s" + (g.n > 1 ? " ×" + g.n : "")).join(" · ");
    const cnt = (c) => (c ? [c.stills ? c.stills + " tranh" : "", c.sheets ? c.sheets + " bảng" : "", c.clips ? c.clips + " clip" : "", c.scores ? c.scores + " nhạc" : "", c.narration ? "giọng" : "", c.mix ? "bản trộn" : "", c.final ? "video" : "", c.checks ? "kiểm tra" : ""].filter(Boolean).join(" · ") : "");
    return h("div",
      A.toolbar(runs.length + " lần chạy đã nhận · mỗi phiên molab một thư mục, mỗi gói một thư mục con, không ghi đè"),
      runs.length ? h("table.tbl", h("thead", h("tr", h("th", "Lần chạy"), h("th", "Nhận lúc"), h("th", "Nguồn"), h("th", "Có gì"), h("th", "Số đo thật (trung vị mỗi cái)"), h("th.num", "Gói"), h("th", "Thư mục"))),
        h("tbody", runs.map((r) => h("tr", h("td", h("b", r.id), r.session ? h("div.dim", "phiên " + r.session) : null), h("td", A.when(r.updatedAt || r.at), h("div.dim", r.origin || "")),
          h("td", (r.source && r.source.id) || (typeof r.source === "string" && r.source) || h("span.dim", "–")), h("td", cnt(r.counts) || h("span.dim", "–")), h("td", tm(r) || h("span.dim", "gói không kèm nhật ký")),
          h("td.num", r.parts.length), h("td", h("span.path", "runs/" + r.dir))))))
        : h("div.card", A.empty("queue", "Chưa nhận lần chạy nào của " + p.code, "Khi gói kết quả đầu tiên về, nó hiện ở đây cùng số đo thời gian thật của từng bước.")),
      h("div.card.pad", h("h3", "Thư mục của phim", h("span", { style: { marginLeft: "auto" } }, A.btn("Mở thư mục phim", { small: true, onclick: () => A.reveal("root") }))),
        h("div.path", { style: { marginBottom: "8px" } }, f.dir),
        h("pre.tree", ["film.json          kịch bản, lựa chọn, hàng đợi, các bản chỉnh (lưu tự động)",
          "source/            file nguồn đã xuất cho molab: " + p.code + "_molab_s001.py, s002…",
          "inbox/             gói .zip đã nhận (giữ nguyên) và status.json mới nhất",
          "runs/rNNN_ngày/    kết quả từng phiên molab; pNN là từng gói trong phiên",
          "local/stills       tranh đã chỉnh hoặc thay trên máy này",
          "local/clips        clip đã chỉnh trên máy này",
          "local/audio        bản trộn lại, file nhạc của bạn, sfx/ là hiệu ứng riêng của phim",
          "exports/           bản xem thử dựng trên máy này và gói thư viện cho phiên molab sau",
          "history/           bản chụp film.json mỗi ngày"].join("\n")), drop));
  }

  function syncTab(p) {
    const ST = store();
    if (!ST.on) return h("div", needServer("Đồng bộ với molab"));
    const c = ST.cfg || {};
    const dir = h("input.input", { value: c.sync_dir || "", placeholder: "Ví dụ: G:\\My Drive\\AVP_sync" });
    const hf = h("input.input", { value: c.hf_results_repo || "", placeholder: "ten-ban/avp-results (kho dataset riêng tư); để trống nếu không dùng" });
    const dl = h("input", { type: "checkbox", checked: !!c.watch_downloads });
    const save = async () => { try { await A.saveConfig({ sync_dir: dir.value.trim(), hf_results_repo: hf.value.trim(), watch_downloads: dl.checked }); A.toast("Đã lưu vào studio_config.json."); } catch (e) { A.toast(e.message); } };
    return h("div",
      h("div.two",
        h("div.card.pad", h("h3", "Máy này đọc kết quả từ đâu"),
          h("label.field", "Thư mục đồng bộ (Google Drive cho máy tính hoặc ứng dụng đồng bộ khác)"), dir,
          h("div.dim", { style: { marginTop: "3px" } }, c.sync_dir ? (c.syncFound ? "Đã thấy thư mục này. Xưởng đọc " + p.code + "/status.json và " + p.code + "/results/*.zip trong đó." : "Không thấy thư mục này trên máy.") : "Chưa đặt."),
          h("label.field", "Kho riêng trên Hugging Face (cách thay thế)"), hf,
          h("div.dim", { style: { marginTop: "3px" } }, "Dùng đăng nhập Hugging Face sẵn có của máy này. Mỗi lần ghi là một commit nên tiến trình chỉ cập nhật khoảng 5 phút một lần."),
          h("div.checks", { style: { marginTop: "12px" } }, h("label", dl, "Tự nhặt gói " + p.code + "_ket_qua*.zip trong thư mục Downloads")),
          h("div.dim", c.downloadsFound ? "Đang theo dõi " + c.downloadsFound + ". Chỉ sao chép các file .zip có tên dạng MÃ_ket_qua…; file gốc giữ nguyên." : "Đang tắt."),
          h("div.row", { style: { marginTop: "12px" } }, A.btn("Lưu", { kind: "primary", onclick: save })),
          h("div.dim", { style: { marginTop: "10px" } }, "Luôn bật: thư mục ", h("span.path", "films/_inbox"), " và thư mục inbox của từng phim. Thả gói .zip vào đó là xưởng tự nhận.")),
        syncGuide(p, true)),
      h("div.card.pad", h("h3", "Những điều chưa kiểm chứng trên molab"),
        h("ol.steps",
          h("li", "Bước đăng nhập Google Drive trong ô notebook hiện ra thế nào, và có phải đăng nhập lại ở mỗi phiên hay không."),
          h("li", "Quyền mà molab xin với Google Drive là toàn bộ Drive (thư viện không có quyền theo từng thư mục). Nếu không muốn, dùng một tài khoản Google riêng cho việc này hoặc dùng cách tải gói .zip về Downloads."),
          h("li", "Google Drive cho máy tính mất bao lâu để kéo file mới về; tiến trình ở đây chậm hơn thực tế đúng bằng khoảng đó."))));
  }

  const TABS = [["track", "Theo dõi"], ["queue", "Hàng đợi và xuất nguồn"], ["models", "Model"], ["runs", "Các lần chạy"], ["sync", "Đồng bộ"]];
  A.views.queue = function (p) {
    const tab = A.sub("queue", store().on && A.molabStatus(p.id) ? "track" : "queue");
    const body = { track: trackTab, queue: queueTab, models: modelsTab, runs: runsTab, sync: syncTab }[tab] || queueTab;
    return h("div", A.subtabs("queue", TABS, tab), body(p));
  };
  A.views.engines = (p) => h("div", modelsTab(p));
})(window.AVP);

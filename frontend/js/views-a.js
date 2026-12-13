// views-a.js - all films, the film's overview, script and shot list.
(function (A) {
  "use strict";
  const h = A.h, S = A.state;
  A.views = {};
  const secOf = (p, id) => p.sections.find((x) => x.id === id) || { id, name: "Phần " + id };
  const frameOf = (p, s, opts) => A.frame(p, s, opts);
  const secChip = (p, id) => h("span.chip", h("i.sw", { style: { background: A.secColor(id) } }), secOf(p, id).name);
  const optName = (key, id) => (A.ENGINES[key].options.find((o) => o.id === id) || {}).name || id;
  A.util = { secOf, frameOf, secChip, optName };
  const flag = (cls, text) => h("span.row", { style: { gap: "6px", flexWrap: "nowrap" } }, h("i.rev" + (cls ? "." + cls : "")), text);

  // ------------------------------------------------------------------ all films
  A.views.library = function () {
    const ST = A.store || {};
    const open = (id) => { S.projectId = id; A.go("overview"); };
    const remove = (id, p) => A.modal("Gỡ phim " + p.code + " khỏi danh sách",
      h("div.muted", "Kịch bản và các lựa chọn của phim này sẽ bị gỡ khỏi xưởng. ",
        ST.on ? "Thư mục films/" + ((ST.films[id] || {}).dirName || p.code) + " cùng mọi kết quả đã nhận vẫn nằm nguyên trên ổ đĩa; một bản chụp kịch bản được giữ trong thư mục history của phim."
          : "Bạn đang mở thẳng từ file nên phim chỉ nằm trong trình duyệt này: gỡ là mất."),
      [A.btn("Giữ lại", { kind: "ghost", onclick: A.closeModal }),
        A.btn("Gỡ phim", { kind: "danger", onclick: async () => { A.closeModal(); await (A.removeFilm ? A.removeFilm(id) : A.deleteProject(id)); A.render(); } })]);
    const rows = A.projectIds().map((id) => {
      const p = A.project(id), f = ST.on && ST.films[id], c = A.media(id).counts;
      const last = f && f.runs.length ? f.runs[f.runs.length - 1] : null;
      const got = [c.stills ? c.stills + " tranh" : "", c.clips ? c.clips + " clip" : "", c.hasMix ? "bản trộn" : "", c.hasFinal ? "video" : ""].filter(Boolean).join(" · ");
      return h("tr.link", { tabIndex: 0, onclick: () => open(id), onkeydown: (e) => { if (e.key === "Enter") open(id); } },
        h("td", h("span.row", { style: { gap: "7px", flexWrap: "nowrap" } }, h("i.sw", { style: { background: A.filmAccent(p).accent } }), h("b", p.code))),
        h("td", h("b", p.title), A.isBuiltin(id) ? null : h("span.dim", " · tự tạo"), h("div.log", p.logline || "Chưa có tóm tắt.")),
        h("td.num", p.total ? A.tc(p.total) : "–"), h("td.num", p.lines.length), h("td.num", p.shots.length),
        h("td", got || h("span.dim", "chưa có kết quả")),
        h("td", last ? last.id + " · " + A.when(last.updatedAt || last.at) : h("span.dim", "–")),
        h("td", f ? h("span.path", "films/" + f.dirName) : h("span.dim", ST.on ? "đang tạo thư mục" : "trong trình duyệt")),
        h("td", { style: { textAlign: "right" } }, A.isBuiltin(id) ? null : A.btn("", { icon: "trash", small: true, kind: "ghost", title: "Gỡ phim này", onclick: (e) => { e.stopPropagation(); remove(id, p); } })));
    });
    return h("div",
      h("table.tbl.lib",
        h("thead", h("tr", h("th", "Mã"), h("th", "Phim"), h("th.num", "Thời lượng"), h("th.num", "Câu"), h("th.num", "Cảnh"), h("th", "Đã có"), h("th", "Lần chạy gần nhất"), h("th", "Thư mục"), h("th", ""))),
        h("tbody", rows)),
      ST.on ? h("div.banner", h("div", "Mỗi phim một thư mục riêng trong ", h("span.path", ST.info.films), ". Gói kết quả từ molab tự vào đúng thư mục của phim theo mã phim ghi trong gói.")) : null);
  };
  A.newProjectDialog = function () {
    const f = {
      title: h("input.input", { placeholder: "Tên làm việc, ví dụ: Thánh Gióng" }),
      titleEn: h("input.input", { placeholder: "Tên hiện trên video, viết bằng ngôn ngữ của lời kể" }),
      log: h("textarea.input", { rows: 2, placeholder: "Một hoặc hai câu: phim kể chuyện gì, vì sao người xem ở lại." }),
      lang: h("input.input", { placeholder: "Ví dụ: Tiếng Anh (giọng Anh)" }),
      secs: h("input.input", { placeholder: "Tên các phần, cách nhau bằng dấu phẩy. Ví dụ: Mở đầu, Lời thách, Trận đánh, Kết" }),
      look: h("textarea.input", { rows: 2, placeholder: "Phong cách hình ảnh bằng lời: chất liệu, màu, ánh sáng, điều phải tránh." }),
      prompt: h("textarea.input", { rows: 3, placeholder: "Câu tả phong cách bằng tiếng Anh cho model vẽ. Câu này được chép vào mọi tranh của phim." }),
    };
    const make = () => {
      const names = f.secs.value.split(",").map((x) => x.trim()).filter(Boolean);
      A.newProject(f.title.value.trim(), f.log.value.trim(), {
        titleEn: f.titleEn.value.trim(), language: f.lang.value.trim(),
        sections: (names.length ? names : ["Hồi 1"]).map((name, i) => ({ id: i + 1, name, en: "" })),
        style: { look: f.look.value.trim(), prompt: f.prompt.value.trim(), avoid: "", palette: [] } });
      A.closeModal(); A.go("script");
    };
    A.modal("Phim mới", h("div",
      h("div.dim", "Mỗi phim có kịch bản, phong cách, giọng, nhạc, tiêu đề và thư mục riêng. Mọi mục dưới đây sửa lại được sau."),
      h("label.field", "Tên phim"), f.title, h("label.field", "Tên trên video"), f.titleEn,
      h("label.field", "Tóm tắt"), f.log, h("label.field", "Ngôn ngữ lời kể"), f.lang,
      h("label.field", "Các phần của phim"), f.secs,
      h("label.field", "Phong cách hình ảnh"), f.look, h("label.field", "Câu tả phong cách cho model vẽ (tiếng Anh)"), f.prompt), [
      A.btn("Hủy", { kind: "ghost", onclick: A.closeModal }), A.btn("Tạo phim", { kind: "primary", onclick: make })]);
    setTimeout(() => f.title.focus(), 30);
  };

  // ------------------------------------------------------------------ overview
  function tensionChart(p) {
    const T = p.total || 1, X = (t) => (t / T) * 1000, Y = (v) => 100 - ((v - 0.5) / 5) * 100;
    let d = "", bands = "";
    p.timeline.forEach((seg, k) => {
      const v = p.lines[seg.i].int;
      d += (k ? " L" : "M") + X(seg.start).toFixed(1) + " " + Y(v).toFixed(1) + " L" + X(seg.end).toFixed(1) + " " + Y(v).toFixed(1);
    });
    p.sectionSpans.forEach((sp) => {
      if (sp.end > sp.start) bands += `<rect x="${X(sp.start)}" y="0" width="${Math.max(0, X(sp.end) - X(sp.start) - 1.5)}" height="100" fill="${A.secColor(sp.sec.id)}" opacity=".07"/>`;
    });
    const grid = [1, 2, 3, 4, 5].map((v) => `<line class="grid-l" x1="0" x2="1000" y1="${Y(v)}" y2="${Y(v)}" vector-effect="non-scaling-stroke"/>`).join("");
    const first = p.timeline[0], last = p.timeline[p.timeline.length - 1];
    const svg = `<svg viewBox="0 0 1000 100" preserveAspectRatio="none">${bands}${grid}` +
      `<path class="area" d="${d} L${X(last.end)} 100 L${X(first.start)} 100 Z"/>` +
      `<path class="curve" d="${d}" vector-effect="non-scaling-stroke"/></svg>`;
    const cross = h("div.viz-cross", { style: { display: "none" } }), tip = h("div.viz-tip", { style: { display: "none" } });
    const plot = h("div.viz-plot", { html: svg }, cross, tip);
    [1, 2, 3, 4, 5].forEach((v) => plot.appendChild(h("span.viz-y", { style: { top: Y(v) + "%" } }, v)));
    for (let t = 0; t < T; t += T > 600 ? 120 : 60) plot.appendChild(h("span.viz-x", { style: { left: (t / T) * 100 + "%" } }, A.tc(t)));
    plot.addEventListener("mousemove", (e) => {
      const r = plot.getBoundingClientRect(), f = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)), t = f * T;
      const seg = p.timeline.find((s) => t < s.end) || last, ln = p.lines[seg.i];
      cross.style.display = tip.style.display = "block";
      cross.style.left = f * 100 + "%";
      tip.replaceChildren(h("div", h("b", A.tc(t)), " · " + secOf(p, ln.sec).name + " · độ căng " + ln.int + "/5"),
        h("div.muted", "Câu " + (seg.i + 1) + ": " + (ln.text.length > 90 ? ln.text.slice(0, 90) + "…" : ln.text)));
      tip.style.left = f < 0.6 ? "calc(" + f * 100 + "% + 12px)" : "auto";
      tip.style.right = f < 0.6 ? "auto" : "calc(" + (1 - f) * 100 + "% + 12px)";
    });
    plot.addEventListener("mouseleave", () => { cross.style.display = tip.style.display = "none"; });
    plot.addEventListener("click", (e) => {
      const r = plot.getBoundingClientRect();
      A.go("timeline", { t: Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * T });
    });
    return h("div.viz", plot,
      h("div.sec-legend", p.sectionSpans.filter((sp) => sp.lines).map((sp) =>
        h("span", h("i", { style: { background: A.secColor(sp.sec.id) } }), sp.sec.name, h("em.dim", { style: { fontStyle: "normal" } }, " " + A.tc(sp.start))))));
  }
  A.views.overview = function (p) {
    if (!p.lines.length) {
      return h("div", h("div.card", A.empty("script", p.title + " chưa có kịch bản",
        "Viết vài câu thuyết minh đầu tiên; phân cảnh và dòng thời gian tự hiện ra từ đó.",
        h("div.row", A.btn("Viết kịch bản", { kind: "primary", onclick: () => A.go("script") }), A.btn("Phong cách và nhân vật", { onclick: () => A.go("bible") })))));
    }
    const st = p.settings, queued = (k) => A.jobsOf().filter((j) => j.kind === k).length;
    const med = A.media(p.id), mc = med.counts;
    const stillIds = [...new Set(p.shots.map((s) => s.stillId))], stills = stillIds.length;
    const haveStills = stillIds.filter((id) => med.stills[id]).length;
    const haveClips = p.clips.filter((c) => A.clipFor(p, c)).length;
    const chkRows = med.checks && Array.isArray(med.checks.rows) ? med.checks.rows : [];
    const chkPass = chkRows.filter((r) => r[1]).length;
    const edited = Object.keys((p.edits || {}).clips || {}).length + Object.keys((p.edits || {}).stills || {}).length;
    const stage = (n, kind, title, desc, done, statusText) => h("tr", h("td.dim", n), h("td", h("b", title), h("div.dim", desc)),
      h("td", done ? flag("ok", statusText || "Đã có") : statusText ? h("span.muted", statusText)
        : h("span.dim", queued(kind) ? queued(kind) + " việc trong hàng đợi" : "Chưa có")),
      h("td", { style: { textAlign: "right" } }, kind === "script" ? null : A.btn("Xếp hàng", { small: true, title: "Thêm việc này cho cả phim vào hàng đợi molab", onclick: () => A.needMachine(kind, "Cả phim") })));
    const props = [["Mã phim", p.code], ["Định dạng", p.format], ["Ngôn ngữ lời kể", p.language], ["Thời lượng", A.tc(p.total) + (p.measured ? " theo giọng đọc thật" : " ước tính từ độ dài câu")],
      ["Kịch bản", p.lines.length + " câu · " + p.sections.length + " phần · " + p.shots.length + " cảnh"],
      ["Model video", optName("video", st.video)], ["Giọng kể", optName("voice", st.voice)], ["Nhạc", optName("music", st.music)],
      ["Cách dựng", optName("staging", st.staging)]].filter((x) => x[1]);
    const maxDur = Math.max(...p.sectionSpans.map((sp) => sp.end - sp.start));
    return h("div",
      h("div.card.film-head",
        h("div", h("h2", p.title), p.subtitle ? h("div.sub", p.subtitle) : null,
          p.logline ? h("div.log", p.logline) : null,
          h("div.row", A.btn("Mở bàn dựng", { kind: "primary", icon: "play", onclick: () => A.go("timeline", { t: 0 }) }),
            A.btn("Phân cảnh", { onclick: () => A.go("board") }), A.btn("Kịch bản", { onclick: () => A.go("script") }),
            A.btn("Theo dõi molab", { onclick: () => A.go("queue", { sub: Object.assign({}, S.sub, { queue: "track" }) }) }))),
        h("dl.props", props.map(([k, v]) => [h("dt", k), h("dd", v)]))),
      h("div.two",
        h("div.card.pad", h("h3", "Tiến độ sản xuất", h("small", A.hasMedia(p.id) ? "theo kết quả đã nhận" + (med.sourceName ? ", mới nhất " + med.sourceName : "") : "chưa nhận kết quả nào từ molab")),
          h("table.tbl", h("tbody",
            stage(1, "script", "Kịch bản", p.lines.length + " câu, " + p.sections.length + " phần", true, "Có trong xưởng"),
            stage(2, "narration", "Giọng kể", optName("voice", st.voice), p.measured || mc.hasNarration, p.measured ? "Có thời lượng thật" + (med.narrationAudio ? " và file tiếng" : "") : (med.narrationAudio ? "Đã có file tiếng" : "")),
            stage(3, "still", "Tranh khởi đầu", stills + " tranh, " + optName("still", st.still), haveStills === stills && stills > 0, haveStills ? haveStills + "/" + stills + " tranh" : ""),
            stage(4, "clip", "Clip có tiếng", p.clips.length + " clip, " + optName("video", st.video), haveClips === p.clips.length && p.clips.length > 0, haveClips ? haveClips + "/" + p.clips.length + " clip" + (edited ? " · " + edited + " bản đã chỉnh trên máy" : "") : ""),
            stage(5, "mix", "Âm thanh", "Nhạc, tiếng cảnh, hiệu ứng, trộn về −14 LUFS", mc.hasMix, med.mixInfo && med.mixInfo.loudness ? String(med.mixInfo.loudness.I.toFixed(1)).replace(".", ",") + " LUFS" + (med.mixLocal ? " · đang dùng bản trộn lại trên máy" : "") : (med.mixAudio ? "Đã có bản trộn" : "")),
            stage(6, "render", "Dựng phim", "1080p, phụ đề, ảnh bìa", mc.hasFinal, mc.hasFinal ? "Đã có video" : ""),
            stage(7, "checks", "Kiểm tra", "Bảng kiểm tự động trước khi đăng", chkRows.length > 0 && chkPass === chkRows.length, chkRows.length ? "Đạt " + chkPass + "/" + chkRows.length + " mục" : "")))),
        A.estPanel(p, "full")),
      h("div.card.pad", h("h3", "Độ căng theo thời gian", h("small", "bấm vào đồ thị để mở bàn dựng tại đó")), tensionChart(p)),
      h("div.card.pad", h("h3", "Cấu trúc phim"),
        h("table.tbl", h("thead", h("tr", h("th", "Phần"), h("th", "Bắt đầu"), h("th", "Thời lượng"), h("th", ""), h("th.num", "Câu"), h("th.num", "Cảnh"), h("th", "Độ căng cao nhất"))),
          h("tbody", p.sectionSpans.filter((sp) => sp.lines).map((sp) => {
            const ls = p.lines.filter((l) => l.sec === sp.sec.id);
            return h("tr", h("td", h("span.row", { style: { gap: "8px" } }, h("i.sw", { style: { background: A.secColor(sp.sec.id) } }), sp.sec.name, sp.sec.en ? h("span.dim", sp.sec.en) : null)),
              h("td", A.tc(sp.start)), h("td", A.dur(sp.end - sp.start)),
              h("td", h("div.bar", h("i", { style: { width: ((sp.end - sp.start) / maxDur) * 100 + "%", background: A.secColor(sp.sec.id) } }))),
              h("td.num", sp.lines), h("td.num", p.shots.filter((s) => s.sec === sp.sec.id).length),
              h("td", A.dots(Math.max(...ls.map((l) => l.int)))));
          })))));
  };

  // ------------------------------------------------------------------ script
  S.openLines = S.openLines || {};
  A.views.script = function (p) {
    const ov = ((S.overrides[S.projectId] || {}).lines) || {}, custom = !A.isBuiltin(S.projectId), ST = A.store || {};
    const list = h("div");
    const autosize = (ta) => { ta.style.height = "auto"; ta.style.height = ta.scrollHeight + 2 + "px"; };
    p.sections.forEach((sec) => {
      const idx = p.lines.map((l, i) => (l.sec === sec.id ? i : -1)).filter((i) => i >= 0);
      if (S.filterSec && S.filterSec !== sec.id) return;
      const span = p.sectionSpans.find((x) => x.sec.id === sec.id);
      list.appendChild(h("div.sec-head", h("i", { style: { background: A.secColor(sec.id) } }), h("h3", sec.name),
        sec.en ? h("span.dim", sec.en) : null, h("span.dim", idx.length ? A.tc(span.start) + " · " + A.dur(span.end - span.start) : "chưa có câu")));
      idx.forEach((i) => {
        const ln = p.lines[i], seg = p.timeline[i];
        const ta = h("textarea", { value: ln.text, rows: 1, spellcheck: false,
          oninput: () => autosize(ta),
          onchange: () => { A.editLine(i, { text: ta.value.trim() }); A.renderSoon(); } });
        A.after(() => autosize(ta));
        const meta = h("div.line-meta",
          h("select", { title: "Cách đọc", onchange: (e) => { A.editLine(i, { voice: e.target.value }); A.renderSoon(); } },
            Object.keys(A.VOICES).map((v) => h("option", { value: v, selected: v === ln.voice }, A.VOICES[v].name))),
          h("span", "nghỉ"), h("input", { type: "number", step: 0.1, min: 0, max: 5, value: ln.pause, title: "Khoảng lặng sau câu (giây)",
            onchange: (e) => { A.editLine(i, { pause: Math.max(0, +e.target.value || 0) }); A.renderSoon(); } }),
          h("span.dots.pick", { title: "Độ căng " + ln.int + "/5" }, [1, 2, 3, 4, 5].map((v) =>
            h("i" + (v <= ln.int ? ".on" : ""), { onclick: () => { A.editLine(i, { int: v }); A.render(); } }))),
          ln.sfx.map((x) => h("button.chip", { title: "Bấm để gỡ hiệu ứng này khỏi câu", onclick: () => { A.editLine(i, { sfx: ln.sfx.filter((y) => y !== x) }); A.render(); } }, A.sfxName(p, x) + " ×")),
          h("select", { title: "Gắn một hiệu ứng âm thanh vào cuối câu này", onchange: (e) => { if (e.target.value) { A.editLine(i, { sfx: ln.sfx.concat([e.target.value]) }); A.render(); } } },
            h("option", { value: "" }, "+ hiệu ứng"), A.sfxList(p).filter((x) => !ln.sfx.includes(x[0])).map((x) => h("option", { value: x[0] }, x[1]))),
          h("span", A.dur(seg.end - seg.start)),
          A.btn((ln.shots.length || "không") + " cảnh", { small: true, kind: "ghost", onclick: () => { S.openLines[i] = !S.openLines[i]; A.render(); } }));
        const shots = S.openLines[i] ? h("div.line-shots", ln.shots.length ? p.shots.filter((s) => s.line === i).map((s) =>
          h("div.line-shot", { title: "Mở cảnh này trong bảng phân cảnh", onclick: () => A.go("board", { sel: s.id, filterSec: 0 }) },
            h("div", h("b", s.id), h("div.dim", { style: { fontSize: "11px" } }, A.tc(s.start) + " · " + A.dur(s.dur))),
            h("div", A.picText(p, s) ? A.picText(p, s).slice(0, 260) + (A.picText(p, s).length > 260 ? "…" : "") : h("span.dim", "Chưa có lời tả tranh: bấm để viết."))))
          : h("div.dim", "Câu này không đổi hình: cảnh trước kéo dài qua nó.")) : null;
        list.appendChild(h("div.line" + (ov[i] ? ".edited" : ""), { "data-text": ln.text.toLowerCase() },
          h("div.line-no", h("b", String(i + 1).padStart(2, "0")), h("i", A.tc(seg.start))), h("div", ta, meta, shots)));
      });
    });
    if (custom) {
      const ta = h("textarea.input", { rows: 2, placeholder: "Câu thuyết minh tiếp theo…" });
      const sel = h("select.input", { style: { width: "200px" } }, p.sections.map((s) => h("option", { value: s.id, selected: s.id === p.sections[p.sections.length - 1].id }, s.name)));
      list.appendChild(h("div", { style: { marginTop: "20px" } }, h("label.field", "Thêm câu"), ta,
        h("div.row", { style: { marginTop: "8px" } }, sel,
          A.btn("Thêm câu", { kind: "primary", icon: "plus", onclick: () => { if (ta.value.trim()) { A.addLine(+sel.value, ta.value.trim()); A.render(); } } }),
          A.btn("Thêm phần mới", { onclick: () => { A.addSection(); A.render(); } }))));
    }
    const search = h("input.input", { placeholder: "Tìm trong kịch bản", value: S.query || "", oninput: (e) => {
      S.query = e.target.value; const q = S.query.trim().toLowerCase();
      list.querySelectorAll(".line").forEach((el) => { el.style.display = !q || el.dataset.text.includes(q) ? "" : "none"; el.classList.toggle("hit", !!q && el.dataset.text.includes(q)); });
    } });
    if (S.query) A.after(() => search.dispatchEvent(new Event("input")));
    const nEdit = Object.keys(ov).length;
    const exportJson = () => {
      const blob = new Blob([JSON.stringify({ title: p.title, lines: p.lines }, null, 1)], { type: "application/json" });
      const a = h("a", { href: URL.createObjectURL(blob), download: p.code + "_kich_ban.json" });
      document.body.appendChild(a); a.click(); a.remove();
    };
    return h("div",
      A.toolbar(nEdit ? nEdit + " câu đã sửa so với bản gốc" + (ST.on ? ", lưu trong film.json của phim." : ", lưu trong trình duyệt này.") : p.lines.length + " câu · " + A.tc(p.total),
        h("div.search", A.icon("search", 14), search),
        nEdit ? A.btn("Bỏ " + nEdit + " chỗ sửa", { kind: "danger", onclick: () => { A.resetOverrides(); A.render(); } }) : null,
        A.btn("Xuất .json", { icon: "download", onclick: exportJson, title: "Tải kịch bản hiện tại về máy" })),
      h("div.script",
        h("div.sec-nav", h("button" + (!S.filterSec ? ".on" : ""), { onclick: () => { S.filterSec = 0; A.render(); } }, h("i", { style: { background: "var(--text-3)" } }), "Cả phim", h("em", A.tc(p.total))),
          p.sectionSpans.map((sp) => h("button" + (S.filterSec === sp.sec.id ? ".on" : ""), { onclick: () => { S.filterSec = sp.sec.id; A.render(); } },
            h("i", { style: { background: A.secColor(sp.sec.id) } }), sp.sec.name, h("em", sp.lines ? A.tc(sp.end - sp.start) : "–")))),
        p.lines.length || custom ? list : A.empty("script", "Chưa có câu nào")));
  };

  // ------------------------------------------------------------------ shot list
  A.REVIEW = [["", "Chưa xem"], ["ok", "Duyệt"], ["redo", "Làm lại"]];
  const REVIEW = A.REVIEW;
  // what exists for a shot or unit: picture, clip, how many takes, edited on this machine
  A.shotState = function (p, s) {
    const mem = s.members || [s], clip = A.clipFor(p, s);
    const takes = A.versions ? A.versions("clips", s.id).length : 0;
    const e = p.edits || {};
    return { still: mem.every((m) => A.stillFor(p, m)), clip: !!(clip && clip.video), takes,
      edited: !!((e.clips || {})[s.id] || mem.some((m) => (e.stills || {})[m.stillId])),
      local: !!(clip && clip.run === "local") };
  };
  A.views.board = function (p) {
    const items = p.clips.filter((s) => !S.filterSec || s.sec === S.filterSec);
    const mode = A.sub("board", "grid"), unitWord = p.settings.staging === "scene" ? " clip" : " cảnh";
    const pick = (s) => { S.sel = s.id; A.render(); };
    let body;
    if (mode === "list") {
      const rows = []; let lastSec = null;
      items.forEach((s) => {
        if (s.sec !== lastSec) {
          lastSec = s.sec; const n = items.filter((x) => x.sec === s.sec);
          rows.push(h("tr.secrow", h("td", { colSpan: 7 }, h("i.sw", { style: { background: A.secColor(s.sec), marginRight: "8px" } }), secOf(p, s.sec).name,
            h("span", n.length + unitWord + " · " + A.dur(n.reduce((a, b) => a + b.dur, 0))))));
        }
        const rev = (p.shotNotes[s.id] || {}).review || "", stt = A.shotState(p, s), url = A.stillFor(p, (s.members || [s])[0]);
        rows.push(h("tr.link" + (S.sel === s.id ? ".sel" : ""), { onclick: () => pick(s) },
          h("td.thumb-cell", url ? h("img.thumb", { src: url, loading: "lazy", alt: s.id }) : h("div.thumb.none", "chưa vẽ")),
          h("td", h("b", s.id), h("div.dim", A.tc(s.start))), h("td.num", A.dur(s.dur)),
          h("td", h("div.txt", p.lines[s.line].text), h("div.pic", A.picText(p, (s.members || [s])[0]))),
          h("td", stt.clip ? flag("ok", "clip" + (stt.takes > 1 ? " · " + stt.takes + " bản" : "")) : stt.still ? h("span.muted", "có tranh") : h("span.dim", "chưa có"),
            stt.edited ? h("div.dim", "đã chỉnh trên máy") : null),
          h("td", A.dots(s.int)), h("td", flag(rev, (REVIEW.find((r) => r[0] === rev) || REVIEW[0])[1]))));
      });
      body = h("table.tbl.shots", h("thead", h("tr", h("th", ""), h("th", "Cảnh"), h("th.num", "Dài"), h("th", "Lời kể và tranh"), h("th", "Đã có"), h("th", "Độ căng"), h("th", "Đánh giá"))), h("tbody", rows));
    } else {
      body = h("div.grid.board", { style: { "--cardw": (S.cardw || 230) + "px" } });
      let lastSec = null;
      items.forEach((s) => {
        if (s.sec !== lastSec) {
          lastSec = s.sec;
          const n = items.filter((x) => x.sec === s.sec);
          body.appendChild(h("div.board-sec", h("i", { style: { background: A.secColor(s.sec) } }), secOf(p, s.sec).name,
            h("span", n.length + unitWord + " · " + A.dur(n.reduce((a, b) => a + b.dur, 0)))));
        }
        const rev = (p.shotNotes[s.id] || {}).review || "", mem = s.members, stt = A.shotState(p, s);
        const pic = mem ? h("div.frame", h("div.film", mem.map((m) => {
          const u = A.stillFor(p, m);
          return u ? h("div.media-cell", h("img", { src: u, alt: m.id, loading: "lazy" }), h("div.slate-cap", m.id))
            : h("div.slate", h("div.slate-cap", m.id), h("div.slate-txt", A.picText(p, m)));
        })), stt.clip ? h("span.frame-badge.vid", "clip") : null)
          : frameOf(p, s);
        body.appendChild(h("div.shot" + (S.sel === s.id ? ".sel" : ""), { onclick: () => pick(s) }, pic,
          h("div.shot-top", h("b", s.id), h("span", A.tc(s.start)), h("span", A.dur(s.dur)), h("span.grow"),
            mem ? h("span", mem.length + " cảnh") : null, stt.edited ? h("span", { title: "Có bản chỉnh trên máy này" }, "đã chỉnh") : null,
            stt.takes > 1 ? h("span", { title: stt.takes + " bản làm của clip này" }, stt.takes + " bản") : null,
            A.dots(s.int), h("i.rev" + (rev ? "." + rev : ""), { title: (REVIEW.find((r) => r[0] === rev) || REVIEW[0])[1] })),
          h("div.shot-txt", p.lines[s.line].text)));
      });
    }
    const marks = Object.values(p.shotNotes), nOk = marks.filter((m) => m.review === "ok").length, nRedo = marks.filter((m) => m.review === "redo").length;
    return h("div",
      h("div.toolbar",
        h("select.input", { style: { width: "auto", minWidth: "150px" }, onchange: (e) => { S.filterSec = +e.target.value; A.render(); } },
          [h("option", { value: 0, selected: !S.filterSec }, "Cả phim · " + p.clips.length + unitWord)].concat(p.sections.map((s) => h("option", { value: s.id, selected: S.filterSec === s.id }, s.name)))),
        nOk || nRedo ? h("span.note", nOk + " đã duyệt · " + nRedo + " cần làm lại") : null,
        nRedo ? A.btn("Xếp hàng " + nRedo + " cảnh làm lại", { small: true, onclick: () => A.queueRedoShots() }) : null,
        h("span.grow"),
        A.seg([["shot", "Từng cảnh"], ["scene", "Phân đoạn"]], p.settings.staging, (v) => { A.setSetting("staging", v); S.sel = null; A.render(); }),
        A.seg([["grid", "Lưới"], ["list", "Danh sách"]], mode, (v) => { S.sub.board = v; A.save(); A.render(); }),
        mode === "grid" ? A.seg([[170, "Nhỏ"], [230, "Vừa"], [330, "Lớn"]], S.cardw || 230, (v) => { S.cardw = v; A.render(); }) : null),
      items.length ? body : A.empty("board", "Chưa có cảnh nào", "Cảnh sinh ra từ kịch bản: mỗi câu có một hoặc vài cảnh.",
        A.btn("Mở kịch bản", { kind: "primary", onclick: () => A.go("script") })));
  };
})(window.AVP);

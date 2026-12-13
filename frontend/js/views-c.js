// views-c.js - publish page, and "Chuẩn nghề": the film measured against craft rules taken from the best work in the genre.
// The rules themselves (targets, sources) live in craft.js; this file only measures and shows.
(function (A) {
  "use strict";
  const h = A.h, S = A.state;
  const STATE = { ok: ["Đạt", "check", "var(--good)"], warn: ["Cần xem lại", "warn", "var(--warning)"],
    info: ["Tự kiểm", "search", "var(--text-3)"], na: ["Chưa đo được", "plug", "var(--text-3)"] };
  const num = (x, d) => (x == null || isNaN(x) ? "–" : x.toFixed(d == null ? 1 : d).replace(".", ","));
  A.fmt = { num };

  A.views.craft = function (p) {
    const m = A.metrics(p);
    if (!m) return h("div", A.empty("check", p.title + " chưa có gì để đo", "Chuẩn nghề được đo trên kịch bản và phân cảnh của từng phim."));
    const rules = (A.CRAFT_RULES || []).map((r) => Object.assign({}, r, r.check ? r.check(m, p) : { state: "info", value: "" }));
    const count = (st) => rules.filter((r) => r.state === st).length;
    const file = h("input", { type: "file", accept: ".json,application/json", style: { display: "none" }, onchange: (e) => {
      const f = e.target.files[0]; if (!f) return;
      const rd = new FileReader();
      rd.onload = () => { let err; try { err = A.setTiming(JSON.parse(rd.result)); } catch (x) { err = "Không đọc được file: không phải JSON hợp lệ."; }
        A.toast(err || "Đã nạp thời lượng thật của giọng đọc."); A.render(); };
      rd.readAsText(f);
    } });
    const groups = [...new Set(rules.map((r) => r.group))];
    const maxAsl = Math.max(...m.byInt.map((b) => b.asl), 1);
    const state = (st) => { const s = STATE[st] || STATE.info; return h("span.row", { style: { gap: "6px", flexWrap: "nowrap", whiteSpace: "nowrap" } },
      h("span", { style: { color: s[2], display: "inline-flex" } }, A.icon(s[1], 14)), s[0]); };
    return h("div",
      A.toolbar("Mỗi quy tắc ghi con số chuẩn và nguồn của nó; cột \"" + p.code + "\" là số đo trên kịch bản và phân cảnh của phim này.", file,
        p.measured ? A.btn("Bỏ thời lượng thật", { kind: "ghost", onclick: () => { A.setTiming(null); A.render(); } }) : null,
        A.btn("Nạp narration.json", { icon: "download", title: "File thời lượng giọng đọc do notebook tạo ở bước 1", onclick: () => file.click() })),
      h("div.banner" + (p.measured ? "" : ".warn"), A.icon(p.measured ? "check" : "warn", 16),
        p.measured ? h("div", h("b", "Đang dùng thời lượng thật của giọng đọc"), p.timing.voice ? " (" + p.timing.voice + ")" : "", ". Câu đã sửa trong giao diện này chưa có trong số đo.")
          : h("div", h("b", "Thời lượng đang là ước tính từ độ dài câu. "), "Nhịp đọc và mọi mốc thời gian chỉ gần đúng. Nạp file narration.json của notebook (bước 1) để đo bằng giọng đọc thật.")),
      h("div.grid.tiles",
        h("div.card.tile", h("div.k", "Nhịp đọc"), h("div.v", num(m.wpm, 0)), h("div.s", "từ mỗi phút khi đang nói · " + num(m.wpmAll, 0) + " tính cả khoảng lặng")),
        h("div.card.tile", h("div.k", "Độ dài cảnh trung bình"), h("div.v", num(m.asl) + " s"), h("div.s", "trung vị " + num(m.median) + " s · dài nhất " + m.longest.id + " " + num(m.longest.dur) + " s")),
        h("div.card.tile", h("div.k", "Đổi hình"), h("div.v", num(m.cutsPerMin)), h("div.s", "lần mỗi phút · " + m.over8 + " cảnh dài hơn 8 giây")),
        h("div.card.tile", h("div.k", "Khoảng lặng"), h("div.v", num(m.silence * 100, 0) + "%"), h("div.s", "thời lượng không có lời · lặng dài nhất " + num(m.pause.gap) + " s sau câu " + m.pause.after)),
        h("div.card.tile", h("div.k", "Quy tắc"), h("div.v", count("ok") + "/" + (count("ok") + count("warn"))), h("div.s", "đạt trong số đo được · " + count("info") + " mục tự kiểm"))),
      h("div.grid.cols-2",
        h("div.card.pad", h("h3", "Độ dài cảnh theo độ căng", h("small", "cảnh căng hơn nên ngắn hơn")),
          m.byInt.filter((b) => b.n).map((b) => h("div.meter", h("div", "Độ căng " + b.int, h("span.dim", " · " + b.n + " cảnh")),
            h("div.bar", h("i", { style: { width: (b.asl / maxAsl) * 100 + "%" } })), h("div.mono", { style: { textAlign: "right" } }, num(b.asl) + " s")))),
        h("div.card.pad", h("h3", "Theo từng phần"),
          h("table.tbl", h("thead", h("tr", h("th", "Phần"), h("th.num", "Dài"), h("th.num", "% phim"), h("th.num", "Cảnh TB"), h("th.num", "Từ/phút"), h("th.num", "Độ căng"))),
            h("tbody", m.sections.map((x) => h("tr", h("td", h("span.row", { style: { gap: "8px", flexWrap: "nowrap" } }, h("i.sw", { style: { background: A.secColor(x.sec.id) } }), x.sec.name)),
              h("td.num", A.tc(x.dur)), h("td.num", num(x.share * 100, 0)), h("td.num", num(x.asl) + " s"), h("td.num", num(x.wpm, 0)), h("td.num", num(x.int)))))))),
      rules.length ? groups.map((g) => h("div.card.pad", h("h3", g),
        h("table.tbl.craft", h("thead", h("tr", h("th", "Quy tắc"), h("th", "Chuẩn"), h("th", p.code), h("th", "Kết quả"))),
          h("tbody", rules.filter((r) => r.group === g).map((r) => h("tr",
            h("td", h("b", r.name), r.why ? h("div.dim", { style: { fontSize: "12.5px" } }, r.why) : null),
            h("td", r.target, r.url ? h("div", h("a.src", { href: r.url, target: "_blank", rel: "noopener noreferrer" }, r.source || "nguồn"), r.conf ? h("span.dim", " · " + r.conf) : null) : null),
            h("td", r.value || h("span.dim", "–"), r.fix && r.state === "warn" ? h("div.dim", { style: { fontSize: "12.5px" } }, r.fix) : null),
            h("td", state(r.state))))))))
        : h("div.card", A.empty("search", "Chưa có bộ quy tắc", "Bộ quy tắc được nạp từ js/craft.js.")));
  };

  // ------------------------------------------------------------------ publish
  // A rough cut made on this machine: every shot in its slot (clip in use, else its picture, else grey), straight
  // cuts, the mix in use underneath. Good for judging rhythm; the 1080p master with dissolves is made on molab.
  A.roughCut = async function (height) {
    const p = A.project(), med = A.media(p.id);
    const segs = p.shots.map((s) => {
      const clip = A.clipFor(p, s), still = A.versionInUse("stills", s.stillId);
      return { id: s.id, frames: Math.max(1, Math.round(s.end * 24) - Math.round(s.start * 24)), video: clip && clip.src ? clip.src : null,
        offset: clip ? clip.offset || 0 : 0, still: still ? still.src : null };
    });
    try { await A.localJob("assemble", { segments: segs, audio: med.mixSrc || med.narrSrc || null, height: height || 540 }); A.toast("Đang dựng bản xem thử " + (height || 540) + "p trên máy này."); }
    catch (e) { A.toast(e.message); }
    A.render();
  };
  A.views.deliver = function (p) {
    const med = A.media(p.id), on = A.store && A.store.on, P = A.production(p), own = p.production || {}, st = p.settings;
    const job = on ? A.jobFor("assemble") : null;
    const exportsList = (med.exports || []).slice().reverse();
    const chkRows = med.checks && Array.isArray(med.checks.rows) ? med.checks.rows : [], chkPass = chkRows.filter((r) => r[1]).length;
    const newestLocal = exportsList[0];
    const useLocal = newestLocal && (!med.finalVideo || newestLocal.at > (med.finalAt || 0));
    const mainUrl = useLocal ? A.mediaUrl(newestLocal.src) : med.finalVideo;
    const limited = [];
    Object.keys(A.ENGINES).forEach((k) => { const o = A.ENGINES[k].options.find((x) => x.id === st[k]); if (o && o.lic === "limited") limited.push(o.name); });
    const haveClips = p.clips.filter((c) => A.clipFor(p, c)).length;
    const link = (src, text) => h("a.src", { href: A.mediaUrl(src) + "?dl=1", download: src.split("/").pop() }, text || src.split("/").pop());
    const F = A.field, list = (v) => (Array.isArray(v) ? v.join("\n") : v || ""), lines = (t) => t.split("\n").map((x) => x.trim()).filter(Boolean);
    const shotsSel = h("select.input", { onchange: (e) => { A.setFilm({ thumbShot: e.target.value }); A.renderSoon(); } },
      [h("option", { value: "" }, "Để notebook tự chọn")].concat(p.shots.filter((s) => s.stillId === s.id).map((s) => h("option", { value: s.id, selected: (p.thumbShot || own.thumbShot) === s.id }, s.id + " · " + p.lines[s.line].text.slice(0, 50)))));
    return h("div",
      A.toolbar(haveClips + "/" + p.clips.length + " clip · " + (med.counts.hasMix ? "có bản trộn" : "chưa có bản trộn") + " · " + (med.finalVideo ? "có video từ molab" : "chưa có video từ molab"),
        on ? A.btn(job ? "Đang dựng…" : "Dựng bản xem thử 540p", { disabled: !!job, onclick: () => A.roughCut(540) }) : null,
        on ? A.btn("720p", { disabled: !!job, title: "Bản xem thử 720p, lâu hơn", onclick: () => A.roughCut(720) }) : null, on ? A.where("local") : null,
        A.btn("Dựng bản 1080p", { kind: "primary", title: "Bản chính 1080p có chuyển mờ, phụ đề, ảnh bìa và bảng kiểm tra", onclick: () => { A.needMachine("render", "Cả phim"); } }), A.where("molab")),
      limited.length ? h("div.banner.warn", A.icon("warn", 16), h("div", h("b", "Chưa đăng kiếm tiền được với lựa chọn hiện tại: "), limited.join(", ") + " có giấy phép chỉ cho thử nghiệm. Phải rà giấy phép hoặc đổi model trước khi phát hành thương mại.")) : null,
      h("div.two",
        h("div.card.pad", h("h3", "Bản xem", h("small", !mainUrl ? "" : useLocal ? "bản xem thử dựng trên máy này lúc " + A.when(newestLocal.at) : "video từ molab (" + (med.finalKind === "preview" ? "bản xem thử" : "bản chính") + (med.finalRun ? ", " + med.finalRun : "") + ")")),
          mainUrl ? h("video.media-preview", { src: mainUrl, controls: true, playsInline: true })
            : h("div.dim", "Chưa có video nào. Dựng bản xem thử trên máy này từ những gì đang có, hoặc xếp hàng dựng bản 1080p trên molab."),
          job ? h("div.row", { style: { marginTop: "8px" } }, h("i.dot.live"), job.msg, h("div.prog", { style: { flex: 1 } }, h("i", { style: { width: (job.progress || 0) * 100 + "%" } }))) : null,
          h("div.dim", { style: { marginTop: "8px" } }, "Bản xem thử trên máy: cắt thẳng, không chuyển mờ, không phụ đề; cảnh chưa có clip hiện bằng tranh, chưa có tranh thì nền xám.")),
        h("div.card.pad", h("h3", "Kiểm tra tự động", h("small", chkRows.length ? chkPass + "/" + chkRows.length + " đạt" + (med.checks.run ? " · " + med.checks.run : "") : "chạy cùng bước dựng 1080p trên molab")),
          chkRows.length ? h("table.tbl", h("tbody", chkRows.map(([name, ok, detail]) => h("tr",
            h("td", h("span.row", { style: { gap: "6px", flexWrap: "nowrap" } }, h("i.rev" + (ok ? ".ok" : ".redo")), name)), h("td.dim", detail || (ok ? "Đạt" : "Chưa đạt"))))))
            : h("div.dim", "Chưa có bảng kiểm tra cho phim này."),
          h("div.row", { style: { marginTop: "10px" } }, A.btn("Mở chuẩn nghề", { small: true, onclick: () => A.go("craft") })))),
      h("div.two",
        h("div.card.pad", h("h3", "File của " + p.code, on ? h("span", { style: { marginLeft: "auto" } }, A.btn("Mở thư mục exports", { small: true, onclick: () => A.reveal("exports") })) : null),
          h("table.tbl", h("tbody",
            med.finalVideo && on ? h("tr", h("td", "Video từ molab"), h("td", h("a.src", { href: med.finalVideo + "?dl=1" }, "tải về")), h("td.dim", med.finalRun || "")) : null,
            exportsList.slice(0, 6).map((x) => h("tr", h("td", "Bản xem thử trên máy"), h("td", link(x.src)), h("td.dim", A.when(x.at) + " · " + A.size(x.size)))),
            Object.keys(med.srt || {}).map((lang) => h("tr", h("td", "Phụ đề " + lang.toUpperCase()), h("td", link(med.srt[lang])), h("td"))),
            med.notes ? h("tr", h("td", "Ghi chú đăng video"), h("td", h("a.src", { href: med.notes + "?dl=1" }, "tải về")), h("td")) : null)),
          !med.finalVideo && !exportsList.length && !Object.keys(med.srt || {}).length ? h("div.dim", "Chưa có file nào.") : null,
          (med.thumbs || []).length ? [h("label.field", "Ảnh bìa từ molab"), h("div.thumbs", med.thumbs.map((t) => h("a", { href: t, target: "_blank", rel: "noopener" }, h("img", { src: t, loading: "lazy" }))))] : null),
        h("div.card.pad", h("h3", "Ảnh bìa và phụ đề"),
          h("label.field", "Cảnh dùng làm ảnh bìa"), shotsSel,
          h("label.field", "Chữ trên ảnh bìa (tối đa vài từ; mỗi dòng một hàng chữ)"), F.area(p.thumbText || own.thumbText, 2, (v) => A.setFilm({ thumbText: v })),
          h("label.field", "Phụ đề thứ hai (tiếng Việt)"),
          h("div", P.linesVi ? "Đã có đủ " + P.linesVi.length + " câu dịch." : (own.linesVi || []).length ? "Bản dịch có " + own.linesVi.length + " câu, kịch bản có " + p.lines.length + " câu: chưa khớp nên chưa dùng được." : "Chưa có bản dịch: phụ đề thứ hai sẽ lặp lại lời gốc."),
          F.area(list(own.linesVi), 5, (v) => A.setProduction({ linesVi: lines(v) }), "Mỗi dòng một câu, đúng thứ tự và đủ " + p.lines.length + " câu."))),
      h("div.card.pad", h("h3", "Thông tin đăng video của " + p.title, h("small", "notebook ghi các mục này vào file ghi chú đăng video")),
        h("div.two", { style: { background: "none", border: 0, gap: "16px" } },
          h("div", { style: { background: "none" } },
            h("label.field", "Tên phim trên video"), F.line(own.title || p.titleEn, (v) => A.setProduction({ title: v })),
            h("label.field", "Dòng phụ"), F.line(own.subtitle != null ? own.subtitle : p.subtitle, (v) => A.setProduction({ subtitle: v })),
            h("label.field", "Tiêu đề khi đăng"), F.line(own.videoTitle, (v) => A.setProduction({ videoTitle: v })),
            h("label.field", "Các tiêu đề để thử, mỗi dòng một tiêu đề"), F.area(list(own.titleCandidates), 3, (v) => A.setProduction({ titleCandidates: lines(v) }))),
          h("div", { style: { background: "none" } },
            h("label.field", "Mô tả ngắn (ngôn ngữ của video)"), F.area(own.loglineEn, 3, (v) => A.setProduction({ loglineEn: v })),
            h("label.field", "Thẻ, cách nhau bằng dấu phẩy"), F.area(own.tags, 2, (v) => A.setProduction({ tags: v })),
            h("label.field", "Nguồn tư liệu, mỗi dòng một nguồn"), F.area(list(own.sources), 3, (v) => A.setProduction({ sources: lines(v) })),
            h("label.field", "Những điểm phải tự kiểm chứng trước khi đăng"), F.line(own.factCheck, (v) => A.setProduction({ factCheck: v }))))));
  };
})(window.AVP);

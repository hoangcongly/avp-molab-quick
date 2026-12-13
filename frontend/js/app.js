// app.js - the frame of the application: page bar, film menu, docked inspector, status line, keyboard, render loop.
(function (A) {
  "use strict";
  const h = A.h, S = A.state;
  const PAGES = [["overview", "Tổng quan"], ["script", "Kịch bản"], ["board", "Phân cảnh"], ["timeline", "Dựng"], ["sound", "Âm thanh"],
    ["bible", "Mỹ thuật"], ["queue", "Chạy máy"], ["craft", "Kiểm tra"], ["deliver", "Xuất bản"]];
  const TITLES = Object.assign(Object.fromEntries(PAGES), { engines: "Chạy máy", library: "Tất cả phim" });
  let after = [], lastView = null, soon = 0, statusEl = null, menuOpen = false;
  A.after = (fn) => after.push(fn);
  A.go = function (view, extra) {
    A.stopPlay(); S.sel = null; S.view = view; menuOpen = false; Object.assign(S, extra || {}); A.save(); A.render();
  };
  A.renderSoon = function () { clearTimeout(soon); soon = setTimeout(A.render, 350); };   // lets a pending click land first

  A.modal = function (title, body, actions) {
    const m = document.getElementById("modal");
    m.replaceChildren(h("div.modal-box", { onclick: (e) => e.stopPropagation() }, h("h3", title), body,
      h("div.row", { style: { justifyContent: "flex-end", marginTop: "16px" } }, actions)));
    m.classList.add("open"); m.onclick = A.closeModal;
  };
  A.closeModal = () => document.getElementById("modal").classList.remove("open");

  // ---- every film wears its own accent, taken from its palette and lifted until it reads on the dark panels
  const rgb = (hex) => { const m = /^#?([0-9a-f]{6})$/i.exec(hex || ""); if (!m) return null; const n = parseInt(m[1], 16); return [n >> 16, (n >> 8) & 255, n & 255]; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const hex = (c) => "#" + c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
  A.filmAccent = function (p) {
    const cands = [p.accent].concat(((p.style || {}).palette || []).map((x) => x[1])).map(rgb).filter(Boolean);
    if (!cands.length) return { accent: "#d4d4d4", ink: "#161616" };
    const chroma = (c) => Math.max(...c) - Math.min(...c);
    let c = p.accent && rgb(p.accent) ? rgb(p.accent) : cands.slice().sort((a, b) => chroma(b) * (0.4 + lum(b)) - chroma(a) * (0.4 + lum(a)))[0];
    const base = lum([31, 31, 31]);
    for (let k = 0; k < 12 && (lum(c) + 0.05) / (base + 0.05) < 5.2; k++) c = c.map((v) => v + (255 - v) * 0.14);
    return { accent: hex(c), ink: lum(c) > 0.3 ? "#16130c" : "#ffffff" };
  };

  // ---- status line: where the film is saved, what molab last reported, what this machine is doing
  const fmtAge = (s) => (s < 90 ? Math.round(s) + " giây" : s < 5400 ? Math.round(s / 60) + " phút" : Math.round(s / 3600) + " giờ");
  A.fmtAge = fmtAge;
  A.renderStatus = function () {
    if (!statusEl) return;
    const ST = A.store || {}, p = A.project(), kids = [];
    if (S.view === "library") {
      kids.push(h("span", ST.on ? "Thư mục phim: " + ST.info.films : "Đang mở thẳng từ file: dữ liệu chỉ nằm trong trình duyệt này"));
    } else if (ST.on) {
      const f = ST.films[p.id];
      kids.push(h("span", { title: f ? f.dir : "" }, h("i.dot" + (ST.saveError || ST.lost ? ".bad" : ".ok")),
        ST.lost ? "Mất kết nối với máy chủ trên máy này" : ST.saveError ? "Chưa lưu được: " + ST.saveError : h("span", "Lưu tại ", h("b", "films/" + (f ? f.dirName : "…")))));
      const st = A.molabStatus(p.id);
      if (st) {
        const j = st.job, live = st.age < 150, run = j && !j.finished;
        kids.push(h("button", { onclick: () => A.go("queue", { sub: Object.assign({}, S.sub, { queue: "track" }) }), title: "Mở bảng theo dõi" },
          h("i.dot" + (run ? (live ? ".live" : ".warn") : "")),
          run ? h("span", "molab: " + j.label + " ", h("b", j.done + "/" + j.total), j.avgS ? " · " + String(j.avgS).replace(".", ",") + " giây mỗi cái" : "", j.etaS ? " · còn khoảng " + fmtAge(j.etaS) : "")
            : h("span", "molab: " + (j ? (j.note || "đã xong") : "đang mở, chưa chạy việc nào")),
          run ? h("div.prog", h("i", { style: { width: (j.total ? (j.done / j.total) * 100 : 0) + "%" } })) : null,
          h("span.dim", live ? "" : "tín hiệu cuối " + fmtAge(st.age) + " trước")));
      } else kids.push(h("button", { onclick: () => A.go("queue", { sub: Object.assign({}, S.sub, { queue: "track" }) }) }, h("i.dot"), "molab: chưa có tín hiệu"));
      const job = (ST.jobs || []).slice().reverse().find((j) => j.status === "running" || j.status === "waiting");
      if (job) kids.push(h("span", h("i.dot.live"), "Máy này: " + job.msg, h("div.prog", h("i", { style: { width: (job.progress || 0) * 100 + "%" } }))));
    } else {
      kids.push(h("span", h("i.dot.warn"), "Đang mở thẳng từ file: chỉ lưu trong trình duyệt. Chạy mo_xuong_phim.bat để có thư mục phim, tự nhận kết quả và công cụ chỉnh sửa."));
    }
    kids.push(h("span.grow"));
    if (ST.pending) kids.push(h("button", { onclick: () => { ST.pending = false; A.render(); } }, h("i.dot.warn"), h("b", "Có dữ liệu mới: bấm để làm mới")));
    const ev = (ST.events || [])[(ST.events || []).length - 1];
    if (ev && (!p || ev.film === p.code || S.view === "library")) kids.push(h("span", { title: new Date(ev.t * 1000).toLocaleString("vi-VN") }, ev.text));
    statusEl.replaceChildren(...kids);
  };

  function filmMenu(p) {
    const ST = A.store || {};
    return h("div.menu" + (menuOpen ? ".open" : ""), { onclick: (e) => e.stopPropagation() },
      A.projectIds().map((id) => {
        const q = A.project(id), f = ST.on && ST.films[id];
        return h("button" + (id === S.projectId && S.view !== "library" ? ".on" : ""), { onclick: () => { S.projectId = id; A.go(S.view === "library" ? "overview" : S.view); } },
          h("span.c", q.code), h("span.t", q.title), h("span.m", (q.total ? A.tc(q.total) : "chưa có lời") + (f && f.runs.length ? " · " + f.runs.length + " lần chạy" : "")));
      }),
      h("div.foot", A.btn("Tất cả phim", { small: true, onclick: () => A.go("library") }),
        A.btn("Phim mới", { small: true, icon: "plus", onclick: () => { menuOpen = false; A.newProjectDialog(); } })));
  }

  A.render = function () {
    clearTimeout(soon);
    if (!A.rawProject(S.projectId)) S.projectId = A.projectIds()[0];
    if (!A.views[S.view]) S.view = "library";
    const app = document.getElementById("app"), drawer = document.getElementById("drawer");
    const keep = {};
    if (lastView === S.view) {
      document.querySelectorAll("[data-keep]").forEach((el) => (keep[el.dataset.keep] = [el.scrollLeft, el.scrollTop]));
    }
    after = [];
    const inLib = S.view === "library", p = A.project(), jobs = A.jobsOf().length;
    const acc = A.filmAccent(p);
    if (document.documentElement && document.documentElement.style && document.documentElement.style.setProperty) {
      document.documentElement.style.setProperty("--accent", inLib ? "#d4d4d4" : acc.accent);
      document.documentElement.style.setProperty("--accent-ink", inLib ? "#161616" : acc.ink);
    }
    const page = S.view === "engines" ? "queue" : S.view;
    const bar = h("header.appbar",
      h("button.filmbtn", { type: "button", title: "Đổi phim", onclick: (e) => { e.stopPropagation(); menuOpen = !menuOpen; A.render(); } },
        inLib ? h("span.name", "Tất cả phim") : [h("span.code", p.code), h("span.name", p.title)], h("span.caret", "▼")),
      inLib ? null : h("nav.pages", PAGES.map(([id, label]) => h("button" + (page === id ? ".on" : ""), { type: "button", onclick: () => A.go(id) }, label,
        id === "queue" && jobs ? h("sup", jobs) : null))),
      h("div.bar-right",
        inLib ? A.btn("Phim mới", { kind: "primary", icon: "plus", onclick: A.newProjectDialog }) : [
          h("span.bar-stat", h("b", p.total ? A.tc(p.total) : "--:--"), p.measured ? " theo giọng thật" : " ước tính", " · ", h("b", p.shots.length), " cảnh"),
          A.btn("Nạp kết quả", { kind: "ghost", title: "Nạp tay một gói .zip kết quả (bình thường gói tự vào)", onclick: () => A.pickMolabResults() }),
          A.btn("Xuất nguồn cho molab", { kind: "primary", title: "Một file notebook duy nhất chứa phim này và hàng đợi", onclick: () => A.exportDialog() })]));
    const pal = inLib ? [] : ((p.style || {}).palette || []).map((x) => x[1]);
    const strip = h("div.strip", (pal.length ? pal : ["#2d2d2d"]).map((c) => h("i", { style: { background: c } })));
    let view = A.views[S.view](p);
    if (!view.classList.contains("view")) view = h("div.view", view);
    view.dataset.keep = "view:" + S.view + (S.view === "script" || S.view === "board" ? ":" + (S.filterSec || 0) : "") + ":" + (S.sub[S.view] || "");
    statusEl = h("footer.status");
    app.replaceChildren(bar, strip, h("main.work", view), statusEl, filmMenu(p));
    A.renderStatus();
    const dc = !inLib && S.sel ? A.drawerContent(p) : null;
    if (dc) { drawer.replaceChildren(...dc); drawer.querySelector(".drawer-body").dataset.keep = "drawer:" + S.sel + ":" + (S.insTab || ""); drawer.classList.add("open"); }
    else { drawer.classList.remove("open"); drawer.replaceChildren(); S.sel = null; }
    after.forEach((fn) => fn());
    document.querySelectorAll("[data-keep]").forEach((el) => { const k = keep[el.dataset.keep]; if (k) { el.scrollLeft = k[0]; el.scrollTop = k[1]; } });
    lastView = S.view;
    document.title = (inLib ? "Tất cả phim" : p.code + " " + p.title + " · " + TITLES[S.view]) + " · Xưởng phim";
  };

  document.addEventListener("click", () => { if (menuOpen) { menuOpen = false; A.render(); } });
  document.addEventListener("keydown", (e) => {
    const tag = (e.target.tagName || "").toLowerCase(), typing = tag === "input" || tag === "textarea" || tag === "select";
    if (e.key === "Escape") {
      if (document.getElementById("modal").classList.contains("open")) A.closeModal();
      else if (menuOpen) { menuOpen = false; A.render(); }
      else if (typing) e.target.blur();
      else if (S.sel) { S.sel = null; A.render(); }
      return;
    }
    if (typing || tag === "button") return;
    if (S.view === "timeline") {
      if (e.key === " ") { e.preventDefault(); A.togglePlay(); }
      else if (e.key === "ArrowRight") { e.preventDefault(); A.stepShot(1); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); A.stepShot(-1); }
    }
  });
  window.addEventListener("error", (e) => {      // a broken view should say so on the page, not fail silently
    const v = document.querySelector(".view");
    if (v) v.prepend(h("div.banner.bad", A.icon("warn", 16), h("div", h("b", "Lỗi giao diện: "), String(e.message) + " (" + (e.filename || "").split("/").pop() + ":" + e.lineno + ")")));
  });
  A.render();
  if (A.boot) A.boot();
})(window.AVP);

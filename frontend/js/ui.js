// ui.js - small DOM helpers, icons, and the frame slot, which shows the written description of a picture
// until the render machine supplies the picture itself.
(function (A) {
  "use strict";
  // h("div.card", {onclick: fn, title: "x"}, child, "text", [children])
  A.h = function (spec, attrs) {
    const parts = spec.split(".");
    const el = document.createElement(parts[0] || "div");
    if (parts.length > 1) el.className = parts.slice(1).join(" ");
    let kids = Array.prototype.slice.call(arguments, 1);
    if (attrs && typeof attrs === "object" && !(attrs instanceof Node) && !Array.isArray(attrs)) {
      kids = kids.slice(1);
      for (const k in attrs) {
        const v = attrs[k];
        if (v == null || v === false) continue;
        if (k.slice(0, 2) === "on") el.addEventListener(k.slice(2), v);
        else if (k === "html") el.innerHTML = v;
        else if (k === "style" && typeof v === "object") {
          for (const q in v) { if (q[0] === "-" && el.style.setProperty) el.style.setProperty(q, v[q]); else el.style[q] = v[q]; }
        }
        else if (k === "class") el.className += " " + v;
        else if (k in el && k !== "list") { try { el[k] = v; } catch (e) { el.setAttribute(k, v); } }
        else el.setAttribute(k, v);
      }
    }
    const add = (c) => {
      if (c == null || c === false) return;
      if (Array.isArray(c)) c.forEach(add);
      else el.appendChild(c instanceof Node ? c : document.createTextNode(String(c)));
    };
    kids.forEach(add);
    return el;
  };
  const h = A.h;

  const I = {
    library: "M4 5h4v14H4zM10 5h4v14h-4zM16.5 6.2l3.4-.9 3 12.6-3.4.9z",
    overview: "M4 13h6V4H4zm0 7h6v-5H4zm8 0h8v-9h-8zm0-16v5h8V4z",
    script: "M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h7M9 8h2",
    board: "M3 5h8v6H3zM13 5h8v6h-8zM3 13h8v6H3zM13 13h8v6h-8z",
    timeline: "M3 6h18M3 12h18M3 18h18M8 4v4M15 10v4M11 16v4",
    bible: "M12 12a4 4 0 100-8 4 4 0 000 8zm-7 9a7 7 0 0114 0",
    sound: "M4 10v4h4l5 4V6L8 10zm12-1a4 4 0 010 6m2.5-8.5a8 8 0 010 11",
    engine: "M12 8a4 4 0 100 8 4 4 0 000-8zm0-5v3m0 12v3m9-9h-3M6 12H3m15.4-6.4l-2.2 2.2M7.8 16.2l-2.2 2.2m12.8 0l-2.2-2.2M7.8 7.8L5.6 5.6",
    queue: "M4 6h16M4 12h10M4 18h7m9-4l-4 4-2-2",
    play: "M7 4l13 8-13 8z", pause: "M6 4h4v16H6zm8 0h4v16h-4z",
    plus: "M12 5v14M5 12h14", close: "M6 6l12 12M18 6L6 18", search: "M11 4a7 7 0 105 12l4 4",
    plug: "M9 3v5m6-5v5M6 8h12v3a6 6 0 01-12 0zm6 9v4", lock: "M7 11V8a5 5 0 0110 0v3M5 11h14v10H5z",
    film: "M4 4h16v16H4zM8 4v16m8-16v16M4 8h4m8 0h4M4 12h4m8 0h4M4 16h4m8 0h4",
    download: "M12 4v11m-4-4l4 4 4-4M5 20h14", upload: "M12 16V5m-4 4l4-4 4 4M5 20h14",
    video: "M3 7h12v10H3zM15 10l6-3v10l-6-3z", trash: "M5 7h14M9 7V4h6v3m-8 0l1 13h8l1-13",
    back: "M15 5l-7 7 7 7", check: "M5 12l5 5 9-10", warn: "M12 4l9 16H3zM12 10v5m0 2.5v.5",
  };
  A.icon = function (name, size) {
    const s = size || 18;
    return h("span.ico", { html: `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${I[name] || ""}"/></svg>` });
  };
  A.btn = function (label, opts) {
    opts = opts || {};
    return h("button.btn" + (opts.kind ? "." + opts.kind : "") + (opts.small ? ".sm" : ""), {
      onclick: opts.onclick, title: opts.title, disabled: opts.disabled, type: "button" },
      opts.icon ? A.icon(opts.icon, opts.small ? 14 : 16) : null, label ? h("span", label) : null);
  };
  A.chip = (text, cls, title) => h("span.chip" + (cls ? "." + cls : ""), { title }, text);
  A.empty = function (icon, title, text, action) {
    return h("div.empty", h("div.empty-title", title), text ? h("div.empty-text", text) : null, action || null);
  };
  // the row above a view's content: a short note on the left, the view's actions on the right
  A.toolbar = function (note) {
    const items = Array.prototype.slice.call(arguments, 1);
    return h("div.toolbar", note ? h("span.note", note) : null, h("span.grow"), items);
  };
  A.seg = function (options, value, onchange) {     // segmented control: [[id, label], ...]
    return h("div.seg", options.map(([id, label]) =>
      h("button" + (id === value ? ".on" : ""), { type: "button", onclick: () => onchange(id) }, label)));
  };
  A.dots = function (n, max) {                       // story intensity 1-5
    return h("span.dots", { title: "Độ căng " + n + "/" + (max || 5) },
      Array.from({ length: max || 5 }, (_, i) => h("i" + (i < n ? ".on" : ""))));
  };
  let toastTimer = null;
  A.toast = function (msg) {
    const el = document.getElementById("toast");
    el.textContent = msg; el.classList.add("show");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
  };
  A.needMachine = function (kind, target, note) {
    A.queue(kind, target, note);
    A.toast("Đã xếp vào hàng đợi cho molab: " + (A.JOB_KINDS[kind] || kind) + (target ? " · " + target : "") + ".");
    A.render();
  };
  // tabs inside a page; the open tab is remembered per page
  A.sub = (key, def) => A.state.sub[key] || def;
  A.subtabs = function (key, tabs, def) {
    const cur = A.sub(key, def);
    return h("div.subtabs", tabs.map(([id, label]) => h("button" + (cur === id ? ".on" : ""), { type: "button",
      onclick: () => { A.state.sub[key] = id; A.save(); A.render(); } }, label)));
  };
  A.size = function (n) {
    if (n == null) return "–";
    const f = (v) => v.toFixed(v < 10 ? 1 : 0).replace(".", ",");
    return n < 1024 * 1024 ? f(n / 1024) + " KB" : n < 1024 * 1024 * 1024 ? f(n / 1048576) + " MB" : f(n / 1073741824) + " GB";
  };
  A.when = function (sec) {                          // seconds since 1970 -> "13/12 14:05"
    if (!sec) return "–";
    const d = new Date(sec * 1000), z = (v) => String(v).padStart(2, "0");
    return z(d.getDate()) + "/" + z(d.getMonth() + 1) + " " + z(d.getHours()) + ":" + z(d.getMinutes());
  };
  // where a piece of work runs: on this machine (light) or on the render machine (heavy)
  A.where = (side) => h("span.where." + side, side === "local" ? "chạy trên máy này" : "chạy trên molab");
  // one slider of an edit recipe. spec: [key, label, min, max, step, neutral, unit]
  A.slider = function (recipe, spec, onchange) {
    const [key, label, min, max, step, neutral, unit] = spec;
    const val = recipe[key] == null ? neutral : +recipe[key];
    const show = (v) => String(Math.round(v * 100) / 100).replace(".", ",") + (unit || "");
    const out = h("output", { title: "Bấm để đưa về mặc định" }, show(val));
    const row = h("div.ctl" + (val !== neutral ? ".changed" : ""), h("span", label));
    const inp = h("input", { type: "range", min, max, step, value: val, oninput: () => {
      const v = +inp.value; out.textContent = show(v); row.classList.toggle("changed", v !== neutral);
      if (v === neutral) delete recipe[key]; else recipe[key] = v;
      onchange && onchange();
    } });
    out.onclick = () => { inp.value = neutral; inp.dispatchEvent(new Event("input")); };
    row.append(inp, out);
    return row;
  };
  A.check = function (recipe, key, label, onchange) {
    return h("label", h("input", { type: "checkbox", checked: !!recipe[key], onchange: (e) => {
      if (e.target.checked) recipe[key] = true; else delete recipe[key];
      onchange && onchange();
    } }), label);
  };

  // A frame slot. Shows the real still from molab when imported, or the written description before it is drawn.
  A.frame = function (p, shot, opts) {
    opts = opts || {};
    const stillUrl = A.stillFor ? A.stillFor(p, shot) : null;
    const clip = A.clipFor ? A.clipFor(p, shot) : null;
    if (stillUrl) {
      const cap = opts.cap || (shot && shot.stillId !== shot.id ? "Dùng lại " + shot.stillId : "");
      return h("div.frame.media" + (opts.cls ? "." + opts.cls : ""),
        h("img", { src: stillUrl, alt: shot ? shot.id : "", loading: "lazy" }),
        clip && clip.video ? h("span.frame-badge.vid", "clip") : (cap ? h("span.frame-badge", cap) : null));
    }
    const text = shot ? A.picText(p, shot) : "";
    const cap = opts.cap || (shot && shot.stillId !== shot.id ? "Dùng lại tranh " + shot.stillId : "Chưa vẽ · lời tả tranh");
    return h("div.frame.slate" + (opts.cls ? "." + opts.cls : ""),
      cap ? h("div.slate-cap", cap) : null, h("div.slate-txt", text || "Chưa có lời mô tả."));
  };
})(window.AVP);

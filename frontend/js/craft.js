// craft.js - craft rules taken from the benchmark research of 2026-12-13 (animated history and myth channels,
// AI films with festival recognition, measured studies of films and of YouTube). Each rule names its source and
// how strong the evidence is. `check(m, p)` measures the open film; rules that cannot be measured here return
// state "info" and are for the maker to judge. Targets marked "suy luận" were derived by the researcher, not
// stated by the source.
(function (A) {
  "use strict";
  const num = (x, d) => A.fmt.num(x, d);
  const est = (m) => (m.measured ? "" : " (ước tính)");
  const words = (t) => t.trim().split(/\s+/).filter(Boolean).length;
  const wpmOf = (p, pick) => {
    let w = 0, t = 0;
    p.lines.forEach((l, i) => { if (pick(l)) { w += words(l.text); t += p.timeline[i].end - p.timeline[i].start; } });
    return t ? (w / t) * 60 : 0;
  };
  const AIR = "https://air.io/en/youtube-hacks/how-to-read-youtube-retention-graph";
  const CUT16 = "https://pmc.ncbi.nlm.nih.gov/articles/PMC5256470/";
  const CUT11 = "https://pmc.ncbi.nlm.nih.gov/articles/PMC3485803";
  const GUO = "https://up.csail.mit.edu/other-pubs/las2014-pguo-engagement.pdf";
  const NFLX = "https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-USA-Timed-Text-Style-Guide";
  const ONE10 = "https://1of10.com/blog/what-actually-makes-a-youtube-video-go-viral-in-2025";
  const PI = "https://programminginsider.com/how-to-produce-a-90-minute-ai-feature-film-from-segmented-generation-to-a-finished-cut/";

  A.CRAFT_RULES = [
    // ------------------------------------------------------------ opening
    { group: "Mở đầu", name: "Nêu câu chuyện hoặc câu hỏi trung tâm trong 5–15 giây đầu",
      why: "Không logo, không thẻ tựa, không dẫn dắt trước đó.",
      target: "Trong 15 giây. Video làm vậy được xem trung bình trên 38%; video dẫn dắt 1–2 phút dưới 30%.",
      source: "AIR, 10/2026", url: AIR, conf: "đo trên 21.755 video, tương quan",
      fix: "Cân nhắc đưa ý \"vị thần trở lại đòi cô dâu đã mất\" lên một trong ba câu đầu, rồi mới tả mưa và trống.",
      check: (m, p) => {
        const said = p.timeline.filter((s) => s.start < 15).length;
        const k = p.premiseLine ? p.premiseLine - 1 : -1;
        if (k < 0 || !p.timeline[k]) return { state: "info", value: "Trong 15 giây đầu đọc " + said + " câu (" + num(m.words15, 0) + " từ). Phim này chưa đánh dấu câu nêu chủ đề." };
        const t = p.timeline[k].start;
        return { state: t <= 15 ? "ok" : "warn", value: "Câu nêu chủ đề (câu " + (k + 1) + ") bắt đầu ở " + A.tc(t) + est(m) + ". Trong 15 giây đầu mới đọc " + said + " câu." };
      } },
    { group: "Mở đầu", name: "Hình mạnh nhất, hình mà ảnh bìa hứa, xuất hiện trước 0:30",
      target: "Trước giây 30; khoảng 65% người xem còn lại ở 1:00 là kết quả tốt.",
      source: "Sổ tay sản xuất MrBeast (bản tóm tắt)", url: "https://simonwillison.net/2024/Sep/15/how-to-succeed-in-mrbeast-production/", conf: "người làm nghề nêu, thể loại khác",
      check: (m, p) => {
        const s = p.thumbShot && p.shotById[p.thumbShot];
        if (!s) return { state: "info", value: m.shots30 + " cảnh trong 30 giây đầu. Phim này chưa đánh dấu cảnh dùng làm ảnh bìa." };
        return { state: s.start < 30 ? "ok" : "warn", value: "Cảnh của ảnh bìa (" + s.id + ") vào hình ở " + A.tc(s.start) + est(m) + "; " + m.shots30 + " cảnh trong 30 giây đầu." };
      } },
    { group: "Mở đầu", name: "Người xem còn lại ở giây 30",
      target: "Từ 50% trở lên (đích cao 65%), so với 10 video gần nhất của kênh.",
      source: "YouTube Help", url: "https://support.google.com/youtube/answer/9314415", conf: "mốc 30 giây là của YouTube; ngưỡng 50% do hãng phân tích nêu",
      check: () => ({ state: "info", value: "Xem trong YouTube Studio sau khi đăng." }) },

    // ------------------------------------------------------------ shots
    { group: "Cảnh và dựng", name: "Độ dài cảnh trung bình 4–5 giây",
      target: "4–5 giây (phim 1990–2015 trung bình 4,3 giây).", source: "Cutting 2016, 210 phim", url: CUT16, conf: "đo trên phim truyện; áp cho hoạt họa là suy luận",
      check: (m) => ({ state: m.asl >= 4 && m.asl <= 5 ? "ok" : "warn", value: num(m.asl) + " giây" + est(m) + ", " + num(m.cutsPerMin) + " lần đổi hình mỗi phút." }) },
    { group: "Cảnh và dựng", name: "Đoạn căng nhất cắt nhanh hơn hẳn đoạn êm",
      target: "Cảnh ở độ căng 5 dài không quá khoảng 0,6 lần cảnh ở độ căng 1–2.", source: "Cutting 2016", url: CUT16, conf: "quy luật được đo; tỉ lệ 0,6 là suy luận",
      fix: "Tách thêm cảnh ở các câu căng 5, hoặc gộp cảnh ở câu êm.",
      check: (m) => {
        const hot = m.byInt[4].asl, r = m.calm ? hot / m.calm : 0;
        if (!hot || !m.calm) return { state: "na", value: "Phim chưa có đủ cả cảnh êm và cảnh căng 5." };
        return { state: r <= 0.6 ? "ok" : "warn", value: num(hot) + " giây so với " + num(m.calm) + " giây: tỉ lệ " + num(r, 2) + est(m) + "." };
      } },
    { group: "Cảnh và dựng", name: "Hai cảnh cuối dài hơn trung bình của phim",
      target: "Cảnh kết dài ra để điểm rơi cảm xúc kịp ngấm.", source: "Cutting 2016", url: CUT16, conf: "đo trên phim truyện",
      fix: "Tăng khoảng nghỉ sau hai câu cuối, hoặc gộp hai cảnh kết.",
      check: (m, p) => {
        const last = p.shots.slice(-2);
        return { state: last.every((s) => s.dur > m.asl) ? "ok" : "warn", value: last.map((s) => s.id + " " + num(s.dur) + " s").join(", ") + " (trung bình " + num(m.asl) + " s)" + est(m) + "." };
      } },
    { group: "Cảnh và dựng", name: "Cắt thẳng ít nhất 95% số lần chuyển cảnh",
      why: "Chuyển mờ chỉ dành cho chỗ đổi thời gian hoặc địa điểm.",
      target: "≥ 95% (phim hiện nay gần 99% là cắt thẳng).", source: "Cutting và cộng sự 2011, 160 phim", url: CUT11, conf: "đo",
      check: (m, p) => {
        const xf = p.shots.slice(1).filter((s) => s.xfade).length, share = 1 - xf / Math.max(1, p.shots.length - 1);
        return { state: share >= 0.95 ? "ok" : "warn", value: num(share * 100, 0) + "% cắt thẳng, " + xf + " chỗ chuyển mờ." };
      } },
    { group: "Cảnh và dựng", name: "Cảnh ngắn hơn 3 giây phải có chuyển động nhìn thấy được",
      target: "Mọi cảnh dưới 3 giây có mô tả chuyển động.", source: "Cutting và cộng sự 2011", url: CUT11, conf: "đo trên phim người đóng; với hoạt họa chỉ là ưu tiên",
      check: (m, p) => {
        const short = p.shots.filter((s) => s.dur < 3), bad = short.filter((s) => !(s.motion || "").trim());
        return { state: bad.length ? "warn" : "ok", value: short.length + " cảnh dưới 3 giây" + est(m) + ", " + (bad.length ? bad.length + " cảnh thiếu mô tả chuyển động: " + bad.map((s) => s.id).join(", ") : "đều có mô tả chuyển động") + "." };
      } },
    { group: "Cảnh và dựng", name: "Một thay đổi lớn mỗi 15–30 giây",
      why: "Bối cảnh mới, nhảy cỡ cảnh, đổi bảng màu, nhạc tắt, một lớp tiếng mới. Không cắt nhanh hơn câu chuyện cần.",
      target: "Không quá 30 giây mà không có thay đổi lớn.", source: "AIR, 2026", url: "https://air.io/en/youtube-hacks/advanced-retention-editing-cutting-patterns-that-keep-viewers-past-minute-8", conf: "người làm nghề nêu, mỗi người một con số; chưa ai đo",
      fix: "Xem quãng đó có đổi bối cảnh, cỡ cảnh hay nhạc không; nếu không thì thêm một điểm nhấn.",
      check: (m, p) => {
        const ev = [0, p.total];
        p.sectionSpans.forEach((sp) => sp.lines && ev.push(sp.start));
        p.timeline.forEach((s) => (p.lines[s.i].sfx || []).length && ev.push(s.start));
        ev.sort((a, b) => a - b);
        let gap = 0, at = 0;
        for (let i = 1; i < ev.length; i++) if (ev[i] - ev[i - 1] > gap) { gap = ev[i] - ev[i - 1]; at = ev[i - 1]; }
        return { state: gap <= 30 ? "ok" : "warn", value: "Quãng dài nhất không đổi phần và không có hiệu ứng tiếng mới: " + num(gap, 0) + " giây, từ " + A.tc(at) + est(m) + ". Số đo thay thế: chưa tính đổi bối cảnh hay cỡ cảnh." };
      } },

    // ------------------------------------------------------------ narration
    { group: "Giọng kể", name: "Khoảng 140–160 từ mỗi phút tính trên cả thời lượng",
      target: "900–1.050 từ cho 7 phút. TED-Ed viết 800–900 từ cho 4–7 phút; trung bình 862 video edX là 156 từ/phút.", source: "Guo, Kim, Rubin 2014", url: GUO, conf: "đo; khoảng cho phim này là suy luận",
      fix: "Chờ số đo bằng giọng thật rồi mới quyết: rút bớt khoảng lặng dài, hoặc giữ nguyên nếu nhịp nghe ổn.",
      check: (m) => ({ state: m.wpmAll >= 135 && m.wpmAll <= 165 ? "ok" : "warn", value: m.words + " từ, " + num(m.wpmAll, 0) + " từ/phút tính cả khoảng lặng, " + num(m.wpm, 0) + " khi đang nói" + est(m) + "." }) },
    { group: "Giọng kể", name: "Nhịp đọc đổi theo độ căng, không đọc chậm để ra vẻ trang nghiêm",
      target: "Khoảng 120–140 từ/phút ở câu êm (độ căng 1–2), 160–185 ở câu căng (4–5).", source: "Guo, Kim, Rubin 2014, 6,9 triệu lượt xem", url: GUO, conf: "đo trên bài giảng; ánh xạ sang độ căng là suy luận",
      fix: "Hai nhịp gần nhau: tăng tốc độ đọc ở câu căng hoặc giãn câu êm.",
      check: (m, p) => {
        const calm = wpmOf(p, (l) => l.int <= 2), hot = wpmOf(p, (l) => l.int >= 4);
        if (!calm || !hot) return { state: "na", value: "Chưa có đủ câu êm và câu căng." };
        return { state: hot - calm >= 20 ? "ok" : "warn", value: num(calm, 0) + " từ/phút ở câu êm, " + num(hot, 0) + " ở câu căng" + est(m) + "." };
      } },
    { group: "Giọng kể", name: "Không đoạn nào kéo dài trên 180 từ/phút",
      target: "Dưới 180 từ/phút, để phụ đề còn đọc kịp.", source: "Netflix Timed Text Style Guide", url: NFLX, conf: "chuẩn giao nộp",
      check: (m, p) => {
        let max = 0, at = 0;
        for (let i = 0; i + 2 < p.lines.length; i++) {
          const w = words(p.lines[i].text) + words(p.lines[i + 1].text) + words(p.lines[i + 2].text), t = p.timeline[i + 2].end - p.timeline[i].start;
          if (t > 0 && (w / t) * 60 > max) { max = (w / t) * 60; at = i; }
        }
        return { state: max <= 180 ? "ok" : "warn", value: "Ba câu liền nhanh nhất: " + num(max, 0) + " từ/phút (câu " + (at + 1) + "–" + (at + 3) + ")" + est(m) + "." };
      } },
    { group: "Giọng kể", name: "Lặng 1–2 giây trước cú chốt lớn nhất",
      why: "Bỏ giọng và nhạc, chỉ để lại tiếng nền nhỏ; không để im tuyệt đối.",
      target: "1–2 giây gần như im lặng trước khoảnh khắc mạnh nhất.", source: "Frame.io", url: "https://blog.frame.io/2016/10/21/silence-over-sound/", conf: "người làm nghề nêu; độ dài là suy luận",
      check: (m) => ({ state: "info", value: "Khoảng lặng dài nhất: " + num(m.pause.gap) + " giây sau câu " + m.pause.after + est(m) + ". Tự kiểm xem nó có nằm trước cú chốt không; nhạc hiện không tắt ở đó." }) },

    // ------------------------------------------------------------ sound
    { group: "Âm thanh", name: "Khi có lời, nhạc thấp hơn giọng ít nhất 10 LU, tiếng nền ít nhất 15 LU",
      target: "Nhạc ≤ −10 LU, tiếng nền ≤ −15 LU so với giọng; nghe thử trên loa điện thoại.", source: "Torcoli và cộng sự, AES 2019", url: "https://salford-repository.worktribe.com/output/1371938/background-ducking-to-produce-esthetically-pleasing-audio-for-tv-with-clear-speech", conf: "đo với 22 người nghe; mới đọc phần tóm tắt",
      check: () => ({ state: "ok", value: "Notebook đặt nhạc −20 LU, tiếng nền −31 LU, tiếng cảnh −17 LU so với giọng, và hạ nhạc thêm 7 dB khi có lời. Hiệu ứng điểm nhấn ở −9 LU, chỉ vang trong chốc lát. Chưa nghe thử bản trộn thật." }) },
    { group: "Âm thanh", name: "Mỗi nhân vật chính có một mô-típ nhạc, nhắc lại ít nhất hai lần và đổi ở điểm chốt",
      target: "Mô-típ riêng, nhạc cụ thuộc văn hóa của câu chuyện.", source: "Kurzgesagt, Fall of Civilizations", url: "https://kurzgesagt.org/youtube/", conf: "người làm nghề nêu; số lần là suy luận",
      fix: "Cần một bước soạn chủ đề chung rồi biến tấu theo từng phần. Model nhạc hiện dùng không nhận giai điệu mẫu, nên việc này chưa làm được trong notebook.",
      check: () => ({ state: "warn", value: "Chưa có: mỗi phần là một đoạn nhạc soạn độc lập, không chung giai điệu. Nhạc cụ thì đã là nhạc cụ Việt." }) },
    { group: "Âm thanh", name: "Xuất riêng rãnh giọng, nhạc, hiệu ứng và một bản không nhạc",
      target: "Bốn file cho mỗi phim, để dựng bản dọc và lồng tiếng.", source: "Programming Insider, 9/2026", url: PI, conf: "người làm nghề nêu (bài quảng bá)",
      check: () => ({ state: "ok", value: "Notebook xuất bốn file này ở bước 6 và đưa vào gói tải về." }) },

    // ------------------------------------------------------------ structure
    { group: "Cấu trúc giữ người xem", name: "Hai ý liền nhau nối bằng \"nhưng\" hoặc \"vì thế\", không phải \"rồi thì\"",
      target: "Mọi mối nối trong dàn ý.", source: "Trey Parker và Matt Stone", url: "https://www.cheatsheet.com/entertainment/south-park-trey-parker-and-matt-stone-1-rule.html/", conf: "người làm nghề nêu",
      check: (m, p) => ({ state: "info", value: "Tự đọc lại " + p.sections.length + " phần của dàn ý theo phép thử này." }) },
    { group: "Cấu trúc giữ người xem", name: "Đoạn đẩy mạnh nhất nằm trong khoảng 3:00–6:00 và đoạn cuối không trôi",
      target: "Phút 0–1 xác nhận lời hứa, 1–3 dựng, 3–6 leo thang.", source: "Sổ tay sản xuất MrBeast (Tubefilter)", url: "https://www.tubefilter.com/2024/09/17/mrbeast-internal-production-guide-leaked-key-points/", conf: "người làm nghề nêu",
      check: (m, p) => {
        if (!m.sections.length) return { state: "na", value: "Chưa có phần nào." };
        const top = m.sections.reduce((a, b) => (b.int > a.int ? b : a)), sp = p.sectionSpans.find((x) => x.sec.id === top.sec.id);
        return { state: sp.start < 360 && sp.end > 180 ? "ok" : "warn", value: "Phần căng nhất: " + top.sec.name + ", " + A.tc(sp.start) + "–" + A.tc(sp.end) + est(m) + "." };
      } },
    { group: "Cấu trúc giữ người xem", name: "Tỉ lệ xem trung bình sau khi đăng",
      target: "Video 5–15 phút: trung vị 30%, nhóm đầu 41%. 15–60 phút: 26% và 33%. Trên 60 phút: 17% và 25%.", source: "AIR, 10/2026", url: AIR, conf: "đo, dữ liệu của hãng phân tích",
      check: () => ({ state: "info", value: "Xem trong YouTube Studio. Khi đồ thị tụt, tìm nguyên nhân ở 10–15 giây trước chỗ tụt." }) },

    // ------------------------------------------------------------ packaging
    { group: "Độ dài, tiêu đề, ảnh bìa", name: "4–15 phút cho một truyền thuyết; từ 8:00 mới đặt được quảng cáo giữa video",
      target: "4–15 phút, và đủ 8:00 nếu câu chuyện thật sự đủ.", source: "YouTube Help", url: "https://support.google.com/youtube/answer/6175006", conf: "mốc 8 phút là chính thức",
      fix: "Không kéo dài cho đủ số. Phim sau nên viết để tới 8:00 một cách tự nhiên.",
      check: (m, p) => ({ state: p.total >= 480 && p.total <= 900 ? "ok" : "warn", value: A.tc(p.total) + est(m) + (p.total < 480 ? ": thiếu " + num(480 - p.total, 0) + " giây để tới 8:00." : ".") }) },
    { group: "Độ dài, tiêu đề, ảnh bìa", name: "Tiêu đề 30–50 ký tự, khoảng năm từ, không viết hoa toàn bộ",
      target: "30–50 ký tự, 5–6 từ; dạng câu hỏi có lợi.", source: "1of10 (2025), AIR (2026)", url: ONE10, conf: "đo trên 300.000+ video, tương quan",
      check: (m, p) => {
        const c = [p.subtitle, p.titleEn].filter(Boolean);
        if (!c.length) return { state: "info", value: "Phim chưa có tiêu đề tiếng Anh." };
        return { state: "info", value: c.map((t) => "\"" + t + "\": " + t.length + " ký tự, " + words(t) + " từ").join("; ") + ". Ghi chú đăng của notebook có thêm ba phương án." };
      } },
    { group: "Độ dài, tiêu đề, ảnh bìa", name: "Ảnh bìa không chữ hoặc dưới 10 ký tự, hình sáng, một chủ thể rõ",
      target: "Chữ dưới 10 ký tự; ảnh sáng. Ảnh bìa có chữ trung bình ít hơn khoảng 19% lượt xem.", source: "1of10, 2025", url: ONE10, conf: "đo, tương quan",
      fix: "Notebook xuất thêm bản không chữ để chạy thử. Nên làm thêm một bản từ cảnh sáng.",
      check: (m, p) => {
        if (!p.thumbText) return { state: "info", value: "Chưa ghi chữ ảnh bìa cho phim này." };
        const n = p.thumbText.replace(/\s/g, "").length;
        return { state: n < 10 ? "ok" : "warn", value: "Bản có chữ: \"" + p.thumbText + "\", " + n + " chữ cái, trên cảnh đêm mưa." };
      } },
    { group: "Độ dài, tiêu đề, ảnh bìa", name: "Chạy thử ba phương án tiêu đề và ảnh bìa bằng công cụ của YouTube",
      target: "Ba phương án khác hẳn nhau; YouTube chọn theo tỉ lệ thời gian xem, mất tới hai tuần.", source: "YouTube Help", url: "https://support.google.com/youtube/answer/16391400", conf: "chính thức",
      check: () => ({ state: "info", value: "Làm khi đăng." }) },

    // ------------------------------------------------------------ subtitles
    { group: "Phụ đề", name: "Hai dòng, mỗi dòng 42 ký tự, không quá 20 ký tự mỗi giây, hiện ít nhất 20 khung",
      target: "Chuẩn phụ đề tiếng Anh của Netflix; hai phụ đề cách nhau ít nhất 2 khung.", source: "Netflix Timed Text Style Guide", url: NFLX, conf: "chuẩn giao nộp",
      check: () => ({ state: "ok", value: "Notebook ngắt dòng theo chuẩn này và kiểm từng mục ở bước 7. Chưa làm: chữ nghiêng cho lời kể, bắt mốc phụ đề vào chỗ cắt cảnh." }) },
    { group: "Phụ đề", name: "Có cả phụ đề tiếng Anh và tiếng Việt",
      target: "Hai rãnh phụ đề cho mỗi phim.", source: "Khảo sát người xem hoạt họa (Tubefilter, 4/2026)", url: "https://www.tubefilter.com/2026/04/09/youtube-culture-trends-original-animated-series-digital-circus-hazbin-hotel/", conf: "số khảo sát được đo; chọn ngôn ngữ là suy luận",
      check: () => ({ state: "ok", value: "Notebook xuất cả hai. Bản tiếng Việt do AI dịch: đọc lại một lần trước khi đăng." }) },

    // ------------------------------------------------------------ AI production
    { group: "Kỷ luật làm phim AI", name: "Dự trù ba đến bốn lần tạo cho mỗi cảnh dùng được",
      target: "3–4 lần tạo mỗi cảnh; một clip 15 giây thường chỉ dùng được 4–7 giây.", source: "InVideo, 7/2026", url: "https://invideo.io/faq/how-many-ai-video-generations-do-you-need-per-usable/", conf: "số của một hãng, từ một tập 3 phút",
      check: (m, p) => ({ state: "info", value: p.clips.length + " clip trong kế hoạch: dự trù " + p.clips.length * 3 + "–" + p.clips.length * 4 + " lần tạo." }) },
    { group: "Kỷ luật làm phim AI", name: "Khóa trước khi tạo: mục đích từng cảnh, bảng nhân vật, bảng màu, cách giữ nhất quán",
      target: "Cảnh nào không nêu được mục đích thì bỏ.", source: "Frank Houbre, 6/2026", url: "https://hackernoon.com/the-ai-filmmaking-checklist-that-saved-me-weeks-of-regeneration", conf: "người làm nghề nêu",
      check: (m, p) => {
        const bad = p.shots.filter((s) => !(s.motion || "").trim() || !A.picText(p, s).trim());
        const chars = (p.characters || []).length, pal = ((p.style || {}).palette || []).length;
        return { state: bad.length || !chars ? "warn" : "ok", value: (bad.length ? bad.length + " cảnh thiếu mô tả tranh hoặc chuyển động" : "Mọi cảnh có mô tả tranh và chuyển động") + "; " + chars + " nhân vật có lời tả cố định; bảng màu " + pal + " màu." };
      } },
    { group: "Kỷ luật làm phim AI", name: "Xem lại mỗi chương bốn kiểu: bình thường, chỉ hình, chỉ tiếng, từng khung",
      target: "Ghi sau mỗi cảnh đã duyệt: trang phục, đồ cầm tay, hướng sáng, hướng nhìn.", source: "Programming Insider, 9/2026", url: PI, conf: "người làm nghề nêu (bài quảng bá)",
      check: (m, p) => {
        const marks = Object.values(p.shotNotes || {}), ok = marks.filter((x) => x.review === "ok").length, redo = marks.filter((x) => x.review === "redo").length;
        return { state: "info", value: "Trên bảng phân cảnh: " + ok + " cảnh đã duyệt, " + redo + " cần làm lại." };
      } },
    { group: "Kỷ luật làm phim AI", name: "Phim 20–90 phút chia thành chương 6–10 phút, mỗi chương có mở, đẩy và chốt riêng",
      target: "Thời gian xem trung vị không vượt 6 phút dù video dài bao nhiêu.", source: "Guo, Kim, Rubin 2014", url: GUO, conf: "đo; độ dài chương là suy luận",
      check: (m, p) => (p.total > 1200
        ? { state: m.sections.every((s) => s.dur <= 600) ? "ok" : "warn", value: "Phần dài nhất: " + A.tc(Math.max(...m.sections.map((s) => s.dur))) + "." }
        : { state: "na", value: "Áp dụng khi phim dài hơn 20 phút; phim này " + A.tc(p.total) + "." }) },
    { group: "Kỷ luật làm phim AI", name: "Khai báo dùng AI đúng sự thật và cho thấy kênh có tác giả là người",
      why: "YouTube cho phép nhân vật và câu chuyện gốc dựng bằng AI; từ chối kiếm tiền với slideshow, cốt truyện rập khuôn, clip AI ghép rời rạc.",
      target: "Mỗi phim một câu chuyện riêng, lời kể của mình, nguồn và ghi công trong mô tả, nhịp đăng mà một người làm được.", source: "YouTube Help", url: "https://support.google.com/youtube/answer/1311392", conf: "chính sách là chính thức; dấu hiệu tác giả do người làm nghề nêu",
      check: () => ({ state: "info", value: "Notebook ghi chú AI vào metadata và ghi chú đăng. Phần cho thấy tác giả là việc của kênh." }) },
  ];
})(window.AVP);

const $ = (id) => document.getElementById(id),
  app = $("app"),
  modal = $("modal");
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const json = (x) => JSON.stringify(x, null, 2),
  uid = () => crypto.randomUUID().slice(0, 8);
let fixture = null,
  debugMode = false,
  evidenceMode = false,
  sampleRows = [];
let browserOptions;
function browserSummary(o) {
  return [
    o.browser,
    o.headless ? "Chạy ẩn" : "Hiện cửa sổ",
    o.slow_mo + " ms",
    o.maximize ? "Phóng to" : o.width + " × " + o.height,
    o.timeout + " s",
  ].join(" · ");
}
function browserFields(o, desktop) {
  const toggle = (id, title) =>
    `<label class="browser-check"><input type="checkbox" id="${id}" ${o[id] ? "checked" : ""}> ${title}</label>`;
  const number = (id, title, min, max) =>
    `<label>${title}<input type="number" required id="${id}" min="${min}" max="${max}" step="1" value="${o[id]}"></label>`;
  return `<form id="browserForm">
 <div class="row"><strong>Trình duyệt · ${esc(projects[activeProject])}</strong><span class="pill">${engine}</span></div>
 <div class="browser-grid">
 ${select("Trình duyệt", "browser", engine === "patchright" ? { chromium: "Chromium" } : { chromium: "Chromium", firefox: "Firefox", webkit: "WebKit" }, o.browser)}
 ${toggle("headless", "Chạy ẩn (Headless)")}
 ${number("slow_mo", "Độ trễ mỗi thao tác (ms)", 0, 60000)}
 ${number("timeout", "Thời gian chờ (giây)", 1, 3600)}
 ${number("width", "Chiều rộng (px)", 320, 7680)}
 ${number("height", "Chiều cao (px)", 240, 4320)}
 </div>
 ${toggle("maximize", "Phóng to cửa sổ Chromium theo màn hình")}
 <small id="browserHint"></small>
 <div class="browser-grid">
 ${toggle("keep_failure", "Giữ cửa sổ khi test lỗi")}
 ${toggle("keep_finished", "Giữ cửa sổ sau mọi lần chạy")}
 ${toggle("screenshot", "Chụp ảnh khi bước bị lỗi")}
 ${toggle("video", "Ghi video từng tab (WebM)")}
 </div>
 <p id="privacyHint" class="muted">Ảnh và video được lưu trên máy, có thể chứa dữ liệu đang hiển thị.</p>
 <div class="row"><button type="button" id="watchPreset">Xem chậm · 500 ms</button><button class="primary" type="submit">Lưu cấu hình chạy</button></div>
 <small id="browserError" role="alert" class="danger"></small>
 </form>`;
}
function configureBrowser(desktop) {
  const update = () => {
    const hidden = $("headless").checked,
      chromium = $("browser").value === "chromium";
    const disable = (id, disabled) => {
      const el = $(id);
      el.disabled = disabled;
      if (disabled) el.checked = false;
    };
    disable("maximize", hidden || !chromium);
    disable("keep_finished", hidden);
    disable("keep_failure", hidden || $("keep_finished").checked);
    $("width").disabled = $("height").disabled = $("maximize").checked;
    $("browserHint").textContent = [
      hidden
        ? "Tắt Chạy ẩn để quan sát và giữ cửa sổ sau khi chạy."
        : desktop
          ? "Đóng cửa sổ hoặc chọn Đóng trình duyệt trong Kết quả để kết thúc."
          : "Máy chạy Studio chưa có màn hình. Chế độ hiển thị cần môi trường desktop.",
      !chromium
        ? "Cần cài " + $("browser").value + " bằng Playwright."
        : engine === "patchright"
          ? "Patchright dùng Chromium."
          : "",
      $("maximize").checked
        ? "Kích thước theo cửa sổ thực tế."
        : "Kích thước áp dụng cho vùng hiển thị nội dung.",
    ].join(" ");
  };
  for (const id of ["browser", "headless", "keep_finished", "maximize"])
    $(id).onchange = update;
  $("watchPreset").onclick = () => {
    $("headless").checked = false;
    $("slow_mo").value = 500;
    update();
  };
  update();
  $("browserForm").onsubmit = async (e) => {
    e.preventDefault();
    const settings = {};
    for (const key of Object.keys(browserOptions)) {
      const el = $(key);
      settings[key] =
        el.type === "checkbox"
          ? el.checked
          : el.type === "number"
            ? el.disabled
              ? browserOptions[key]
              : Number(el.value)
            : el.value;
    }
    try {
      const data = await api("browser", { settings, engine });
      browserOptions = data.settings;
      modal.close();
      toolbar();
      status(
        "Đã lưu · " +
          browserSummary(browserOptions) +
          (dirty ? " · Kịch bản chưa lưu" : ""),
      );
    } catch (e) {
      $("browserError").textContent = e.message;
    }
  };
}

const tabs = ["Kịch bản", "Phần tử", "Kết quả", "Phiên bản", "Tổng quan"];
const actions = {
  get_domain: "Mở trang",
  click: "Nhấn",
  clear_and_input: "Điền",
  input: "Gõ thêm",
  enter: "Enter",
  move: "Di chuột",
  clear: "Xóa ô",
  verify: "Kiểm tra",
};
let activeProject =
    new URLSearchParams(location.search).get("project") || "default",
  projects = {},
  suite = "",
  draftPlan,
  record,
  recordTimer;
let providerName = "gemini",
  healingReady = false,
  visionEnabled = false;
let geminiReady = false,
  project,
  flow,
  items,
  token,
  tab = 0,
  ci = 0,
  si = 0,
  key,
  engine = "playwright",
  ai = "off",
  dirty = false,
  drag,
  jobs = [],
  timer,
  selectedJob,
  ready = false;
function status(msg, error = false) {
  $("status").textContent = msg;
  $("status").className = error ? "bad" : "";
}
function edit() {
  dirty = true;
  status("Có thay đổi chưa lưu");
}
function error(e) {
  status(e.message, true);
  if (modal.open) modal.querySelector("output").textContent = e.message;
}
async function api(url, data) {
  const r = await fetch(
    "/api/" + url,
    data
      ? {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Workbench-Token": token,
          },
          body: JSON.stringify({ project: activeProject, ...data }),
        }
      : {},
  );
  const res = await r.json();
  if (!r.ok) throw Error(res.error);
  return res;
}
const payload = () => ({
  mode: "web",
  engine,
  ai,
  config: flow,
  catalog: { elements: items },
  suite,
  browser_settings: browserOptions,
  revision: project.revision,
});
const options = (obj, v) =>
  Object.entries(obj)
    .map(
      ([k, label]) =>
        `<option value="${esc(k)}" ${k === v ? "selected" : ""}>${esc(label)}</option>`,
    )
    .join("");
const names = (a) => Object.fromEntries(a.map((k) => [k, k]));
const input = (label, id, v = "", type = "input") =>
  `<label>${label}${type === "area" ? `<textarea id="${id}">${esc(v)}</textarea>` : `<input id="${id}" value="${esc(v)}">`}</label>`;
const select = (label, id, obj, v) =>
  `<label>${label}<select id="${id}">${options(obj, v)}</select></label>`;
const btn = (label, act, arg = "", cls = "") =>
  `<button class="${cls}" data-act="${act}" data-arg="${esc(arg)}">${esc(label)}</button>`;
function bind(id, fn, refresh = false) {
  const el = $(id);
  if (!el) return;
  el[refresh ? "onchange" : "oninput"] = () => {
    fn(el.value);
    edit();
    if (refresh) render();
  };
}
function openDialog(title, body) {
  modal.innerHTML = `<div class="row"><h2>${esc(title)}</h2>${btn("Đóng", "close")}</div>${body}<output class="danger"></output>`;
  modal.showModal();
}
function load(data) {
  flow = data.config;
  suite = Object.hasOwn(flow.suites || {}, flow.studio_suite)
    ? flow.studio_suite
    : "";
  items = data.catalog.elements;
  key = Object.keys(items)[0];
  ci = si = tab = 0;
  render();
}
function render() {
  $("tabs").innerHTML = tabs
    .map((t, i) => btn(t, "tab", i, i === tab ? "active" : ""))
    .join("");
  if (tab === 0) builder();
  if (tab === 1) elements();
  if (tab === 2) results().catch(error);
  if (tab === 3) versions();
  if (tab === 4) overview().catch(error);
  toolbar();
}
function newStep(type) {
  const s = { id: "s_" + uid(), type, name: actions[type] };
  if (type === "get_domain") s.value = "${env.url}";
  else if (type === "verify")
    s.result = { type: "display", target: Object.keys(items)[0] };
  else {
    s.target = Object.keys(items)[0];
    if (["input", "clear_and_input"].includes(type)) s.value = "";
  }
  return s;
}
function builder() {
  const c = flow.cases[ci],
    steps = c.steps,
    s = steps[si],
    targets = names(Object.keys(items));
  const env = flow.environments[flow.default_environment || "default"];
  const check =
    s?.type === "verify" && !Array.isArray(s.result) ? s.result : null;
  app.innerHTML = `<div class="grid"><section>
 <div class="row"><h2>Test case</h2>${btn("＋", "caseAdd")}</div>
 <div class="list">${flow.cases.map((v, i) => btn(v.id, "case", i, ci === i ? "active" : "")).join("")}</div>
 <h3>Thêm bước</h3><div class="tools">${Object.entries(actions)
   .map(([k, v]) => btn(v, "add", k))
   .join("")}</div>
 <hr>${select("Trình chạy", "engine", names(["playwright", "patchright"]), engine)}
 ${select("AI · " + esc(providerName), "ai", { off: "Tắt", suggest: "Chỉ đề xuất", auto: "Tự chọn có điều kiện" }, ai)}
 <small id="privacy"></small><hr><small id="browserSummary"></small></section>
 <div><div class="row"><h1>${esc(c.name || c.id)}</h1><span class="pill">${steps.length} bước</span></div>
 <p class="muted">Kéo thao tác vào danh sách hoặc chọn một bước để chỉnh sửa.</p>
 <div id="steps">${steps.map((v, i) => `<div class="step ${si === i ? "selected" : ""}" draggable="true" data-index="${i}" data-act="step" data-arg="${i}"><span class="grip">⠿ ${String(i + 1).padStart(2, "0")}</span><div><strong>${v.breakpoint ? "🔴 " : ""}${esc(v.name || v.id)}</strong><span class="pill ${v.type === "verify" ? "verify" : ""}">${esc(actions[v.type] || v.type)}</span> <code>${esc(v.target || v.result?.target || v.flow || "")}</code></div>${btn("↑", "up", i)}${btn("↓", "down", i)}</div>`).join("")}
 <div class="drop" data-index="${steps.length}">＋ Thả bước vào đây</div></div>
 <details><summary>Thông tin case và môi trường</summary><section>
 ${input("Tên case", "caseName", c.name)}${input("URL mặc định", "url", env?.url)}
 ${select("Bộ dữ liệu", "dataset", { "": "Không dùng", ...names(Object.keys(flow.datasets || {})) }, c.dataset || "")}
 <label><input type="checkbox" id="include" ${flow.run.includes(c.id) ? "checked" : ""}> Chạy case này</label>
 <div class="row">${btn("Dữ liệu JSON", "data")}${btn("Xóa case", "caseDelete", "", "danger")}</div></section></details></div>
 <section><h2>${s ? "Bước " + (si + 1) : "Chưa có bước"}</h2>${
   s
     ? `
 ${input("Mô tả nghiệp vụ", "title", s.name)}
 ${select("Thao tác", "action", { ...actions, [s.type]: actions[s.type] || s.type }, s.type)}
 ${check ? select("Điều kiện", "condition", { display: "Hiển thị", xpath_text: "Nội dung bằng", xpath: "Có trong DOM", title: "Tiêu đề trang", url: "Địa chỉ trang" }, check.type) : ""}
 ${s.target !== undefined || check?.target !== undefined ? select("Phần tử", "target", targets, s.target || check?.target) : ""}
 ${s.value !== undefined || check?.value !== undefined ? input("Giá trị", "value", s.value ?? check?.value) : ""}
 <hr><div class="row">${btn("Nhân đôi", "copy")}${btn("Xóa bước", "delete", "", "danger")}</div>
 <p></p>${btn("Chỉnh JSON bước", "rawStep", "", "full")} ${btn(s.breakpoint ? "● Gỡ điểm dừng" : "Đặt điểm dừng", "v-break")}`
     : "Chọn thao tác ở cột trái."
 }
 </section></div>`;
  $("engine").onchange = (e) => {
    engine = e.target.value;
    if (engine === "patchright" && browserOptions.browser !== "chromium")
      setupRun().catch(error);
  };
  $("ai").onchange = (e) => {
    ai = e.target.value;
    privacy();
  };
  function privacy() {
    $("privacy").textContent =
      ai === "off"
        ? "Chạy cục bộ, không gọi AI."
        : healingReady
          ? "Gửi mô tả, nhãn nút tới " +
            providerName +
            (visionEnabled ? " và ảnh nếu element bật vision." : ".")
          : "Thiếu SDK, cấu hình API hoặc model. Xem hướng dẫn rồi khởi động lại.";
  }
  privacy();
  bind("caseName", (v) => (c.name = v));
  bind("url", (v) => (env.url = v));
  bind("dataset", (v) => {
    if (v) c.dataset = v;
    else delete c.dataset;
  });
  $("include").onchange = (e) => {
    flow.run = flow.run.filter((x) => x !== c.id);
    if (e.target.checked) flow.run.push(c.id);
    edit();
  };
  bind("title", (v) => {
    s.name = v;
    app.querySelector(".selected strong").textContent = v;
  });
  bind(
    "action",
    (v) => {
      steps[si] = { ...newStep(v), id: s.id, name: s.name || actions[v] };
    },
    true,
  );
  bind(
    "condition",
    (v) => {
      s.result = { type: v };
      if (!["title", "url"].includes(v))
        s.result.target = check.target || Object.keys(items)[0];
      if (["title", "url", "xpath_text"].includes(v))
        s.result.value = check.value || "";
    },
    true,
  );
  bind("target", (v) => ((check || s).target = v), true);
  bind("value", (v) => ((check || s).value = v));
  app.querySelectorAll(".tools button").forEach((b) => (b.draggable = true));
}
app.ondragstart = (e) => {
  const el = e.target.closest("[draggable]");
  if (!el) return;
  drag =
    el.dataset.act === "add"
      ? { type: el.dataset.arg }
      : { index: +el.dataset.index };
  e.dataTransfer.setData("text/plain", "UserTest");
};
app.ondragover = (e) => {
  const t = e.target.closest("[data-index]");
  if (t && drag) {
    e.preventDefault();
    t.classList.add("over");
  }
};
app.ondragleave = (e) =>
  e.target.closest("[data-index]")?.classList.remove("over");
app.ondragend = () => {
  drag = null;
  app.querySelectorAll(".over").forEach((t) => t.classList.remove("over"));
};
app.ondrop = (e) => {
  const t = e.target.closest("[data-index]");
  if (!drag || !t) return;
  e.preventDefault();
  const steps = flow.cases[ci].steps;
  let dest = +t.dataset.index;
  const step = drag.type ? newStep(drag.type) : steps.splice(drag.index, 1)[0];
  if (drag.index < dest) dest--;
  steps.splice(dest, 0, step);
  si = dest;
  drag = null;
  edit();
  render();
};
function elements() {
  const x = items[key],
    keys = Object.keys(items);
  app.innerHTML = `<div class="pair"><section><div class="row"><h2>Phần tử · ${keys.length}</h2>${btn("＋", "elementAdd")}</div>
 <input id="search" class="full" placeholder="Tìm theo tên…"><p></p><div class="list">${keys.map((k) => btn(k, "element", k, k === key ? "active" : "")).join("")}</div></section>
 <section><div class="row"><h1>${esc(key)}</h1>${btn("Xóa", "elementDelete", "", "danger")}</div>
 <p class="muted">Dùng chung giữa các case. Mỗi dòng là một selector, ưu tiên từ trên xuống.</p>
 ${input("CSS / XPath (xpath=...)", "selectors", (x.selectors || []).join("\n"), "area")}
 ${input("Phạm vi tìm kiếm (scope)", "scope", x.scope)}
 ${input("Vai trò (button, textbox...)", "role", x.role)}
 ${input("Tên truy cập chính xác", "name", x.name)} ${btn("Đặc điểm và iframe", "v-meta")}
 <hr><h2>Tự phục hồi với ${esc(providerName)}</h2><label><input type="checkbox" id="allow" ${x.allow_ai === true ? "checked" : ""}> Cho phép gửi mô tả và nhãn nút khi click thất bại</label>
 ${input("Mục tiêu của nút", "prompt", x.prompt)}
 ${input("Tên thay thế đã duyệt, mỗi dòng một tên", "aliases", (x.aliases || []).join("\n"), "area")}
 <small>Chỉ duyệt tên thay thế cho nút có thể bấm an toàn trong môi trường thử nghiệm.</small></section></div>`;
  $("search").oninput = (e) =>
    app
      .querySelectorAll(".list button")
      .forEach(
        (b) =>
          (b.hidden = !b.textContent
            .toLowerCase()
            .includes(e.target.value.toLowerCase())),
      );
  for (const k of ["scope", "role", "name", "prompt"])
    bind(k, (v) => {
      if (v) x[k] = v;
      else delete x[k];
    });
  for (const k of ["selectors", "aliases"])
    bind(
      k,
      (v) =>
        (x[k] = v
          .split("\n")
          .map((t) => t.trim())
          .filter(Boolean)),
    );
  $("allow").onchange = (e) => {
    x.allow_ai = e.target.checked;
    edit();
  };
}
let details,
  requestId = 0;
const date = (t) => new Date(t * 1000).toLocaleString("vi-VN");
async function results() {
  const id = ++requestId;
  const all = await api(
    "jobs?project=" +
      encodeURIComponent(activeProject) +
      "&selected=" +
      encodeURIComponent(selectedJob || ""),
  );
  if (id !== requestId || tab !== 2) return;
  jobs = all.reverse().filter((j) => j.mode === "web");
  const j = jobs.find((v) => v.id === selectedJob) || jobs[0];
  if (!j) {
    app.innerHTML = "<section>Chưa có lần chạy Web nào.</section>";
    return;
  }
  selectedJob = j.id;
  const d = j.state === "running" ? {} : await api("details", { id: j.id });
  if (id !== requestId || tab !== 2) return;
  const debugInfo =
    j.debug && j.state === "running" ? await api("debug", { id: j.id }) : {};
  if (id !== requestId || tab !== 2) return;
  details = d;
  const proposals = Object.entries(d.suggestions || {});
  const events = [
    ...new Map((d.healing || []).map((e) => [json(e), e])).values(),
  ];
  app.innerHTML = `<div class="pair"><section class="list"><h2>Lần chạy Web</h2>${jobs.map((v) => btn(date(v.started) + " · " + v.state, "job", v.id, v.id === j.id ? "active" : "")).join("")}</section>
 <div><article><div class="row"><h1>Kết quả <span class="pill ${j.state}">${esc(j.state)}</span></h1>${j.report ? `<a target="_blank" rel="noopener" href="${esc(j.report)}">Báo cáo HTML ↗</a>` : ""}</div>
 ${j.browser_settings ? `<p class="muted">${esc(browserSummary(j.browser_settings))}</p>` : ""}
 ${j.holding ? `<p>Đã chạy xong · ${j.holding.failed ? "Có lỗi" : "Thành công"}. Đóng trình duyệt để hoàn tất báo cáo và video.</p>${btn("Đóng trình duyệt", "x-release", j.id, "primary")}` : j.state === "running" ? "Đang thực thi…" : ""}
 ${debugPanel(j, debugInfo)} ${(d.artifacts || []).map((f) => `<a download href="/reports/${j.id}/${encodeURIComponent(f)}">${esc(f)}</a>`).join(" · ")} <details><summary>Nhật ký chạy</summary><pre>${esc(j.log)}</pre></details></article>
 ${proposals.length ? `<article><h2>Selector mới</h2>${proposals.map(([k, v]) => `<div class="row"><p>${esc(k)} → <code>${esc(v)}</code></p>${btn("Áp dụng vào bản nháp", "apply", k)}</div>`).join("")}</article>` : ""}
 ${
   events.length
     ? `<article><h2>Tự phục hồi</h2><small>Điểm theo quy tắc kiểm tra tại chỗ, không phải xác suất.</small>${events
         .map(
           (e) =>
             `<hr><div class="row"><div><strong>${esc(e.key)}</strong> · ${esc(e.source)} · ${e.score}/100 · ${esc(e.decision)}<br>${esc(e.name)} <code>${esc(e.selector)}</code></div>${
               e.source === "Fingerprint" && e.selector
                 ? btn(
                     "Duyệt CSS",
                     "v-fingerprint",
                     d.healing.findIndex((v) => json(v) === json(e)),
                   )
                 : ["Gemini", "Openai", "Anthropic", "Ollama"].includes(
                       e.source,
                     ) && e.name
                   ? btn(
                       "Duyệt tên nút",
                       "accept",
                       d.healing.findIndex((v) => json(v) === json(e)),
                     )
                   : ""
             }</div>`,
         )
         .join("")}</article>`
     : ""
 }
 ${(d.results || []).map((r) => `<article><span class="pill ${r.status ? "passed" : "failed"}">${esc(r.state)}</span> <strong>${esc(r.case_test)} · ${esc(r.name_step)}</strong><br><small>${esc(r.message)}</small><p>${esc(r.hint)} ${esc(r.analysis)}</p></article>`).join("")}</div></div>`;
  if (debugInfo.paused) return;
  if (j.state === "running")
    timer = setTimeout(() => {
      if (tab === 2) results().catch(error);
    }, 1000);
  else if (!dirty)
    status(
      j.state === "passed" ? "Đã chạy thành công" : "Đã kết thúc · " + j.state,
      j.state !== "passed",
    );
  else if ($("status").textContent.startsWith("Đã gửi"))
    status(
      "Đã kết thúc · " + j.state + " · Bản nháp chưa lưu",
      j.state !== "passed",
    );
}
function versions() {
  app.innerHTML =
    "<h1>Lịch sử phiên bản</h1>" +
    (project.history
      .map(
        (h, i) =>
          `<article><div class="row"><strong>${date(h.time)} · ${esc(h.note)}</strong>${btn("Xem thay đổi", "diff", h.id)}${btn("Nạp lại", "restore", h.id)}</div><p>Phần tử đã sửa · ${esc(h.keys.join(", ") || "Không có")}</p><code>${esc(h.id)}</code></article>`,
      )
      .join("") ||
      "<section>Nhấn Lưu phiên bản để tạo mốc đầu tiên.</section>");
}
function download(name, obj) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([json(obj)], { type: "application/json" }),
  );
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function ask(title, fn) {
  openDialog(
    title,
    input("Mã định danh", "identifier") + btn("Tạo", "create", "", "primary"),
  );
  $("identifier").focus();
  modal.querySelector("[data-act=create]").onclick = () => {
    const id = $("identifier").value.trim();
    if (
      !/^[a-zA-Z][\w.-]*$/.test(id) ||
      id in Object.prototype ||
      id === "run" ||
      Object.hasOwn(items, id) ||
      flow.cases.some((c) => c.id === id)
    ) {
      modal.querySelector("output").textContent =
        "Dùng mã mới bắt đầu bằng chữ, không dấu cách.";
      return;
    }
    fn(id);
    modal.close();
    edit();
    render();
  };
}
function raw(title, value, fn) {
  openDialog(
    title,
    input("JSON", "raw", json(value), "area") +
      btn("Cập nhật", "update", "", "primary"),
  );
  $("raw").style.height = "45vh";
  modal.querySelector("[data-act=update]").onclick = () => {
    try {
      const data = JSON.parse($("raw").value);
      fn(data);
      modal.close();
      edit();
      render();
    } catch (e) {
      error(e);
    }
  };
}
function checkDraft(k) {
  if (
    !details.elements ||
    !Object.hasOwn(items, k) ||
    json(items[k]) !== json(details.elements.elements[k]) ||
    json(flow) !== json(details.config)
  )
    throw Error(
      "Bản nháp đã khác lần chạy này. Hãy chạy lại để nhận đề xuất mới.",
    );
}
async function handle(a, v) {
  if (a.startsWith("v-")) return advanced(a, v);
  if (a.startsWith("x-")) return extra(a, v);
  if (a === "close") return modal.close();
  if (a === "tab") {
    tab = +v;
    clearTimeout(timer);
    return render();
  }
  if (a === "job") {
    tab = 2;
    selectedJob = v;
    return render();
  }
  if (a === "element") {
    key = v;
    return render();
  }
  if (a === "case") {
    ci = +v;
    si = 0;
    return render();
  }
  if (a === "step") {
    si = +v;
    return render();
  }
  const steps = flow.cases[ci].steps;
  switch (a) {
    case "add":
      steps.push(newStep(v));
      si = steps.length - 1;
      break;
    case "copy":
      steps.splice(si + 1, 0, {
        ...structuredClone(steps[si]),
        id: "s_" + uid(),
      });
      si++;
      break;
    case "delete":
      steps.splice(si, 1);
      si = Math.max(0, si - 1);
      break;
    case "up":
    case "down": {
      const n = +v + (a === "up" ? -1 : 1);
      if (n < 0 || n >= steps.length) return;
      steps.splice(n, 0, steps.splice(+v, 1)[0]);
      si = n;
      break;
    }
    case "caseAdd":
      return ask("Thêm test case", (id) => {
        flow.cases.push({ id, steps: [newStep("get_domain")] });
        flow.run.push(id);
        ci = flow.cases.length - 1;
        si = 0;
      });
    case "caseDelete": {
      if (flow.cases.length < 2) throw Error("Cần giữ ít nhất một case.");
      if (!confirm("Xóa case này khỏi bản nháp?")) return;
      const old = flow.cases.splice(ci, 1)[0].id;
      flow.run = flow.run.filter((k) => k !== old);
      for (const [name, ids] of Object.entries(flow.suites || {})) {
        flow.suites[name] = ids.filter((id) => id !== old);
        if (!flow.suites[name].length) {
          delete flow.suites[name];
          if (name === suite) {
            suite = "";
            delete flow.studio_suite;
          }
        }
      }
      ci = si = 0;
      break;
    }
    case "elementAdd":
      return ask("Thêm phần tử", (id) => {
        items[id] = { selectors: [] };
        key = id;
      });
    case "elementDelete":
      if (Object.keys(items).length < 2)
        throw Error("Cần giữ ít nhất một phần tử.");
      if (!confirm("Xóa phần tử khỏi bản nháp?")) return;
      delete items[key];
      key = Object.keys(items)[0];
      break;
    case "data":
      return raw("Bộ dữ liệu", flow.datasets || {}, (x) => {
        if (!x || Array.isArray(x) || typeof x !== "object")
          throw Error("Cần đối tượng JSON");
        flow.datasets = x;
      });
    case "rawStep":
      return raw("Chỉnh bước", steps[si], (x) => {
        if (!x?.id || !x.type) throw Error("Cần id và type");
        steps[si] = x;
      });
    case "apply":
      checkDraft(v);
      items[v].selectors = [
        details.suggestions[v],
        ...(items[v].selectors || []),
      ];
      break;
    case "accept": {
      const e = details.healing[+v];
      checkDraft(e.key);
      if (!confirm("Đổi tên mục tiêu thành “" + e.name + "” trong bản nháp?"))
        return;
      const x = items[e.key];
      x.role = "button";
      x.name = e.name;
      if (e.selector)
        x.selectors = [...new Set([e.selector, ...(x.selectors || [])])];
      break;
    }
    case "diff": {
      const d = await api("version", { id: v });
      return openDialog(
        "Thay đổi phần tử",
        "<pre>" +
          esc(json(d.changes)) +
          "</pre><details><summary>Flow đã lưu</summary><pre>" +
          esc(json(d.config)) +
          "</pre></details>",
      );
    }
    case "restore": {
      if (
        !confirm(
          "Thay bản nháp bằng phiên bản đã chọn? Bấm Lưu để ghi thành phiên bản mới.",
        )
      )
        return;
      const d = await api("version", { id: v });
      ai = "off";
      load(d);
      edit();
      return;
    }
    case "fresh": {
      openDialog(
        "Tạo kịch bản mới",
        input("Tên case", "freshName", "Kiểm tra trang") +
          input("URL trang kiểm thử", "freshURL", "https://") +
          input("Tiêu đề mong đợi", "freshTitle") +
          btn("Tạo bản nháp", "makeFresh", "", "primary"),
      );
      return;
    }
    case "makeFresh": {
      const url = new URL($("freshURL").value),
        title = $("freshTitle").value.trim();
      if (!["http:", "https:"].includes(url.protocol) || !title)
        throw Error("Cần URL HTTP(S) và tiêu đề mong đợi.");
      if (dirty && !confirm("Thay bản nháp chưa lưu?")) return;
      const config = {
        schema_version: 2,
        elements_file: "elements.json",
        environments: { default: { url: url.href } },
        run: ["TC_001"],
        cases: [
          {
            id: "TC_001",
            name: $("freshName").value,
            steps: [
              newStep("get_domain"),
              {
                id: "title",
                name: "Kiểm tra tiêu đề",
                type: "verify",
                result: { type: "title", value: title },
              },
            ],
          },
        ],
      };
      modal.close();
      ai = "off";
      load({
        config,
        catalog: { elements: { page: { selectors: ["body"] } } },
      });
      edit();
      return;
    }
    case "exportFlow":
      return download("flow.json", flow);
    case "exportItems":
      return download("elements.json", { elements: items });
    case "import": {
      const files = [...$("filesInput").files];
      if (files.length !== 2) throw Error("Chọn cùng lúc hai tệp JSON.");
      const data = await Promise.all(
        files.map(async (f) =>
          JSON.parse((await f.text()).replace(/^\uFEFF/, "")),
        ),
      );
      const config = data.find((x) => x.schema_version === 2),
        catalog = data.find((x) => x.elements);
      if (
        !config ||
        !catalog ||
        !config.cases?.length ||
        config.cases.some(
          (c) => !Array.isArray(c.steps) || c.steps.length === 0,
        )
      )
        throw Error("Cần flow schema v2 và tệp elements.");
      config.elements_file = "elements.json";
      await api("validate", { ...payload(), config, catalog, suite: "" });
      if (dirty && !confirm("Thay bản nháp chưa lưu?")) return;
      modal.close();
      ai = "off";
      load({ config, catalog });
      edit();
      return;
    }
    default:
      return;
  }
  edit();
  render();
  if (a === "apply" || a === "accept")
    status("Đã áp dụng vào bản nháp. Kiểm tra lại rồi lưu phiên bản.");
}
document.onclick = (e) => {
  const b = e.target.closest("[data-act]");
  if (b && ready) handle(b.dataset.act, b.dataset.arg).catch(error);
};
$("files").onclick = () =>
  openDialog(
    "Tệp dự án",
    `${btn("＋ Kịch bản mới", "fresh")}<hr><p>Xuất từng tệp và giữ chúng trong cùng thư mục.</p><div class="row">${btn("Tải flow.json", "exportFlow")}${btn("Tải elements.json", "exportItems")}</div><hr><p>Nhập cùng lúc flow schema v2 và danh sách phần tử.</p><input type="file" multiple accept=".json" id="filesInput"><p></p>${btn("Nhập hai tệp", "import", "", "primary")}`,
  );
for (const op of ["save", "validate", "run"])
  $(op).onclick = async () => {
    if (!ready) return;
    if (op === "run" && ai !== "off" && !healingReady)
      return status(
        "Chưa cấu hình nhà cung cấp AI. Chọn Tắt để chạy cục bộ.",
        true,
      );
    const snapshot = payload(),
      before = json(snapshot);
    $(op).disabled = true;
    try {
      const data = await api(op, {
        ...snapshot,
        fixture: op === "run" ? fixture : null,
        debug: op === "run" && debugMode,
        evidence: op === "run" && evidenceMode,
        note: op === "save" ? "Lưu từ Studio" : "",
      });
      if (op === "save") {
        dirty = before !== json(payload());
        project = data;
        status(
          dirty
            ? "Đã lưu. Có thay đổi mới."
            : "Đã lưu phiên bản " + data.revision.slice(0, 8),
        );
        if (tab === 3) render();
      }
      if (op === "validate") status("Cấu hình hợp lệ");
      if (op === "run") {
        selectedJob = data.id;
        tab = 2;
        status("Đã gửi bản nháp để chạy");
        render();
      }
    } catch (e) {
      error(e);
    } finally {
      $(op).disabled = false;
    }
  };
window.onbeforeunload = (e) => {
  if (dirty) {
    e.preventDefault();
    e.returnValue = "";
  }
};
try {
  const session = await api("session");
  token = session.token;
  geminiReady = session.gemini;
  providerName = session.provider;
  healingReady = session.healing_ready;
  visionEnabled = session.vision;
  project = await api("load", {});
  projects = project.projects;
  browserOptions = project.browser_settings;
  load(project);
  ready = true;
  status(
    project.revision
      ? "Đã mở phiên bản " + project.revision.slice(0, 8)
      : "Ví dụ lưu nháp · Chạy trên trang cục bộ",
  );
} catch (e) {
  error(e);
}
function toolbar() {
  if ($("browserSummary"))
    $("browserSummary").textContent = browserSummary(browserOptions);
  $("context").innerHTML =
    `<select id="projectPick" aria-label="Dự án">${options(projects, activeProject)}</select>
 ${btn("＋ Dự án", "x-project")}
 <select id="envPick" aria-label="Môi trường">${options(names(Object.keys(flow.environments)), flow.default_environment || "default")}</select>
 <select id="suitePick" aria-label="Suite">${options({ "": "Case đã chọn", ...names(Object.keys(flow.suites || {})) }, suite)}</select>
 ${btn("Cấu hình chạy", "x-config")}<span></span>
 ${btn("Nâng cao" + (debugMode ? " · Debug" : "") + (evidenceMode ? " · Trace" : ""), "v-tools")} ${btn("＋ Viết tiếng Việt", "x-write")}${btn(record ? "● Xem phiên ghi" : "● Ghi thao tác", "x-record", "", "record")}`;
  $("projectPick").onchange = (e) => {
    if (record || (dirty && !confirm("Rời bản nháp chưa lưu?"))) {
      e.target.value = activeProject;
      if (record) status("Dừng ghi trước khi đổi dự án.", true);
      return;
    }
    dirty = false;
    location.search = "?project=" + encodeURIComponent(e.target.value);
  };
  $("envPick").onchange = (e) => {
    flow.default_environment = e.target.value;
    edit();
    render();
  };
  $("suitePick").onchange = (e) => {
    suite = e.target.value;
    flow.studio_suite = suite;
    edit();
    status("Sẽ chạy " + (suite ? flow.suites[suite] : flow.run).join(", "));
  };
}
async function setupRun() {
  const prefs = await api("browser", {});
  browserOptions = prefs.settings;
  const env = flow.default_environment || "default";
  openDialog(
    "Cấu hình chạy",
    `${browserFields(browserOptions, prefs.desktop)}<hr><h3>Môi trường</h3>
 ${input("Tên môi trường hiện tại hoặc mới", "envName", env)}
 ${input("URL", "envUrl", flow.environments[env].url)}
 ${btn("Lưu môi trường", "x-env")}<hr><h3>Test suite</h3>
 ${input("Tên nhóm hiện tại hoặc mới", "suiteName", suite)}
 ${flow.cases.map((c, i) => `<label><input type="checkbox" name="member" value="${i}" ${(suite ? flow.suites[suite] : flow.run).includes(c.id) ? "checked" : ""}> ${esc(c.id)} · ${esc(c.name)}</label>`).join("")}
 <div class="row">${btn("Lưu nhóm", "x-suite")}${suite ? btn("Xóa nhóm", "x-delSuite", "", "danger") : ""}</div>`,
  );
  modal.scrollTop = 0;
  configureBrowser(prefs.desktop);
}
function preview(plan) {
  draftPlan = plan;
  openDialog(
    "Xem trước kịch bản",
    `${input("Tên test case", "planName", plan.url ? "Ghi thao tác" : "Kịch bản tiếng Việt")}
 <p>${plan.steps.length} bước · ${Object.keys(plan.elements).length} phần tử mới</p>
 ${plan.url ? `<p>Trang đã ghi · ${esc(plan.url)}. Bước đầu sẽ dùng URL này.</p>` : ""}
 ${plan.url && Object.keys(plan.elements).length ? btn("Chỉ nhập phần tử", "v-importOnly") : ""}
 ${plan.suggestion ? `<label><input type="checkbox" id="suggestTitle"> Thêm kiểm tra tiêu đề “${esc(plan.suggestion)}”</label>` : ""}
 ${plan.steps.some((s, i) => i && plan.steps.slice(0, i).some((t) => t.type === s.type && t.target && s.target === t.target)) ? "<p>Có thao tác lặp lại. Có thể chọn nhóm bước rồi dùng Nâng cao → call_flow.</p>" : ""}
 <pre>${esc(json(plan))}</pre>
 <p>Kiểm tra dữ liệu trước khi thêm. Lần chạy tiếp theo sẽ chỉ chọn case mới.</p>
 ${btn("Thêm vào bản nháp", "x-add", "", "primary")}`,
  );
}
function recordingWindow() {
  openDialog(
    "Ghi thao tác",
    `<p id="recState">Đang mở cửa sổ…</p>
 <p>Thao tác trên trang thử nghiệm. Alt + nhấn vào phần tử để thêm kiểm tra hiển thị. Shift + nhấn để lấy phần tử, Ctrl + nhấn để ghi hover. Chỉ dùng trang và iframe cùng nguồn.</p>
 ${btn("Dừng và xem trước", "x-stop", "", "primary")}`,
  );
}
async function pollRecord(action = "status") {
  clearTimeout(recordTimer);
  if (!record) return;
  const info = await api("record", { action, id: record.id });
  if (!record || info.id !== record.id) return;
  const el = $("recState");
  if (info.state === "finished") {
    record = null;
    toolbar();
    if (info.error) throw Error(info.error);
    if (modal.open) modal.close();
    return preview({
      steps: info.steps,
      elements: info.elements,
      url: info.url,
      suggestion: info.title,
    });
  }
  if (el)
    el.textContent =
      (info.state === "starting" ? "Đang mở trình duyệt" : "Đang ghi") +
      " · " +
      info.count +
      " bước";
  recordTimer = setTimeout(() => pollRecord().catch(error), 650);
}
async function extra(a, v) {
  if (a === "x-project")
    return openDialog(
      "Tạo dự án từ bản nháp",
      `<p>Sao chép cấu hình hiện tại sang dự án có lịch sử riêng. Dùng Tệp dự án → Kịch bản mới để bắt đầu lại.</p>${input("Tên dự án", "projectName")}${btn("Tạo và mở", "x-create", "", "primary")}`,
    );
  if (a === "x-create") {
    if (record) throw Error("Dừng phiên ghi trước.");
    const p = await api("new-project", {
      ...payload(),
      name: $("projectName").value,
    });
    dirty = false;
    location.search = "?project=" + p.key;
    return;
  }
  if (a === "x-release") {
    await api("release", { id: v });
    status("Đang đóng trình duyệt…");
    return;
  }
  if (a === "x-config") return setupRun();
  if (["x-env", "x-suite", "x-delSuite"].includes(a)) {
    const name = $(a === "x-env" ? "envName" : "suiteName").value.trim();
    if (
      !/^[\p{L}\d][\p{L}\d_. -]{0,55}$/u.test(name) ||
      name in Object.prototype
    )
      throw Error("Tên không hợp lệ");
    if (a === "x-env") {
      const url = $("envUrl").value.trim();
      if (!url) throw Error("Thiếu URL");
      flow.environments[name] = {
        ...(flow.environments[name] ||
          flow.environments[flow.default_environment || "default"]),
        url,
      };
      flow.default_environment = name;
    } else if (a === "x-suite") {
      const ids = [...modal.querySelectorAll("[name=member]:checked")].map(
        (e) => flow.cases[+e.value].id,
      );
      if (!ids.length) throw Error("Chọn ít nhất một case");
      flow.suites ??= {};
      flow.suites[name] = ids;
      suite = name;
      flow.studio_suite = suite;
    } else {
      delete flow.suites[suite];
      suite = "";
      delete flow.studio_suite;
    }
    modal.close();
    edit();
    render();
    return;
  }
  if (a === "x-write") {
    const sample =
      items.body && items.save && items.result
        ? "Mở trang\nNhập body = Bài thử\nNhấn save\nKiểm tra result = Bài thử"
        : "Mở trang\nKiểm tra " + Object.keys(items)[0] + " hiển thị";
    return openDialog(
      "Viết test bằng tiếng Việt",
      `<p>Dùng mã phần tử hoặc tên truy cập duy nhất. Mỗi dòng một bước.</p>
  <details><summary>Phần tử có sẵn</summary><pre>${esc(Object.keys(items).join(", "))}</pre></details>
  ${input("Mô tả", "describe", sample, "area")}
  <small>Mở trang · Nhập mã = giá trị · Nhấn mã · Enter tại mã · Kiểm tra mã hiển thị · Kiểm tra mã = chữ · Tiêu đề = chữ</small>
  <label><input type="checkbox" id="useGemini" ${geminiReady ? "" : "disabled"}> Dùng Gemini cho câu tự do, gửi mô tả và danh sách mã, tên phần tử</label>
  ${btn("Tạo bản xem trước", "x-generate", "", "primary")}`,
    );
  }
  if (a === "x-generate") {
    const text = $("describe").value;
    const plan = await api("generate", {
      text,
      gemini: $("useGemini").checked,
      targets: Object.fromEntries(
        Object.entries(items).map(([k, x]) => [k, x.name || ""]),
      ),
    });
    if (modal.open && $("describe")?.value === text) preview(plan);
    return;
  }
  if (a === "x-record") {
    if (record) {
      recordingWindow();
      return pollRecord();
    }
    const url =
      flow.environments[flow.default_environment || "default"].url || "";
    return openDialog(
      "Ghi trong cửa sổ Chromium riêng",
      `<p>Chỉ dùng dữ liệu QA. Không nhập thông tin riêng tư. Dữ liệu ô nhập thông thường sẽ xuất hiện trong bản nháp.</p>${input("URL thử nghiệm HTTP(S) · trang mẫu có sẵn tại /practice.html", "recordUrl", /^https?:/.test(url) ? url : location.origin + "/practice.html")}${btn("Bắt đầu ghi", "x-start", "", "primary")}`,
    );
  }
  if (a === "x-start") {
    record = await api("record", {
      action: "start",
      url: $("recordUrl").value.trim(),
    });
    recordingWindow();
    toolbar();
    return pollRecord();
  }
  if (a === "x-stop") return pollRecord("stop");
  if (a === "x-add") {
    const id = "TC_" + uid();
    const plan = structuredClone(draftPlan);
    if ($("suggestTitle")?.checked)
      plan.steps.push({
        id: "title_" + uid(),
        type: "verify",
        name: "Kiểm tra tiêu đề",
        result: { type: "title", value: plan.suggestion },
      });
    if (
      plan.url &&
      plan.url !== flow.environments[flow.default_environment || "default"].url
    )
      plan.steps[0].value = plan.url;
    const c = { id, name: $("planName").value || id, steps: plan.steps };
    const config = {
        ...flow,
        studio_suite: "",
        run: [id],
        cases: [...flow.cases, c],
      },
      catalog = { elements: { ...items, ...plan.elements } };
    await api("validate", { ...payload(), suite: "", config, catalog });
    modal.close();
    load({ config, catalog });
    ci = flow.cases.length - 1;
    edit();
    render();
  }
}
async function overview() {
  const id = ++requestId;
  const d = await api("dashboard", {});
  if (tab !== 4 || id !== requestId) return;
  const rows = d.history,
    passed = rows.filter((r) => r.state === "passed").length;
  const recent = rows.slice(0, 24).reverse(),
    max = Math.max(1, ...recent.map((r) => r.seconds));
  app.innerHTML = `<div class="row"><h1>${esc(projects[activeProject])} · Tổng quan Web</h1>${btn("Làm mới", "tab", 4)}</div>
 <div class="stats">${[
   ["Lần chạy đã kết thúc", rows.length],
   [
     "Tỷ lệ đạt",
     rows.length ? Math.round((100 * passed) / rows.length) + "%" : "—",
   ],
   ["Bước lỗi", rows.reduce((n, r) => n + r.failed, 0)],
   ["Lượt tìm thay thế", rows.reduce((n, r) => n + r.recovered, 0)],
 ]
   .map(([k, v]) => `<article>${k}<strong>${v}</strong></article>`)
   .join("")}</div>
 <article><h2>Thời gian các lần chạy gần đây</h2><small>Tổng giây của các bước · xanh là đạt, đỏ là lỗi hoặc gián đoạn · chọn cột để xem chi tiết</small>
 <div class="trend">${recent.map((r) => `<button data-act="job" data-arg="${esc(r.id)}" class="${r.state === "passed" ? "" : "fail"}" title="${date(r.started)} · ${r.seconds}s" style="height:${Math.max(8, (100 * r.seconds) / max)}%"></button>`).join("")}</div></article>
 <div class="stats"><article><h2>Nhóm lỗi</h2>${
   Object.entries(d.errors)
     .map(([k, n]) => `<p>${esc(k)} · ${n}</p>`)
     .join("") || "Chưa có lỗi"
 }</article>
 <article><h2>Bước lỗi nhiều nhất</h2>${d.hot.map(([c, s, n]) => `<p>${esc(c)} / ${esc(s)} · ${n}</p>`).join("") || "Chưa có bước lỗi"}</article></div>
 <article style="overflow:auto"><h2>Lịch sử chạy</h2><table id="history"><thead><tr><th>Thời gian</th><th>Môi trường</th><th>Nhóm</th><th>Engine</th><th>Số bước</th><th>Kết quả</th></tr></thead>
 <tbody>${rows.map((r) => `<tr><td>${date(r.started)}</td><td>${esc(r.environment)}</td><td>${esc(r.suite || "Đã chọn")}</td><td>${esc(r.engine)}</td><td>${r.steps}</td><td>${btn(r.state, "job", r.id, r.state === "passed" ? "passed" : "failed")}</td></tr>`).join("")}</tbody></table></article>`;
}
function advancedTools() {
  const c = flow.cases[ci],
    s = c.steps[si];
  const group = s
    ? `<h3>Gói các bước liên tiếp vào khối</h3>
 ${select("Từ bước " + (si + 1) + " đến", "endStep", Object.fromEntries(c.steps.map((x, i) => [i, i + 1 + " · " + (x.name || x.type)]).slice(si)), String(si))}
 ${select("Loại khối", "blockKind", names(["if", "for_each", "while", "retry", "setup", "teardown", "try_catch", "call_flow"]), "if")}
 ${select("Phần tử cho điều kiện hiển thị", "guard", names(Object.keys(items)), s.target || Object.keys(items)[0])}
 ${input("Tên biến vòng lặp / flow", "loopVar", "item")}
 ${input("Danh sách JSON cho for_each", "loopValues", '["A","B"]')}
 ${btn("Tạo khối", "v-wrap")}<small> Chỉnh điều kiện, else và catch qua JSON bước.</small>`
    : "";
  openDialog(
    "Bộ công cụ nâng cao",
    `<div class="row">${btn("Nhập dữ liệu", "v-data")}${btn("Kho theo trang", "v-pages")}${btn("Flow dùng chung", "v-flows")}</div>
 <h3>Chế độ chạy</h3>
 <label><input type="checkbox" id="debugMode" ${debugMode ? "checked" : ""}> Debug từng bước và breakpoint</label>
 <label><input type="checkbox" id="evidenceMode" ${evidenceMode ? "checked" : ""}> Lưu trace và sự kiện (ảnh lỗi, video đặt ở Cấu hình chạy)</label>
 <small>Chỉ dùng dữ liệu thử. Trace và video có thể chứa toàn bộ nội dung trang, thao tác và dữ liệu mạng.</small>
 <details><summary>Tệp upload thử nghiệm</summary>
 <p>${esc(fixture?.name || "Chưa chọn tệp")} · tối đa 600 KB, chỉ gửi khi chạy.</p><input type="file" id="fixtureFile">${btn("Dùng tệp", "v-fixture")} ${btn("Bỏ chọn", "v-forget")}</details>
 ${btn("Debug từ bước đang chọn", "v-startHere")}
 ${group}<hr>
 ${select("Thêm bước nâng cao", "moreStep", names(["set_variable", "extract_text", "extract_attribute", "assert_value", "wait_until", "select", "press", "tab", "upload", "download", "drag", "dialog", "check", "uncheck", "call_flow"]), "set_variable")}
 ${btn("Thêm và chỉnh JSON", "v-more")}`,
  );
  $("debugMode").onchange = (e) => {
    debugMode = e.target.checked;
    toolbar();
  };
  $("evidenceMode").onchange = (e) => {
    evidenceMode = e.target.checked;
    toolbar();
  };
}
function debugPanel(job, d) {
  if (!job.debug || job.state !== "running") return "";
  if (!d.paused)
    return `<article>Đang chạy ${btn("Tạm dừng", "v-pause")}</article>`;
  return `<article><h2>Debug · ${esc(d.case)} · bước ${d.number}</h2>
 <div class="row">${d.failed ? btn("Thử lại bước đọc", "v-retry", d.number, "primary") : btn("Bước tiếp", "v-step", d.number, "primary")}${btn("Tiếp tục", "v-resume", d.number)}${btn("Dừng", "v-stop", d.number, "danger")}</div>
 ${d.editable ? input("Thử selector khác cho bước này", "trySelector") : ""}
 <p class="danger">${esc(d.failed)}</p><pre>${esc(json({ step: d.step, variables: d.variables }))}</pre>
 ${d.number > 1 ? `<img style="max-width:100%" alt="Trang trước bước" src="/reports/${job.id}/preview.png?n=${d.number}" onerror="this.hidden=true">` : ""}</article>`;
}
async function advanced(a, v) {
  const c = flow.cases[ci],
    steps = c.steps,
    t = Object.keys(items)[0];
  if (a === "v-importOnly") {
    const catalog = { elements: { ...items, ...draftPlan.elements } };
    await api("validate", { ...payload(), catalog });
    items = catalog.elements;
    key = Object.keys(draftPlan.elements)[0];
    tab = 1;
    modal.close();
    edit();
    render();
    return;
  }
  if (a === "v-tools") return advancedTools();
  if (a === "v-forget") {
    fixture = null;
    return advancedTools();
  }
  if (a === "v-fixture") {
    const f = $("fixtureFile").files[0];
    if (!f || f.size > 600000) throw Error("Chọn tệp dưới 600 KB");
    fixture = {
      name: f.name,
      blob: btoa(
        Array.from(new Uint8Array(await f.arrayBuffer()), (x) =>
          String.fromCharCode(x),
        ).join(""),
      ),
    };
    return advancedTools();
  }
  if (a === "v-startHere") {
    if (
      !confirm(
        "Chạy setup và các bước từ bước đang chọn. Các bước chuẩn bị khác sẽ bị bỏ qua.",
      )
    )
      return;
    const config = structuredClone(flow);
    config.run = [c.id];
    config.cases[ci].steps = steps.filter(
      (s, i) => i >= si || ["setup", "teardown"].includes(s.type),
    );
    const data = await api("run", {
      ...payload(),
      suite: "",
      config,
      fixture,
      debug: true,
      evidence: evidenceMode,
      ai: "off",
    });
    modal.close();
    selectedJob = data.id;
    tab = 2;
    render();
    return;
  }
  if (a === "v-break") {
    steps[si].breakpoint = !steps[si].breakpoint;
    edit();
    render();
    return;
  }
  if (["v-retry", "v-step", "v-resume", "v-stop", "v-pause"].includes(a)) {
    await api("debug", {
      id: selectedJob,
      action: a.slice(2),
      number: +v,
      selector: $("trySelector")?.value,
    });
    return setTimeout(() => results().catch(error), 300);
  }
  if (a === "v-flows")
    return raw("Flow dùng chung", flow.flows || {}, (x) => (flow.flows = x));
  if (a === "v-more") {
    const k = $("moreStep").value;
    let step = { id: "s_" + uid(), type: k, name: k };
    if (
      [
        "extract_text",
        "extract_attribute",
        "select",
        "press",
        "upload",
        "download",
        "drag",
        "check",
        "uncheck",
      ].includes(k)
    )
      step.target = t;
    if (["extract_text", "extract_attribute", "set_variable"].includes(k))
      step.var = "value";
    if (k === "extract_attribute") step.attribute = "title";
    if (k === "drag") step.target_2 = t;
    if (k === "wait_until") step.condition = { type: "visible", target: t };
    if (k === "assert_value")
      step.condition = { type: "equals", left: "${vars.value}", right: "QA" };
    if (k === "call_flow")
      step.flow = Object.keys(flow.flows || {})[0] || "shared";
    const defaults = {
      select: "",
      press: "Tab",
      tab: 0,
      dialog: "dismiss",
      upload: "demo.txt",
      set_variable: "QA",
    };
    if (k in defaults) step.value = defaults[k];
    return raw("Bước " + k, step, (x) => {
      steps.push(x);
      si = steps.length - 1;
    });
  }
  if (a === "v-wrap") {
    const k = $("blockKind").value,
      end = +$("endStep").value,
      part = steps.slice(si, end + 1);
    const variable = $("loopVar").value;
    if (!/^[a-zA-Z_]\w*$/.test(variable) || variable in Object.prototype)
      throw Error("Tên không hợp lệ");
    const group = { id: "s_" + uid(), name: k, type: k, steps: part };
    if (k === "if" || k === "while")
      group.condition = { type: "visible", target: $("guard").value };
    if (k === "if") {
      group.then = part;
      delete group.steps;
      group.else = [];
    }
    if (k === "while" || k === "retry") group.limit = 3;
    if (k === "for_each") {
      group.var = variable;
      group.items = JSON.parse($("loopValues").value);
    }
    if (k === "try_catch")
      group.catch = [
        { type: "set_variable", var: "caught", value: "${vars.error}" },
      ];
    if (k === "call_flow") {
      flow.flows ??= {};
      if (Object.hasOwn(flow.flows, variable)) throw Error("Trùng tên flow");
      flow.flows[variable] = part;
      group.flow = variable;
      delete group.steps;
    }
    steps.splice(si, part.length, group);
  } else if (a === "v-pages") {
    const pages = [
      ...new Set(
        Object.keys(items).map((k) => (k.includes(".") ? k.split(".")[0] : "")),
      ),
    ];
    return openDialog(
      "Kho phần tử theo trang",
      `<p>Dùng tên dạng editor.save. Khi nhập một trang, tên trang được thêm vào trước mã phần tử.</p>
   ${pages.map((p) => btn("Xuất " + (p || "chung"), "v-exportPage", p)).join(" ")}
   ${input("Tên trang", "pageName", "editor")}<input id="pageFile" type="file" accept=".json">${btn("Nhập trang", "v-addPage")}`,
    );
  } else if (a === "v-exportPage") {
    const subset = Object.entries(items)
      .filter(([k]) => (v ? k.startsWith(v + ".") : !k.includes(".")))
      .map(([k, x]) => [v ? k.slice(v.length + 1) : k, x]);
    return download((v || "common") + ".json", {
      elements: Object.fromEntries(subset),
    });
  } else if (a === "v-addPage") {
    const p = $("pageName").value.trim(),
      data = JSON.parse(await $("pageFile").files[0].text());
    if (!/^[\w-]+$/.test(p) || !data.elements)
      throw Error("Tên hoặc tệp trang không hợp lệ");
    const next = { ...items };
    for (const [k, x] of Object.entries(data.elements)) {
      if (Object.hasOwn(next, p + "." + k)) throw Error("Trùng mã " + k);
      next[p + "." + k] = x;
    }
    await api("validate", { ...payload(), catalog: { elements: next } });
    items = next;
    tab = 1;
    key = p + "." + Object.keys(data.elements)[0];
  } else if (a === "v-data") {
    openDialog(
      "Dữ liệu cho " + c.id,
      `${input("Tên bộ dữ liệu mới", "dataName", "data_" + uid())}
   <input type="file" id="dataFile" accept=".xlsx,.csv,.json">${btn("Đọc tệp", "v-read")}
   <hr><h3>Dữ liệu thử Faker</h3>${input("Số dòng", "fakeCount", "5")}
   ${input("Các cột JSON", "fakeCols", '{"text":"word","city":"city"}')}
   ${btn("Sinh dữ liệu", "v-fake")}<div id="sample"></div>`,
    );
    return;
  } else if (a === "v-read" || a === "v-fake") {
    let body;
    if (a === "v-read") {
      const file = $("dataFile").files[0];
      if (!file || file.size > 700000) throw Error("Chọn tệp dưới 700 KB");
      const bytes = new Uint8Array(await file.arrayBuffer());
      body = {
        file: file.name,
        blob: btoa(Array.from(bytes, (x) => String.fromCharCode(x)).join("")),
      };
    } else
      body = {
        count: +$("fakeCount").value,
        columns: JSON.parse($("fakeCols").value),
      };
    sampleRows = await api("data", body);
    $("sample").innerHTML =
      `<pre>${esc(json(sampleRows.slice(0, 4)))}</pre>${btn("Gắn " + sampleRows.length + " dòng vào case", "v-attach")}`;
    return;
  } else if (a === "v-attach") {
    const name = $("dataName").value.trim();
    flow.datasets ??= {};
    if (!name || name in flow.datasets) throw Error("Cần tên mới");
    flow.datasets[name] = sampleRows;
    c.dataset = name;
  } else if (a === "v-meta") {
    return raw("Đặc điểm DOM, iframe và tùy chọn AI", items[key], (x) => {
      if (!x || typeof x !== "object") throw Error("Thiếu cấu hình");
      items[key] = x;
    });
  } else if (a === "v-fingerprint") {
    const event = details.healing[+v];
    checkDraft(event.key);
    items[event.key].selectors = [
      ...new Set([event.selector, ...(items[event.key].selectors || [])]),
    ];
  } else return;
  modal.close();
  edit();
  render();
}

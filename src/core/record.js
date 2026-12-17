(origin) => {
  if (location.origin !== origin) return;
  function selector(el) {
    const root = el.getRootNode(),
      prefix = root.host ? selector(root.host) + " " : "";
    for (const a of [
      "data-testid",
      "data-test",
      "id",
      "aria-label",
      "name",
      "placeholder",
    ]) {
      const value = el.getAttribute(a);
      if (value) {
        const css = el.localName + "[" + a + '="' + CSS.escape(value) + '"]';
        if (root.querySelectorAll(css).length === 1) return prefix + css;
      }
    }
    const parts = [];
    for (let node = el; node; node = node.parentElement) {
      const siblings = [...node.parentNode.children].filter(
        (x) => x.localName === node.localName,
      );
      parts.unshift(
        node.localName +
          (siblings.length > 1
            ? ":nth-of-type(" + (siblings.indexOf(node) + 1) + ")"
            : ""),
      );
      const css = parts.join(" > ");
      if (root.querySelectorAll(css).length === 1) return prefix + css;
    }
  }
  function send(type, el, value) {
    if (
      !el ||
      el.closest(
        '[data-private],[autocomplete*="password" i],[autocomplete*="cc-" i],[autocomplete="one-time-code" i]',
      )
    )
      return;
    if (el.matches("input") && ["password", "hidden"].includes(el.type)) return;
    if (
      /password|passwd|secret|token|otp|credit|cvv|pin_code/i.test(
        [el.name, el.id, el.placeholder, el.getAttribute("aria-label")].join(
          " ",
        ),
      )
    )
      return;
    const frames = [];
    try {
      for (let w = window; w !== top; w = w.parent) {
        if (!w.frameElement) return;
        frames.unshift(selector(w.frameElement));
      }
    } catch {
      return;
    }
    const css = selector(el);
    const fingerprint = {
      tag: el.localName,
      role: el.getAttribute("role") || "",
      label: (
        el.getAttribute("aria-label") ||
        el.placeholder ||
        (el.matches("button,a,[role=button]") ? el.innerText : "") ||
        ""
      )
        .trim()
        .slice(0, 100),
      parent: el.parentElement?.localName || "",
      type: el.getAttribute("type") || "",
    };
    const alternatives = [];
    for (const a of [
      "data-testid",
      "id",
      "name",
      "placeholder",
      "aria-label",
    ]) {
      const val = el.getAttribute(a);
      if (val && el.getRootNode() === document) {
        const s = "[" + a + '="' + CSS.escape(val) + '"]';
        if (document.querySelectorAll(s).length === 1) alternatives.push(s);
      }
    }
    if (
      el.id &&
      /^[\w.-]+$/.test(el.id) &&
      el.getRootNode() === document &&
      document.querySelectorAll("#" + CSS.escape(el.id)).length === 1
    )
      alternatives.push('xpath=//*[@id="' + el.id + '"]');
    if (css)
      window.__utCapture({
        type,
        css,
        value,
        frames,
        fingerprint,
        alternatives,
      });
  }
  const on = (type, fn) =>
    document.addEventListener(
      type,
      (e) => {
        if (e.isTrusted) fn(e, e.composedPath()[0]);
      },
      true,
    );
  let prev, outline;
  on("pointermove", (e, el) => {
    if (prev && prev !== el) prev.style.outline = outline;
    if (prev !== el) {
      prev = el;
      outline = el.style.outline;
    }
    el.style.outline = e.altKey || e.shiftKey ? "3px solid #149a82" : outline;
  });
  on("click", (e, el) => {
    if (e.shiftKey || e.altKey || e.ctrlKey) {
      e.preventDefault();
      e.stopImmediatePropagation();
      send(e.altKey ? "verify" : e.shiftKey ? "inspect" : "move", el);
      return;
    }
    if (el.matches("canvas"))
      return send("canvas", el, { x: e.offsetX, y: e.offsetY });
    const btn = el.closest(
      "button,a[href],[role=button],input[type=checkbox],input[type=radio],input[type=submit],input[type=button]",
    );
    if (btn) send(btn.hasAttribute("download") ? "download" : "click", btn);
  });
  on("change", (e, el) => {
    if (el.matches("select"))
      send(
        "select",
        el,
        el.multiple ? [...el.selectedOptions].map((o) => o.value) : el.value,
      );
    if (el.matches("input[type=file]") && el.files.length)
      send("upload", el, el.files[0].name);
  });
  on("input", (e, el) => {
    if (
      el.matches("input,textarea") &&
      !["checkbox", "radio", "file"].includes(el.type)
    )
      send("clear_and_input", el, el.value);
    else if (el.isContentEditable) send("clear_and_input", el, el.innerText);
  });
  on("keydown", (e, el) => {
    if (e.key === "Enter" && el.matches("input")) send("enter", el);
    else if (["Escape", "Tab", "ArrowDown", "ArrowUp"].includes(e.key))
      send("press", el, e.key);
    else if ((e.ctrlKey || e.metaKey) && ["a", "s", "z"].includes(e.key))
      send("press", el, (e.metaKey ? "Meta" : "Control") + "+" + e.key);
  });
  let source;
  on("dragstart", (e, el) => (source = selector(el)));
  on("drop", (e, el) => {
    if (source) send("drag", el, source);
    source = null;
  });
};

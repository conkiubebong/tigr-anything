/* Walks the rendered DOM and returns the tigr-anything/ui@1 layout tree.
 * Needs capture-web-widgets.js evaluated first: geometry and computed styles
 * come from captureDaoMaiUIWidgets. Never reads a field's value. No network. */
(() => {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1;
  const paint = canvas.getContext("2d", { willReadFrequently: true });
  const hex2 = (n) => n.toString(16).padStart(2, "0");
  // Any CSS colour syntax (rgb, oklch, color()) to #rrggbb[aa]; "" when clear.
  const color = (value, opacity = 1) => {
    if (!value || value === "transparent" || value === "none") return "";
    paint.clearRect(0, 0, 1, 1);
    paint.fillStyle = "#000";
    paint.fillStyle = value;
    paint.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = paint.getImageData(0, 0, 1, 1).data;
    const alpha = Math.round(a * opacity);
    if (alpha <= 2) return "";
    return "#" + hex2(r) + hex2(g) + hex2(b) + (alpha >= 253 ? "" : hex2(alpha));
  };
  const px = (value) => Math.round(parseFloat(value) || 0);
  const box = (r) => [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)];
  // Long key-like runs are never copied into the tree.
  const redact = (text) => text
    .replace(/eyJ[\w-]{8,}\.[\w-]+\.[\w-]+/g, "[redacted]")
    .replace(/(?=[\w+\/=-]*\d)(?=[\w+\/=-]*[A-Za-z])[\w+\/=-]{24,}/g, "[redacted]");

  const TEXT_INPUTS = ["", "text", "password", "search", "email", "number", "tel", "url"];
  const kindOf = (el) => {
    const tag = el.localName;
    const role = el.getAttribute("role");
    if (tag === "input") {
      const type = (el.getAttribute("type") || "").toLowerCase();
      if (TEXT_INPUTS.includes(type)) return type === "password" ? "password" : "input";
      if (type === "checkbox" || type === "radio") return "checkbox";
      if (["button", "submit", "reset"].includes(type)) return "button";
      return "unsupported:input-" + type;
    }
    if (tag === "button" || role === "button" || role === "tab") return "button";
    if (["img", "svg", "canvas", "video", "iframe", "select", "textarea", "progress", "meter"].includes(tag)) {
      return "unsupported:" + tag;
    }
    if (tag === "a" && el.hasAttribute("href")) return "link";
    return "";
  };
  const iconFont = (family) => /icon|symbols|fontawesome|lucide|glyph/i.test(family);

  // The visible lines of the text nodes directly inside `el`.
  const linesOf = (el, transform) => {
    const range = document.createRange();
    const lines = [];
    for (const node of el.childNodes) {
      if (node.nodeType !== Node.TEXT_NODE || !node.data.trim()) continue;
      for (const word of node.data.matchAll(/\S+/g)) {
        range.setStart(node, word.index);
        range.setEnd(node, word.index + word[0].length);
        const r = range.getClientRects()[0];
        if (!r || r.width <= 0 || r.height <= 0) continue;
        let text = word[0];
        if (transform === "uppercase") text = text.toUpperCase();
        else if (transform === "lowercase") text = text.toLowerCase();
        else if (transform === "capitalize") text = text[0].toUpperCase() + text.slice(1);
        const last = lines[lines.length - 1];
        // Same row and next to it; text pushed far apart keeps its own position.
        const gap = last ? r.left - last.right : 0;
        if (last && Math.abs(last.top - r.top) < 3 && gap < r.height * 0.8) {
          if (gap < 1) last.words[last.words.length - 1] += text;
          else last.words.push(text);
          last.left = Math.min(last.left, r.left);
          last.right = Math.max(last.right, r.right);
          last.bottom = Math.max(last.bottom, r.bottom);
        } else {
          lines.push({ words: [text], left: r.left, right: r.right, top: r.top, bottom: r.bottom });
        }
      }
    }
    return lines.map((line) => ({
      t: redact(line.words.join(" ")),
      r: [Math.round(line.left), Math.round(line.top),
        Math.round(line.right - line.left), Math.round(line.bottom - line.top)],
    }));
  };

  const shadowOf = (value, opacity) => {
    if (!value || value === "none" || value.includes("inset")) return null;
    const first = value.split(/,(?![^(]*\))/)[0];
    const colour = first.match(/(rgba?|oklch|oklab|hsla?|color)\([^)]*\)|#[0-9a-f]+/i);
    const sizes = first.replace(colour ? colour[0] : "", "").match(/-?[\d.]+px/g) || [];
    if (!colour || sizes.length < 2) return null;
    const c = color(colour[0], opacity);
    return c ? { o: [0, 1, 2, 3].map((i) => px(sizes[i])), c } : null;
  };

  // A single linear-gradient: its angle and first and last colour.
  const gradientOf = (value, opacity) => {
    const inner = value.match(/^linear-gradient\((.*)\)$/);
    if (!inner || value.indexOf("gradient(", 16) >= 0 || value.includes("url(")) return null;
    const parts = inner[1].split(/,(?![^(]*\))/).map((part) => part.trim());
    let angle = 180;
    const turn = parts[0].match(/^(-?[\d.]+)deg$/);
    const sides = { "to top": 0, "to right": 90, "to bottom": 180, "to left": 270 };
    if (turn) { angle = Math.round(parseFloat(turn[1])); parts.shift(); }
    else if (parts[0] in sides) { angle = sides[parts[0]]; parts.shift(); }
    const colours = parts.map((part) => color(part.replace(/\s+-?[\d.]+(%|px)/g, ""), opacity) || "#00000000");
    if (colours.length < 2) return null;
    return { stops: colours.length, g: { a: ((angle % 360) + 360) % 360, c0: colours[0], c1: colours[colours.length - 1] } };
  };

  const look = (el, opacity) => {
    const s = getComputedStyle(el);
    const width = px(s.borderTopWidth);
    const out = {
      bg: color(s.backgroundColor, opacity),
      fg: color(s.color, opacity),
      bc: width > 0 && s.borderTopStyle !== "none" ? color(s.borderTopColor, opacity) : "",
    };
    out.ring = s.outlineStyle !== "none" && px(s.outlineWidth) > 0
      ? color(s.outlineColor, opacity) : "";
    out.sh = s.boxShadow === "none" ? "" : s.boxShadow;
    return out;
  };

  const state = { doc: null, elements: new Map(), opacity: new Map() };

  globalThis.__tuiFreeze = () => {
    const style = document.createElement("style");
    style.textContent = "*,*::before,*::after{transition:none!important;" +
      "animation:none!important;caret-color:transparent!important}";
    document.head.appendChild(style);
    document.activeElement?.blur?.();
  };

  globalThis.__tuiCapture = ({ theme = "light", maxNodes = 1500 } = {}) => {
    const candidates = [];
    const absorbed = new Set();
    const opacity = new Map();
    for (const el of document.body.querySelectorAll("*")) {
      const parentOpacity = opacity.get(el.parentElement) ?? 1;
      const s = getComputedStyle(el);
      const own = parentOpacity * parseFloat(s.opacity);
      opacity.set(el, own);
      if (absorbed.has(el.parentElement)) { absorbed.add(el); continue; }
      const r = el.getBoundingClientRect();
      if (own < 0.02 || s.visibility !== "visible" || s.display === "none" || r.width < 1 || r.height < 1) continue;
      if (r.right <= 0 || r.bottom <= 0 || r.left >= innerWidth || r.top >= innerHeight) continue;
      // Clipped away by a scrolling or hidden ancestor.
      let clipped = false;
      for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
        const as = getComputedStyle(a);
        if (as.overflowX === "visible" && as.overflowY === "visible") continue;
        const ar = a.getBoundingClientRect();
        if (r.right <= ar.left || r.left >= ar.right || r.bottom <= ar.top || r.top >= ar.bottom) {
          clipped = true;
          break;
        }
      }
      if (clipped) continue;
      let kind = kindOf(el);
      if (!kind && iconFont(s.fontFamily) && el.textContent.trim()) kind = "unsupported:icon-font";
      if (kind.startsWith("unsupported:")) absorbed.add(el);
      const hasBorder = ["Top", "Right", "Bottom", "Left"]
        .some((side) => px(s["border" + side + "Width"]) > 0 && color(s["border" + side + "Color"], own));
      const painted = color(s.backgroundColor, own) || hasBorder || s.boxShadow !== "none" || s.backgroundImage !== "none";
      const text = [...el.childNodes].some((n) => n.nodeType === Node.TEXT_NODE && n.data.trim());
      if (!kind) kind = painted ? "box" : text ? "text" : "";
      if (!kind) continue;
      candidates.push({ el, kind });
      if (candidates.length >= maxNodes) break;
    }

    const widgets = {};
    candidates.forEach(({ el }, i) => {
      el.setAttribute("data-tui", String(i + 1));
      widgets[i + 1] = `[data-tui="${i + 1}"]`;
    });
    const contract = captureDaoMaiUIWidgets({ widgets, state: theme });

    const nodes = [];
    const unresolved = [];
    state.elements.clear();
    // Buttons and links own every line written inside them.
    const owners = candidates.filter((c) => c.kind === "button" || c.kind === "link").map((c) => c.el);
    candidates.forEach(({ el, kind }, i) => {
      const id = i + 1;
      const measured = contract.widgets[id].elements[0];
      const { layout, paint: p, text: t } = measured.styles;
      const op = opacity.get(el);
      let parent = 0;
      for (let a = el.parentElement; a; a = a.parentElement) {
        if (a.hasAttribute("data-tui")) { parent = Number(a.getAttribute("data-tui")); break; }
      }
      const node = { id, p: parent, k: kind, r: box(measured.viewportRect) };
      const transform = getComputedStyle(el).textTransform;
      let lines = linesOf(el, transform);
      if (kind === "button" || kind === "link") {
        // The label is everything written inside, whatever the nesting.
        for (const child of el.querySelectorAll("*")) {
          const cs = getComputedStyle(child);
          if (child.closest("svg") || cs.visibility !== "visible") continue;
          if (iconFont(cs.fontFamily)) continue;
          lines = lines.concat(linesOf(child, cs.textTransform));
        }
        if (el.localName === "input") {
          const label = redact(el.getAttribute("value") || "");
          if (label) lines = [{ t: label, r: node.r }];
        }
        if (el.querySelector("svg,img")) unresolved.push({ id, kind: "icon", why: "icon inside " + kind, r: node.r });
      }
      if (kind === "unsupported:icon-font" || owners.some((o) => o !== el && o.contains(el))) lines = [];
      if (lines.length) node.lines = lines;
      const name = redact((el.getAttribute("aria-label") || lines.map((l) => l.t).join(" ") ||
        el.getAttribute("placeholder") || el.getAttribute("title") || el.getAttribute("alt") || el.id || "").trim());
      if (name) node.name = name.slice(0, 80);
      const ph = el.getAttribute("placeholder");
      if (ph) node.ph = redact(ph);
      const pad = ["top", "right", "bottom", "left"].map((side) => px(layout["padding-" + side]));
      if (pad.some(Boolean)) node.pad = pad;
      const mar = ["top", "right", "bottom", "left"].map((side) => px(layout["margin-" + side]));
      if (mar.some(Boolean)) node.mar = mar;
      if (px(layout.gap)) node.gap = px(layout.gap);
      const bg = color(p["background-color"], op);
      if (bg) node.bg = bg;
      const computed = getComputedStyle(el);
      node.fg = color(computed.color, op);
      const bw = ["Top", "Right", "Bottom", "Left"].map((side) =>
        computed["border" + side + "Style"] === "none" || !color(computed["border" + side + "Color"], op)
          ? 0 : px(computed["border" + side + "Width"]));
      if (bw.some(Boolean)) {
        const side = ["Top", "Right", "Bottom", "Left"][bw.findIndex(Boolean)];
        node.bd = { w: bw, c: color(computed["border" + side + "Color"], op) };
      }
      const radius = ["top-left", "top-right", "bottom-right", "bottom-left"].map((corner) => {
        const raw = p["border-" + corner + "-radius"].split(" ")[0];
        const value = raw.endsWith("%") ? (parseFloat(raw) / 100) * node.r[2] : parseFloat(raw);
        return Math.round(Math.min(value || 0, node.r[2] / 2, node.r[3] / 2));
      });
      if (radius.some(Boolean)) node.rad = radius;
      const shadow = shadowOf(p["box-shadow"], op);
      if (shadow) node.sh = shadow;
      const image = p["background-image"];
      if (image !== "none") {
        const grad = gradientOf(image, op);
        if (grad) node.grad = grad.g;
        if (!grad) unresolved.push({ id, kind: "background-image", why: "image or non-linear gradient", r: node.r });
        else if (grad.stops > 2) unresolved.push({ id, kind: "gradient", why: grad.stops + " stops drawn as 2", r: node.r });
      }
      node.font = { s: Math.round(parseFloat(t["font-size"]) * 10), w: Number(t["font-weight"]) || 400,
        f: t["font-family"].replace(/["']/g, "").slice(0, 120) };
      if (t["text-align"] === "center") node.center = 1;
      if (measured.disabled) node.dis = 1;
      if (kind === "checkbox" && el.checked) node.on = 1;
      if (kind.startsWith("unsupported:")) {
        unresolved.push({ id, kind: kind.slice(12), why: "no rule", r: node.r });
      }
      nodes.push(node);
      state.elements.set(id, el);
      state.opacity.set(id, op);
    });

    let pageBg = "";
    for (const el of [document.body, document.documentElement]) {
      pageBg = pageBg || color(getComputedStyle(el).backgroundColor);
    }
    state.doc = {
      schema: "tigr-anything/ui@1",
      source: "web",
      viewport: { w: innerWidth, h: innerHeight, dpr: Math.round(devicePixelRatio * 100), theme },
      bg: pageBg || (theme === "dark" ? "#121212" : "#ffffff"),
      nodes,
      unresolved,
    };
    state.base = new Map(nodes.map((n) => [n.id, look(state.elements.get(n.id), state.opacity.get(n.id))]));
    // Ids whose hover / focus look the caller should force and read back.
    return nodes.filter((n) => ["button", "link", "input", "password", "checkbox"].includes(n.k) && !n.dis)
      .map((n) => n.id).join(",");
  };

  globalThis.__tuiState = (id, name) => {
    const node = state.doc.nodes.find((n) => n.id === id);
    const now = look(state.elements.get(id), state.opacity.get(id));
    const base = state.base.get(id);
    const changed = {};
    for (const key of Object.keys(now)) {
      if (now[key] === base[key]) continue;
      if (key === "sh") { const s = shadowOf(now.sh, state.opacity.get(id)); if (s) changed.sh = s; }
      else if (now[key]) changed[key] = now[key];
    }
    if (Object.keys(changed).length) node[name] = changed;
  };

  globalThis.__tuiResult = () => {
    for (const el of state.elements.values()) el.removeAttribute("data-tui");
    // ASCII only, so the reader never pays for multi-byte text.
    return JSON.stringify(state.doc).replace(/[\u0080-\uffff]/g,
      (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));
  };
})();

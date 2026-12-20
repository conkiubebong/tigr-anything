/* Load in DevTools or evaluate in a local browser fixture. No network requests. */
globalThis.captureDaoMaiUIWidgets = ({ widgets, tokens = [], state = "default" }) => {
  const styleGroups = {
    layout: [
      "display", "position", "top", "right", "bottom", "left", "box-sizing", "z-index",
      "width", "height", "min-width", "max-width", "min-height", "max-height",
      "padding-top", "padding-right", "padding-bottom", "padding-left",
      "margin-top", "margin-right", "margin-bottom", "margin-left",
      "gap", "column-gap", "row-gap", "align-items", "align-self", "justify-content",
      "flex-direction", "flex-wrap", "flex-basis", "flex-grow", "flex-shrink",
      "grid-template-columns", "grid-template-rows", "grid-column", "grid-row",
      "overflow-x", "overflow-y", "overflow-clip-margin", "contain", "visibility",
    ],
    paint: [
      "background-color", "background-image", "color", "opacity", "box-shadow",
      "border-top-left-radius", "border-top-right-radius", "border-bottom-right-radius",
      "border-bottom-left-radius", "border-top", "border-right", "border-bottom",
      "border-left", "outline", "outline-offset", "fill", "stroke", "stroke-width",
      "clip-path", "pointer-events", "filter",
    ],
    text: [
      "font-family", "font-size", "font-weight", "font-style", "font-feature-settings",
      "line-height", "letter-spacing", "text-align", "white-space", "overflow-wrap",
      "word-break", "text-overflow",
    ],
    motion: [
      "transform", "transform-origin", "translate", "scale", "rotate",
      "transition-property", "transition-duration", "transition-delay",
      "transition-timing-function", "animation-name", "animation-duration",
      "animation-delay", "animation-timing-function", "animation-fill-mode",
      "animation-iteration-count", "animation-direction", "animation-play-state",
    ],
  };

  const pick = (style, properties) => Object.fromEntries(
    properties.map((property) => [property, style.getPropertyValue(property).trim()]),
  );
  const boxFromRect = ({ x, y, width, height }) => ({ x, y, width, height });
  const rect = (element) => boxFromRect(element.getBoundingClientRect());
  const insets = (box, frame) => frame && ({
    top: box.y - frame.y,
    right: frame.x + frame.width - box.x - box.width,
    bottom: frame.y + frame.height - box.y - box.height,
    left: box.x - frame.x,
  });
  const overflowAncestors = (element) => {
    const result = [];
    let ancestor = element.parentElement;
    let depth = 1;
    while (ancestor) {
      const { overflowX, overflowY } = getComputedStyle(ancestor);
      if (overflowX !== "visible" || overflowY !== "visible") {
        result.push({
          depth, tag: ancestor.localName, x: overflowX, y: overflowY,
          rect: rect(ancestor), scrollX: ancestor.scrollLeft, scrollY: ancestor.scrollTop,
        });
      }
      ancestor = ancestor.parentElement;
      depth += 1;
    }
    return result;
  };
  const sampleHit = (element, box) => {
    const left = Math.max(0, box.x);
    const top = Math.max(0, box.y);
    const right = Math.min(innerWidth, box.x + box.width);
    const bottom = Math.min(innerHeight, box.y + box.height);
    if (right <= left || bottom <= top) return [];
    return [
      ["center", 0.5, 0.5], ["left", 0.1, 0.5], ["right", 0.9, 0.5],
      ["top", 0.5, 0.1], ["bottom", 0.5, 0.9],
    ].map(([point, fx, fy]) => {
      const x = left + (right - left) * fx;
      const y = top + (bottom - top) * fy;
      const target = document.elementFromPoint(x, y);
      return { point, x, y, inside: element.contains(target), targetTag: target?.localName ?? null };
    });
  };
  const measureText = (element, elementRect) => {
    const range = document.createRange();
    const runs = [];
    for (const node of element.childNodes) {
      if (node.nodeType !== Node.TEXT_NODE || !node.data.trim()) continue;
      range.selectNodeContents(node);
      runs.push([...range.getClientRects()].map((rect) => {
        const viewportRect = boxFromRect(rect);
        return { viewportRect, elementInsets: insets(viewportRect, elementRect) };
      }));
    }
    return runs;
  };
  const inspect = (element, { anchor: anchorSelector, hitTest, textRects }) => {
    const style = getComputedStyle(element);
    const parent = element.parentElement;
    const viewportRect = rect(element);
    const parentRect = parent ? rect(parent) : null;
    const anchor = anchorSelector && element.closest(anchorSelector);
    const anchorRect = anchor ? rect(anchor) : null;
    const pseudo = Object.fromEntries(["::before", "::after"].map((name) => {
      const computed = getComputedStyle(element, name);
      const generated = !["normal", "none"].includes(computed.content);
      return [name, generated ? pick(computed, [
        "display", "position", "top", "right", "bottom", "left", "width", "height",
        "font-family", "font-size", "color", "background-color", "border-radius",
        "opacity", "box-shadow", "transform", "transform-origin", "transition",
      ]) : null];
    }));
    const animations = element.getAnimations().map(({ effect, playState, currentTime, playbackRate }) => ({
      timing: effect?.getTiming(),
      progress: effect?.getComputedTiming().progress,
      pseudoElement: effect?.pseudoElement ?? null,
      currentTime,
      playState,
      playbackRate,
      frames: effect?.getKeyframes().map((frame) => Object.fromEntries(
        Object.entries(frame).filter(([key]) => [
          "offset", "computedOffset", "easing", "composite", "opacity", "transform",
          "translate", "scale", "rotate", "color", "backgroundColor", "boxShadow",
          "width", "height", "maxHeight", "clipPath", "borderRadius", "filter",
          "borderColor", "outlineColor", "outlineOffset", "letterSpacing", "gap",
          "top", "right", "bottom", "left", "strokeDashoffset", "strokeDasharray",
        ].includes(key)),
      )),
    }));
    return {
      tag: element.localName,
      role: element.getAttribute("role"),
      aria: Object.fromEntries(
        ["expanded", "pressed", "selected", "checked", "busy", "hidden"]
          .filter((name) => element.hasAttribute(`aria-${name}`))
          .map((name) => [name, element.getAttribute(`aria-${name}`)]),
      ),
      disabled: element.matches(":disabled, [aria-disabled=true]"),
      focused: element === document.activeElement,
      visible: element.getClientRects().length > 0 && style.visibility === "visible",
      viewportRect,
      parentRect,
      parentOffset: parentRect && { x: viewportRect.x - parentRect.x, y: viewportRect.y - parentRect.y },
      parentInsets: insets(viewportRect, parentRect),
      anchorRect,
      anchorInsets: insets(viewportRect, anchorRect),
      ...(hitTest ? { hitSamples: sampleHit(element, viewportRect) } : {}),
      ...(textRects ? { textRects: measureText(element, viewportRect) } : {}),
      overflowAncestors: overflowAncestors(element),
      scroll: {
        x: element.scrollLeft, y: element.scrollTop,
        width: element.scrollWidth, height: element.scrollHeight,
        clientWidth: element.clientWidth, clientHeight: element.clientHeight,
      },
      styles: Object.fromEntries(Object.entries(styleGroups).map(
        ([group, properties]) => [group, pick(style, properties)],
      )),
      tokens: pick(style, tokens),
      pseudo,
      animations,
    };
  };

  return {
    state,
    viewport: { width: innerWidth, height: innerHeight, dpr: devicePixelRatio },
    reducedMotion: matchMedia("(prefers-reduced-motion: reduce)").matches,
    fonts: document.fonts.status,
    widgets: Object.fromEntries(Object.entries(widgets).map(([name, widget]) => {
      const options = typeof widget === "string" ? { selector: widget } : widget;
      const matches = [...document.querySelectorAll(options.selector)];
      return [name, {
        selector: options.selector, anchor: options.anchor, count: matches.length,
        elements: matches.map((element) => inspect(element, options)),
      }];
    })),
  };
};

// Sample one CSS/Web Animations effect after a real trigger in a browser fixture.
globalThis.sampleDaoMaiUIMotion = async ({
  selector, animationIndex, sampleMs, capture,
}) => {
  if (!Array.isArray(sampleMs) || !sampleMs.length ||
      sampleMs.some((ms) => !Number.isFinite(ms) || ms < 0)) {
    throw new Error("sampleMs must contain finite, nonnegative times");
  }
  const elements = document.querySelectorAll(selector);
  if (elements.length !== 1) throw new Error("Expected exactly one animation target");
  const animations = elements[0].getAnimations();
  if (animationIndex === undefined && animations.length !== 1) {
    throw new Error("Inspect target animations and select an explicit animationIndex");
  }
  const animation = animations[animationIndex ?? 0];
  const timing = animation?.effect?.getTiming();
  if (!timing || typeof animation.currentTime !== "number" ||
      !["running", "paused"].includes(animation.playState)) {
    throw new Error("Expected an active time-based animation after the trigger");
  }
  const originalTime = animation.currentTime;
  const wasRunning = animation.playState === "running";
  try {
    animation.pause();
    await animation.ready;
    return sampleMs.map((elapsedMs) => {
      animation.currentTime = Math.max(0, timing.delay) + elapsedMs;
      return {
        elapsedMs,
        currentTime: animation.currentTime,
        progress: animation.effect.getComputedTiming().progress,
        capture: globalThis.captureDaoMaiUIWidgets(capture),
      };
    });
  } finally {
    animation.currentTime = originalTime;
    if (wasRunning) animation.play();
  }
};

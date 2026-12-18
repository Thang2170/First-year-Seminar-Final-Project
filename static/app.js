/* NTHU Info Hub: theme switch and the interactive topic map. No dependencies. */
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");

  /* ---------- theme: light (default) / dark / system ---------- */
  var root = document.documentElement;
  var sys = window.matchMedia("(prefers-color-scheme: dark)");
  function applyTheme(pref) {
    var dark = pref === "dark" || (pref === "system" && sys.matches);
    root.dataset.theme = dark ? "dark" : "light";
    root.dataset.themePref = pref;
  }
  sys.addEventListener("change", function () { applyTheme(root.dataset.themePref || "light"); });
  document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
    var order = ["light", "dark", "system"];
    function label() {
      var pref = root.dataset.themePref || "light";
      btn.setAttribute("aria-label", btn.dataset["label" + pref[0].toUpperCase() + pref.slice(1)]);
      btn.dataset.state = pref;
    }
    label();
    btn.addEventListener("click", function () {
      var next = order[(order.indexOf(root.dataset.themePref || "light") + 1) % order.length];
      try { localStorage.setItem("theme", next); } catch (e) { /* private mode: still switch for this page */ }
      root.classList.add("theme-swap");
      applyTheme(next);
      label();
      setTimeout(function () { root.classList.remove("theme-swap"); }, 350);
    });
  });

  /* ---------- interactive topic map ---------- */
  var svg = document.querySelector("svg.graph");
  if (!svg) return;
  var nodes = {}, list = [], edges = [];
  svg.querySelectorAll("a[data-id]").forEach(function (a) {
    var g = a.querySelector("g.node"), c = g.querySelector("circle");
    var n = { id: a.dataset.id, a: a, g: g, bx: +g.dataset.x, by: +g.dataset.y, r: +c.getAttribute("r"),
              seed: g.classList.contains("seed"), x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0,
              s: 1, vs: 0, ts: 1, nb: [] };
    n.x = n.bx; n.y = n.by; n.tx = n.bx; n.ty = n.by;
    nodes[n.id] = n; list.push(n);
  });
  svg.querySelectorAll("line.edge").forEach(function (l) {
    var a = nodes[l.dataset.a], b = nodes[l.dataset.b];
    if (!a || !b) return;
    edges.push({ el: l, a: a, b: b });
    a.nb.push(b); b.nb.push(a);
  });

  var active = null, drag = null, raf = 0;
  function settle() {
    list.forEach(function (n) {
      n.tx = n.bx; n.ty = n.by; n.ts = 1;
      if (!active) return;
      if (n === active) { n.ts = n.seed ? 1.25 : 1.7; return; }
      var dx = n.bx - active.bx, dy = (n.by - active.by) * 1.6, d = Math.hypot(dx, dy) || 1;
      var reach = active.r * (active.seed ? 1.25 : 1.7) + n.r + 140;
      if (d < reach) {
        var push = Math.min(80, (reach - d) * 0.55);
        n.tx = n.bx + (dx / d) * push;
        n.ty = n.by + (dy / d) * push / 1.6;
      }
    });
    if (drag) { drag.n.tx = drag.x; drag.n.ty = drag.y; }
    kick();
  }
  function draw() {
    list.forEach(function (n) {
      n.g.setAttribute("transform", "translate(" + n.x.toFixed(1) + "," + n.y.toFixed(1) + ") scale(" + n.s.toFixed(3) + ")");
    });
    edges.forEach(function (e) {
      e.el.setAttribute("x1", e.a.x.toFixed(1)); e.el.setAttribute("y1", e.a.y.toFixed(1));
      e.el.setAttribute("x2", e.b.x.toFixed(1)); e.el.setAttribute("y2", e.b.y.toFixed(1));
    });
  }
  function step() {
    var moving = false;
    list.forEach(function (n) {
      if (reduce.matches) { n.x = n.tx; n.y = n.ty; n.s = n.ts; return; }
      // underdamped spring: a small overshoot reads as "bumping" the neighbour aside
      n.vx = (n.vx + (n.tx - n.x) * 0.14) * 0.74;
      n.vy = (n.vy + (n.ty - n.y) * 0.14) * 0.74;
      n.vs = (n.vs + (n.ts - n.s) * 0.18) * 0.68;
      n.x += n.vx; n.y += n.vy; n.s += n.vs;
      if (Math.abs(n.vx) + Math.abs(n.vy) + Math.abs(n.vs) * 40 > 0.02 ||
          Math.abs(n.tx - n.x) + Math.abs(n.ty - n.y) > 0.05) moving = true;
    });
    draw();
    raf = moving ? requestAnimationFrame(step) : 0;
  }
  function kick() { if (!raf) raf = requestAnimationFrame(step); }

  function focusNode(n, raise) {
    active = n;
    svg.classList.toggle("focusing", !!n);
    list.forEach(function (m) {
      m.a.classList.toggle("lit", !!n && (m === n || n.nb.indexOf(m) >= 0));
      m.a.classList.toggle("hot", m === n);
    });
    edges.forEach(function (e) { e.el.classList.toggle("lit", !!n && (e.a === n || e.b === n)); });
    // Paint the grown balloon above the others by moving the balloons after it in front of it.
    // Never move the hovered link itself: the browser drops a click on an element that moved.
    if (n && raise) {
      var after = [];
      for (var s = n.a.nextElementSibling; s; s = s.nextElementSibling) after.push(s);
      if (after.length) n.a.before.apply(n.a, after);
    }
    settle();
  }

  function toSvg(ev) {
    var p = svg.createSVGPoint(); p.x = ev.clientX; p.y = ev.clientY;
    return p.matrixTransform(svg.getScreenCTM().inverse());
  }
  list.forEach(function (n) {
    n.a.addEventListener("pointerenter", function () { if (!drag) focusNode(n, true); });
    n.a.addEventListener("pointerleave", function () { if (!drag && active === n) focusNode(null); });
    n.a.addEventListener("focus", function () { focusNode(n); });
    n.a.addEventListener("blur", function () { if (active === n) focusNode(null); });
    n.a.addEventListener("pointerdown", function (ev) {
      if (ev.button !== 0 || ev.pointerType === "touch") return;
      var p = toSvg(ev);
      drag = { n: n, x: n.x, y: n.y, dx: p.x - n.x, dy: p.y - n.y, sx: ev.clientX, sy: ev.clientY, moved: false };
    });
    n.a.addEventListener("pointermove", function (ev) {
      if (!drag || drag.n !== n) return;
      if (!drag.moved && Math.hypot(ev.clientX - drag.sx, ev.clientY - drag.sy) > 5) {
        drag.moved = true;
        // capture only once a real drag starts: capturing on pointerdown makes Chrome drop the click
        n.a.setPointerCapture(ev.pointerId);
      }
      if (!drag.moved) return;
      var p = toSvg(ev);
      drag.x = p.x - drag.dx; drag.y = p.y - drag.dy;
      svg.classList.add("dragging");
      settle();
    });
    function release() {
      if (!drag || drag.n !== n) return;
      var moved = drag.moved;
      drag = null;
      svg.classList.remove("dragging");
      settle(); // spring home
      if (moved) n.a.addEventListener("click", function stop(e) { e.preventDefault(); }, { once: true, capture: true });
    }
    n.a.addEventListener("pointerup", release);
    n.a.addEventListener("pointercancel", release);
  });
  svg.addEventListener("pointerleave", function () { if (!drag) focusNode(null); });
})();

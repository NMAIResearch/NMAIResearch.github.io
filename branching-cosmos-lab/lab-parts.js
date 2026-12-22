"use strict";

/* ----------------------------------------------------------------------------
   THE FAMILY TREE. Reads the solved model from the page (labState) and changes
   nothing in it.
   Nothing here moves after Pause, or with reduced motion set, until the visitor acts.
   ---------------------------------------------------------------------------- */
(function () {
  const $ = id => document.getElementById(id);
  const media = q => Boolean(window.matchMedia && window.matchMedia(q).matches);
  const PHONE = media("(max-width: 720px)"), CALM = "(prefers-reduced-motion: reduce)", followers = [];
  let STILL = media(CALM);
  const INK = "#9aa7bf", BACK = "#050811";
  const put = (id, text) => { const e = $(id); if (e.textContent !== text) e.textContent = text; };
  const clamp01 = v => Math.max(0, Math.min(1, v));
  const ease = v => { v = clamp01(v); return v * v * (3 - 2 * v); };
  const mix = (a, b, f) => a.map((v, i) => Math.round(v + (b[i] - v) * f));
  const rgb = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
  const randomFrom = seed => { let st = seed >>> 0; return () => { st = (st + 0x6D2B79F5) >>> 0; let t = st; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };

  // Fluid canvases keep their CSS height and follow the page width. Drawing is in CSS pixels.
  function open2d(cv) {
    const W = cv.clientWidth, H = Number(cv.dataset.h || (cv.dataset.h = cv.getAttribute("height")));
    if (!W) return null;
    const r = Math.min(2, window.devicePixelRatio || 1), w = Math.round(W * r), h = Math.round(H * r);
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; cv.style.height = H + "px"; }
    const g = cv.getContext("2d");
    g.setTransform(r, 0, 0, r, 0, 0); g.globalAlpha = 1; g.setLineDash([]);
    g.fillStyle = BACK; g.fillRect(0, 0, W, H);
    return { g, W, H };
  }

  // One animation loop. A part runs only while it is on screen and has something to play.
  const parts = [];
  let looping = false, lastMs = 0;
  function animate(el, part, inView = 0.4) {
    part.seen = typeof IntersectionObserver !== "function";
    if (!part.seen) new IntersectionObserver(es => { for (const e of es) part.seen = e.isIntersecting; wake(); }, { threshold: inView }).observe(el);
    parts.push(part);
  }
  function wake() { if (!looping) { looping = true; lastMs = 0; requestAnimationFrame(loop); } }
  function loop(ms) {
    const dt = lastMs ? Math.min(0.1, (ms - lastMs) / 1000) : 0;
    lastMs = ms;
    let busy = false;
    if (!document.hidden) for (const p of parts) if (p.seen && p.playing()) { busy = true; p.tick(dt); }
    looping = busy;
    if (busy) requestAnimationFrame(loop);
  }
  document.addEventListener("visibilitychange", wake);

  /* ---------------- Family tree, sampled from the model ---------------- */

  // The number of children, for any mean: a sum of independent Poisson draws of mean 30 at most.
  function poisson(mean, rnd) {
    let k = 0;
    for (let left = mean; left > 0; left -= 30) { const stop = Math.exp(-Math.min(left, 30)); let p = rnd(); while (p > stop) { k++; p *= rnd(); } }
    return k;
  }

  function makeTree(ids, getModel) {
    const cv = $(ids.canvas), ROW = PHONE ? 14 : 40, GENS = PHONE ? 4 : 6;
    let rows = [], shown = 0, going = !STILL, paused = false, seed = 20261221, picked = null, model = null, stale = true;
    const held = () => STILL || paused;   // paused is the visitor's own choice and outlasts a change of preference

    function build() {
      model = getModel(); stale = false;
      if (!model) return;
      const { T, nbh } = model, M = nbh.length, rnd = randomFrom(seed);
      const pick = (A, n, j) => { let u = rnd(); for (let i = 0; i < n; i++) { u -= A[i * n + j]; if (u <= 0) return i; } return n - 1; };
      const node = (cell, parent) => ({ cell, parent, fert: nbh[cell], x: 0, y: 0, kids: 0 });
      const first = model.start === "random" ? Math.floor(rnd() * M) : peakCentroidIndex(nbh);
      rows = [[node(first, null)]];
      for (let g = 0; g < GENS; g++) {
        // Every universe draws its true number of children. Only the kept ones become dots.
        const row = rows[g]; let all = 0;
        for (const u of row) { u.kids = poisson(u.fert, rnd); all += u.kids; }
        if (!all) break;
        const next = [], keep = Math.min(all, ROW);
        for (let i = 0, p = 0, passed = 0; i < keep; i++) {
          const child = all <= ROW ? i : Math.floor((i + 0.5) * all / ROW);
          while (child >= passed + row[p].kids) passed += row[p++].kids;
          next.push(node(pick(T, M, row[p].cell), row[p]));
        }
        rows.push(next);
      }
      picked = rows[0][0];
      going = !held(); shown = held() ? rows.length : 0.6;
      put(ids.note, "Each dot is a universe; brighter dots expect more children, dark dots have none.");
    }

    function describe() {
      const u = picked; if (!u || !model) return;
      const g = rows.findIndex(r => r.includes(u));
      const few = u.fert > 0 && u.fert.toFixed(2) === "0.00";
      put(ids.info, `Generation ${g}, dot ${rows[g].indexOf(u) + 1} of ${rows[g].length}: `
        + (few ? "expects fewer than 0.01 black holes" : u.fert > 0 ? `expects ${u.fert.toFixed(2)} black holes` : "makes no black holes, so it has no children")
        + `, at ${model.label(u.cell)}.`);
      const whole = shown >= rows.length;
      put(ids.play, STILL ? "Show whole tree" : whole ? "Replay tree" : going ? "Pause tree" : "Play tree");
      $(ids.play).hidden = STILL && whole;
    }

    function draw() {
      if (stale) build();
      const c = open2d(cv); if (!c || !model) return;
      const { g, W, H } = c, bottom = 20, r = Math.max(2.6, Math.min(6.5, W / ROW / 3.2));
      rows.forEach((row, k) => row.forEach((u, i) => {
        u.x = 30 + (W - 44) * (i + 0.5) / row.length;
        u.y = rows.length === 1 ? H / 2 : 18 + (H - 18 - bottom) * k / (rows.length - 1);
      }));
      g.font = "11px system-ui"; g.textAlign = "left"; g.fillStyle = INK;
      rows.forEach((row, k) => { g.globalAlpha = ease(shown - k); g.fillText(String(k), 6, row[0].y + 4); });
      rows.forEach((row, k) => {
        const a = ease(shown - k); if (!a) return;
        g.lineWidth = 1; g.strokeStyle = "#4f86ad";
        for (const u of row) if (u.parent) {
          const my = (u.y + u.parent.y) / 2;
          g.globalAlpha = 0.42 * a; g.beginPath(); g.moveTo(u.parent.x, u.parent.y + r); g.bezierCurveTo(u.parent.x, my, u.x, my, u.x, u.y - r); g.stroke();
        }
      });
      rows.forEach((row, k) => {
        const a = ease(shown - k); if (!a) return;
        for (const u of row) {
          g.globalAlpha = a;
          const f = Math.sqrt(clamp01(u.fert / model.top));
          g.fillStyle = u.fert > 0 ? rgb(mix([44, 58, 86], [236, 188, 108], f)) : "#0b101c";
          g.strokeStyle = u.fert > 0 ? rgb(mix([80, 104, 146], [240, 205, 140], f)) : "#33405e";
          g.lineWidth = 1.1; g.beginPath(); g.arc(u.x, u.y, r, 0, 2 * Math.PI); g.fill(); g.stroke();
          if (u === picked) { g.strokeStyle = "#dfe6f2"; g.beginPath(); g.arc(u.x, u.y, r + 3.2, 0, 2 * Math.PI); g.stroke(); }
        }
      });
      g.globalAlpha = 1;
    }
    const redraw = () => { draw(); describe(); };
    $(ids.play).onclick = () => {
      if (STILL) shown = rows.length;
      else { if (shown >= rows.length) { shown = 0.6; going = true; picked = rows[0][0]; } else going = !going; paused = !going; }
      redraw(); wake();
    };
    const another = () => { seed = (seed + 7919) >>> 0; stale = true; paused = false; redraw(); wake(); };
    cv.addEventListener("click", e => {
      if (stale) draw();   // choose from the tree that belongs to the present settings
      const b = cv.getBoundingClientRect(); let best = 20;
      rows.forEach((row, k) => { if (shown > k) for (const u of row) { const d = Math.hypot(u.x - (e.clientX - b.left), u.y - (e.clientY - b.top)); if (d < best) { best = d; picked = u; } } });
      redraw();
    });
    // Arrow keys: left and right within a generation, up and down between generations.
    cv.addEventListener("keydown", e => {
      const dx = { ArrowLeft: -1, ArrowRight: 1 }[e.key] || 0, dy = { ArrowUp: -1, ArrowDown: 1 }[e.key] || 0;
      if (!dx && !dy) return;
      e.preventDefault(); if (stale) draw(); if (!picked) return;
      const k = rows.findIndex(r => r.includes(picked));
      if (dx) picked = rows[k][Math.max(0, Math.min(rows[k].length - 1, rows[k].indexOf(picked) + dx))];
      else if (rows[k + dy] && shown > k + dy) picked = rows[k + dy].reduce((a, b) => Math.abs(b.x - picked.x) < Math.abs(a.x - picked.x) ? b : a);
      redraw();
    });
    animate(cv, {
      playing: () => Boolean(getModel()) && (stale || (going && shown < rows.length)),
      tick(dt) {
        const fresh = stale;
        if (!fresh) shown = Math.min(rows.length, shown + dt / 2.2);
        draw(); if (fresh || shown >= rows.length) describe();
      },
    });
    followers.push(() => {
      if (STILL) going = false;
      else if (!paused && shown < rows.length) going = true;
      describe();
    });
    // A new model replaces the old tree and its description at once, on screen or not.
    return { refresh() { stale = true; if (getModel()) redraw(); wake(); }, another, redraw, rows: () => rows, shown: () => shown };
  }

  const LOG = "log\u2081\u2080";
  function cellLabel(i) {
    if (labState.zArr) return `${LOG}(\u039B/\u039B\u2080) = ${labState.zArr[i].toFixed(1)}`;
    const adams = labState.landscape === "L1_adams_2d", h = adams ? 10 : 1, c = gridCoords1D(GRID2D, -h, h), d = adams ? 1 : 2;
    const x = c[i % GRID2D].toFixed(d), y = c[Math.floor(i / GRID2D)].toFixed(d);
    return adams ? `${LOG}(\u03B1/\u03B1\u2080) = ${x}, ${LOG}(G/G\u2080) = ${y}` : `\u03B8 = (${x}, ${y})`;
  }
  const baseModel = () => labState.T && { T: labState.T, nbh: labState.nbh, top: labState.nMax, label: cellLabel, start: $("tree-start").value };
  const tree = makeTree({ canvas: "c-tree", play: "tree-play", info: "tree-info", note: "tree-note" }, baseModel);
  $("tree-new").onclick = () => tree.another();
  $("tree-start").onchange = () => tree.refresh();

  document.addEventListener("lab:solved", () => tree.refresh());
  let resizing = 0;
  window.addEventListener("resize", () => { clearTimeout(resizing); resizing = setTimeout(tree.redraw, 120); });

  if (window.matchMedia) {
    const calm = window.matchMedia(CALM);
    if (calm.addEventListener) calm.addEventListener("change", () => { STILL = calm.matches; for (const f of followers) f(); wake(); });
  }

  window.__LAB_PARTS__ = { tree, poisson, randomFrom };
  wake();   // where nothing reports what is on screen, this starts the first pictures
})();

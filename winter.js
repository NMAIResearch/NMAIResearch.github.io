// A Christmas hat on the site's name, and slow snow behind the opening of each page, until 1 January 2027.
// portfolio-theme.js loads this file and stops loading it on that day; then the file, that line and the two
// privacy lines on "nmai-snow" can go. The snow falls behind the text and keeps one even brightness. It stands
// still for visitors who ask their system for less motion, rests in a hidden tab, and goes with one button.
(() => {
  "use strict";
  const root = document.documentElement, KEY = "nmai-snow", END = new Date(2027, 0, 1);     // midnight where the visitor is
  const words = root.lang === "hu" ? { off: "Hó ki", on: "Hó be" } : { off: "Snow off", on: "Snow on" };
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  let off = false;
  try { off = sessionStorage.getItem(KEY) === "off"; } catch { /* without storage the snow starts on every page */ }

  const style = document.createElement("style");
  style.textContent = `
    .winter-hat { position: absolute; left: -13px; top: -19px; width: 36px; height: auto; transform: rotate(-19deg); pointer-events: none; }
    .winter-snow { position: absolute; left: 0; top: 0; width: 100%; height: min(100vh, 60rem); z-index: -1; overflow: hidden; pointer-events: none;
      -webkit-mask-image: linear-gradient(#000 55%, transparent); mask-image: linear-gradient(#000 55%, transparent); transition: opacity .8s linear; }
    .winter-snow.is-off { opacity: 0; }
    .winter-snow canvas { display: block; width: 100%; height: 100%; }
    .winter-switch { position: fixed; right: 14px; bottom: 14px; z-index: 5; min-width: 44px; min-height: 36px; padding: 6px 12px; border-radius: 18px;
      border: 1px solid #8ba0b8; background: #ffffffe6; color: #25384d; font: 400 .82rem/1.3 system-ui, -apple-system, "Segoe UI", sans-serif; cursor: pointer; }
    :root[data-theme="dark"] .winter-switch { background: #18212ce6; color: #dbe5ef; border-color: #5a6d83; }
    .winter-switch:focus-visible { outline: 3px solid #5f9bd8; outline-offset: 3px; }
    .winter-switch[hidden] { display: none; }
    @media print { .winter-hat, .winter-snow, .winter-switch { display: none !important; } }
    @media (forced-colors: active) { .winter-hat, .winter-snow { display: none; } }`;

  function hat() {
    const home = document.querySelector(".site-header .brand")?.parentElement;
    if (!home) return;
    if (getComputedStyle(home).position === "static") home.style.position = "relative";
    home.insertAdjacentHTML("beforeend", `<svg class="winter-hat" viewBox="0 0 64 54" aria-hidden="true" focusable="false">
      <path d="M9 40C12 21 26 6 42 7c10 .6 16 8 15 19-4-6-9-7-13-4 4 5 6 11 6 18Z" fill="#c4353f"/>
      <path d="M44 22c4 5 6 11 6 18h-9c1-7 0-13-3-18 2-1 4-1 6 0Z" fill="#a22a34"/>
      <rect x="4" y="36" width="51" height="13" rx="6.5" fill="#fbfaf6" stroke="#b4c2d1" stroke-width="1.4"/>
      <circle cx="57" cy="29" r="6.4" fill="#fbfaf6" stroke="#b4c2d1" stroke-width="1.4"/></svg>`);
  }

  function snow() {
    const sky = document.createElement("div"), canvas = document.createElement("canvas"), pen = canvas.getContext("2d");
    if (!pen || !window.IntersectionObserver || !window.ResizeObserver || !still.addEventListener) return;     // then only the hat
    sky.className = "winter-snow" + (off ? " is-off" : ""); sky.setAttribute("aria-hidden", "true"); sky.append(canvas);
    const lines = document.querySelector("body > .survey-field");
    if (lines) lines.after(sky); else document.body.prepend(sky);

    const button = document.createElement("button");
    button.type = "button"; button.className = "winter-switch"; button.textContent = off ? words.on : words.off; button.hidden = true;
    document.body.append(button);

    let width = 0, height = 0, flakes = [], frame = 0, last = 0, seen = false, over = false;
    const make = (anywhere) => {
      const size = Math.random();
      return { x: Math.random() * width, y: anywhere ? Math.random() * height : -6, r: 2 + 3.2 * size, fall: 13 + 19 * size,
        sway: 6 + 14 * Math.random(), pace: .35 + .35 * Math.random(), turn: Math.random() * 6.283, light: .5 + .4 * size };
    };
    function measure() {
      const box = sky.getBoundingClientRect(), sharp = Math.min(window.devicePixelRatio || 1, 2);
      if (!box.width || !box.height) return;
      const before = width;
      width = box.width; height = box.height;
      canvas.width = Math.round(width * sharp); canvas.height = Math.round(height * sharp); pen.setTransform(sharp, 0, 0, sharp, 0, 0);
      const many = Math.round(Math.min(110, Math.max(24, width * height / 13000)));
      if (before) for (const f of flakes) f.x *= width / before;
      while (flakes.length < many) flakes.push(make(true));
      flakes.length = many;
      draw();
    }
    const soft = (ink) => {                    // one flake with a soft edge, drawn once for each theme
      const one = document.createElement("canvas"), p = one.getContext("2d"), glow = p.createRadialGradient(16, 16, 2, 16, 16, 16);
      one.width = one.height = 32;
      glow.addColorStop(0, `rgba(${ink},1)`); glow.addColorStop(.45, `rgba(${ink},.85)`); glow.addColorStop(1, `rgba(${ink},0)`);
      p.fillStyle = glow; p.fillRect(0, 0, 32, 32);
      return one;
    };
    const white = soft("255,255,255"), blue = soft("112,146,186");
    function draw() {
      const flake = root.dataset.theme === "dark" ? white : blue;
      pen.clearRect(0, 0, width, height);
      for (const f of flakes) {
        pen.globalAlpha = f.light;
        pen.drawImage(flake, f.x + f.sway * Math.sin(f.turn) - f.r, f.y - f.r, 2 * f.r, 2 * f.r);
      }
    }
    function step(now) {
      frame = 0;
      const time = Math.min(.05, (now - last) / 1000); last = now;
      for (let i = 0; i < flakes.length; i++) {
        const f = flakes[i];
        f.y += f.fall * time; f.turn += f.pace * time;
        if (f.y > height + 6) flakes[i] = make(false);
      }
      draw(); go();
    }
    function go() {
      if (!frame && !off && seen && !over && !document.hidden && !still.matches) frame = requestAnimationFrame(step);
    }
    function rest() { if (frame) cancelAnimationFrame(frame); frame = 0; }
    function wake() {
      if (over) return;
      rest();
      if (new Date() >= END) { over = true; sky.remove(); button.remove(); document.querySelector(".winter-hat")?.remove(); return; }
      last = performance.now(); draw(); go();
    }

    button.addEventListener("click", () => {
      off = !off;
      button.textContent = off ? words.on : words.off;
      sky.classList.toggle("is-off", off);
      try { if (off) sessionStorage.setItem(KEY, "off"); else sessionStorage.removeItem(KEY); } catch { /* it still holds for this page */ }
      wake();
    });
    new IntersectionObserver((entries) => { seen = entries[entries.length - 1].isIntersecting; button.hidden = !seen; wake(); }).observe(sky);
    new ResizeObserver(measure).observe(sky);
    new MutationObserver(draw).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    document.addEventListener("visibilitychange", wake);
    still.addEventListener("change", wake);
    window.addEventListener("pageshow", wake);
    setTimeout(wake, Math.min(END - Date.now() + 1000, 2147483647));     // a page left open over New Year
    measure(); wake();
  }

  function start() { document.head.append(style); hat(); snow(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();

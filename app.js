// Rough sticker boxes (input for the cutout script) in source pixels of map.png (1130 x 1392): [x, y, w, h]
const W = 1130, H = 1392;
const STICKERS = [
  ["Wheeler House", [299, 3, 189, 137], "Mike's basement. Party HQ and home of countless D&D campaigns."],
  ["Lover's Lake", [75, 280, 286, 133], "Quiet water on the edge of town with more secrets than swans."],
  ["Hawkins High School", [762, 166, 260, 159], "Home of the Tigers, and of the Hellfire Club."],
  ["Lake Jordan", [641, 296, 143, 137], "Where Max learned the hard way what lies beneath."],
  ["Hawkins Police Station", [934, 342, 176, 143], "Chief Hopper's office. Coffee and contemplation."],
  ["Starcourt Mall", [39, 514, 218, 130], "Neon, arcades and a secret lab under the food court."],
  ["Melvald's General Store", [413, 518, 150, 114], "Joyce's workplace and the best place to buy Christmas lights."],
  ["Hawkins Memorial Hospital", [586, 521, 172, 111], "Where Hawkins patches up after every monster season."],
  ["Scoops Ahoy", [775, 527, 247, 130], "Ahoy! Steve and Robin's ice cream ship, with a Russian code inside."],
  ["Hawk Theater", [33, 693, 189, 153], "Double features and a back door into trouble."],
  ["Brimborn Steel Works", [589, 729, 238, 124], "Abandoned mill. The Mind Flayer's favourite hiding spot."],
  ["Hawkins Fun Fair", [876, 671, 238, 169], "Ferris wheel, funnel cake and Fourth of July chaos."],
  ["Roane Hill Cemetery", [101, 859, 299, 150], "Rest in peace, unless the Upside Down says otherwise."],
  ["Creel House", [404, 908, 225, 133], "The grandfather clock is still ticking. Don't listen."],
  ["Hawkins Water & Sewer Authority", [680, 911, 111, 173], "Something is growing in the pipes."],
  ["Hawkins National Laboratory", [810, 869, 257, 179], "Department of Energy, officially. Something else entirely, unofficially."],
  ["Hopper's Cabin", [81, 1074, 257, 221], "Secret cabin in the woods. Rule one: keep the curtains closed."],
  ["Mayfield Trailer", [801, 1136, 264, 160], "Max's home in Forest Hills trailer park."],
];

// Shaped cutouts generated from the boxes above
const map = document.getElementById("map");
const status = document.getElementById("status");
const pct = (n, d) => (n / d * 100) + "%";

const tip = document.createElement("div");
tip.className = "tip";
tip.setAttribute("aria-hidden", "true");
map.appendChild(tip);

let active = null;
const coarse = matchMedia("(pointer: coarse)");

function show(spot, s) {
  if (active && active !== spot) active.classList.remove("is-active");
  active = spot;
  spot.classList.add("is-active");
  tip.replaceChildren();
  const t = document.createElement("strong"); t.textContent = s.name;
  const b = document.createElement("span"); b.textContent = s.blurb;
  tip.append(t, b);
  const [x, y, w, h] = s.box;
  const below = y < H * 0.18;
  tip.style.left = pct(Math.min(Math.max(x + w / 2, 140), W - 140), W);
  tip.style.top = below ? pct(y + h * 1.12 + 16, H) : "";
  tip.style.bottom = below ? "" : pct(H - y + h * 0.1 + 12, H);
  tip.classList.add("show");
}
function hide(spot) {
  spot.classList.remove("is-active", "is-pressed");
  if (active === spot) { active = null; tip.classList.remove("show"); }
}

const el = (cls, css) => {
  const d = document.createElement("span");
  d.className = cls;
  if (css) d.style.cssText = css;
  return d;
};

const rnd = (a, b) => a + Math.random() * (b - a);

// Light file for phones / 1x screens, full file for high-DPI screens.
function setSticker(img, s, lazy) {
  const full = `stickers/${s.slug}.webp`;
  if (s.sm) {
    img.srcset = `stickers/sm/${s.slug}.webp ${s.sm}w, ${full} ${s.w}w`;
    img.sizes = `${(s.box[2] / W * 100).toFixed(2)}vw`;
  }
  img.src = full;
  img.decoding = "async";
  if (lazy) img.loading = "lazy";
}

// Pause every animation inside things that are off screen.
const idle = new IntersectionObserver(entries => {
  for (const e of entries) e.target.classList.toggle("idle", !e.isIntersecting);
}, { rootMargin: "120px 0px" });

// Build looping effect layers for one sticker. Anchors are working map px.
// masked: clipped to sticker, normal blend. lit: clipped, additive light. free: may leave the sticker.
function buildFx(s, effects, L) {
  const [bx, by, bw, bh] = s.box;
  const X = v => pct(v - bx, bw), Y = v => pct(v - by, bh);
  const rect = ([x0, y0, x1, y1]) => `left:${X(x0)};top:${Y(y0)};width:${pct(x1 - x0, bw)};height:${pct(y1 - y0, bh)}`;
  const circ = ([x, y], r) => `left:${X(x - r)};top:${Y(y - r)};width:${pct(2 * r, bw)};height:${pct(2 * r, bh)}`;
  // a window onto the sticker image itself, so pixels line up exactly
  const clone = (r, cls, css = "") => {
    const [x0, y0, x1, y1] = r, w = x1 - x0, h = y1 - y0;
    const box = el(cls, rect(r) + css);
    const img = document.createElement("img");
    setSticker(img, s, true);
    img.alt = "";
    img.className = "clone";
    img.style.cssText = `left:${pct(bx - x0, w)};top:${pct(by - y0, h)};width:${pct(bw, w)};height:${pct(bh, h)}`;
    box.append(img);
    return box;
  };
  for (const e of effects) {
    const c = e.color ? `;--c:${e.color}` : "";
    const sp = e.speed ? `;animation-duration:${e.speed}s` : "";
    const glowLayer = e.lit ? L.lit : L.masked;
    switch (e.type) {
      case "ripples": {
        const w = el("fx fx-ripples", rect(e.rect));
        w.append(el("ripple"), el("ripple ripple-b"));
        L.masked.append(w); break;
      }
      case "glow": glowLayer.append(el("fx fx-glow", circ(e.pt, e.r) + c + sp)); break;
      case "creel": glowLayer.append(el("fx fx-glow fx-creel", circ(e.pt, e.r) + `;animation-delay:${e.delay || 0}s` + sp)); break;
      case "tv": glowLayer.append(el("fx fx-glow fx-tv", circ(e.pt, e.r))); break;
      case "neon": L.masked.append(el("fx fx-neon", rect(e.rect) + c)); break;
      case "flag": L.masked.append(el("fx fx-flag", circ(e.pt, e.r))); break;
      case "siren":
        glowLayer.append(el("fx fx-glow fx-siren", circ(e.pt, e.r)));
        glowLayer.append(el("fx fx-glow fx-siren fx-siren-b", circ(e.pt, e.r)));
        break;
      case "sweep": L.lit.append(el("fx fx-flag fx-sweep", rect(e.rect))); break;
      case "buzz":
        L.lit.append(el("fx fx-halo", rect(e.rect) + c + `;animation-delay:${e.delay || 0}s`));
        L.free.append(clone(e.rect, "fx fx-buzz", c + `;--d:${e.delay || 0}s`));
        break;
      case "chase": L.masked.append(el("fx fx-chase", rect(e.rect))); break;
      case "fog": {
        const f = el("fx fx-fog", rect(e.rect));
        f.append(el("puff"), el("puff puff-b"));
        L.masked.append(f); break;
      }
      case "sparkle": {
        const box = el("fx fx-sparkle", rect(e.rect));
        for (let i = 0; i < (e.n || 14); i++) {
          box.append(el("p", `left:${rnd(0, 100).toFixed(1)}%;top:${rnd(0, 100).toFixed(1)}%;` +
            `animation-duration:${rnd(1.6, 3.4).toFixed(2)}s;animation-delay:${rnd(-3.4, 0).toFixed(2)}s`));
        }
        L.lit.append(box); break;
      }
      case "leaves": {
        const box = el("fx fx-leaves", rect(e.rect));
        for (let i = 0; i < (e.n || 8); i++) {
          box.append(el("leaf", `left:${rnd(0, 95).toFixed(1)}%;--h:${Math.round(rnd(18, 42))};` +
            `--dx:${rnd(-8, 8).toFixed(1)}cqw;--rot:${Math.round(rnd(-540, 540))}deg;` +
            `animation-duration:${rnd(6, 10).toFixed(2)}s;animation-delay:${rnd(-10, 0).toFixed(2)}s`));
        }
        L.masked.append(box); break;
      }
      case "fireworks":
        e.pts.forEach((p, k) => {
          const hue = Math.round(rnd(0, 360));
          const fw = el("fx fx-firework", `left:${X(p[0])};top:${Y(p[1])};--h:${hue}`);
          for (let i = 0; i < 12; i++) fw.append(el("spark", `--rot:${i * 30}deg;animation-delay:${(-k * 1.3).toFixed(1)}s`));
          L.free.append(fw);
        });
        break;
      case "lights": {
        let pos;
        if (e.line) {                     // bulbs along a slanted edge
          const [x0, y0, x1, y1] = e.line, len = Math.hypot(x1 - x0, y1 - y0);
          const ang = Math.atan2(y1 - y0, x1 - x0) * 180 / Math.PI;
          pos = `left:${X(x0)};top:${Y(y0)};width:${pct(len, bw)};height:${pct(3, bh)};transform-origin:0 50%;transform:translateY(-50%) rotate(${ang.toFixed(2)}deg)`;
        } else pos = rect(e.rect);
        const l = el("fx fx-lights" + (e.warm ? " warm" : ""), pos);
        const n = e.n || 12;
        for (let i = 0; i < n; i++) l.append(el("bulb", `--i:${i}`));
        L.free.append(l); break;
      }
      case "wheel": {
        const w = el("fx fx-wheel", circ(e.pt, e.r));
        w.append(el("ring"), el("ring ring-b"));
        L.free.append(w); break;
      }
      case "beacon": L.free.append(el("fx fx-beacon", circ(e.pt, e.r))); break;
      case "smoke":
        e.pts.forEach(([x, y], k) => {
          const sm = el("fx fx-smoke", `left:${X(x)};top:${Y(y)};--k:${k}`);
          sm.append(el("puff"), el("puff"), el("puff"));
          L.free.append(sm);
        });
        break;
    }
  }
}

// Footprints that walk along the map's dotted trails.
// Each trail gets its own small SVG so a fading footprint only repaints that patch.
function buildTrails(trails) {
  const NS = "http://www.w3.org/2000/svg";
  const meas = document.createElementNS(NS, "svg");
  meas.setAttribute("style", "position:absolute;width:0;height:0;overflow:hidden");
  document.body.append(meas);
  const base = map.querySelector(".map-base");
  for (const pts of trails) {
    let d = `M${pts[0][0]} ${pts[0][1]}`;   // Catmull-Rom through the points
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
      d += ` C${p1[0] + (p2[0] - p0[0]) / 6} ${p1[1] + (p2[1] - p0[1]) / 6} ${p2[0] - (p3[0] - p1[0]) / 6} ${p2[1] - (p3[1] - p1[1]) / 6} ${p2[0]} ${p2[1]}`;
    }
    const path = document.createElementNS(NS, "path");
    path.setAttribute("d", d);
    meas.append(path);
    const len = path.getTotalLength(), step = 6.5, n = Math.floor(len / step);
    const dur = (n * 0.32 + 3).toFixed(2);
    const steps = [];
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let i = 0; i <= n; i++) {
      const l = i * step, p = path.getPointAtLength(l), q = path.getPointAtLength(Math.min(l + 0.5, len));
      steps.push([p.x, p.y, Math.atan2(q.y - p.y, q.x - p.x) * 180 / Math.PI]);
      x0 = Math.min(x0, p.x); y0 = Math.min(y0, p.y); x1 = Math.max(x1, p.x); y1 = Math.max(y1, p.y);
    }
    path.remove();
    const P = 6; x0 -= P; y0 -= P; x1 += P; y1 += P;
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "trail");
    svg.setAttribute("viewBox", `${x0} ${y0} ${x1 - x0} ${y1 - y0}`);
    svg.setAttribute("aria-hidden", "true");
    svg.style.cssText = `left:${pct(x0, W)};top:${pct(y0, H)};width:${pct(x1 - x0, W)};height:${pct(y1 - y0, H)}`;
    svg.innerHTML = steps.map(([x, y, ang], i) =>
      `<g class="step" transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${ang.toFixed(1)}) translate(0 ${i % 2 ? 1.7 : -1.7})" ` +
      `style="animation-duration:${dur}s;animation-delay:${(i * 0.32).toFixed(2)}s">` +
      `<ellipse cx="0.6" cy="0" rx="1.9" ry="1.05"/><ellipse cx="-2.3" cy="0" rx="0.9" ry="0.8"/></g>`).join("");
    base.after(svg);
    idle.observe(svg);
  }
  meas.remove();
}

Promise.all([
  fetch("stickers.json").then(r => r.json()),
  fetch("fx.json").then(r => r.json()),
]).then(([list, fx]) => {
  buildTrails(fx._trails || []);
  list.forEach((s, idx) => {
    const [x, y, w, h] = s.box;
    const spot = document.createElement("div");
    spot.className = "spot";
    spot.style.cssText = `--l:${pct(x, W)};--t:${pct(y, H)};--w:${pct(w, W)};--h:${pct(h, H)}`;

    const fig = el("fig");
    const bob = el("bob", `--dur:${(4.2 + (idx % 5) * 0.45).toFixed(2)}s;--delay:${(-idx * 0.73).toFixed(2)}s`);

    const art = document.createElement("img");
    art.className = "art";
    setSticker(art, s, y > 320);
    art.alt = "";
    art.width = w * 2; art.height = h * 2;

    // masks only need the alpha channel, so the light file is enough
    const m = `--m:url("stickers/${s.sm ? "sm/" : ""}${s.slug}.webp")`;
    const L = { masked: el("fx-mask", m), lit: el("fx-mask fx-lit", m), free: el("fx-free") };
    buildFx(s, fx[s.name] || [], L);
    bob.append(art, L.masked, L.lit, L.free);
    fig.append(bob);

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "hit";
    btn.setAttribute("aria-label", `${s.name}. ${s.blurb}`);
    btn.style.setProperty("--clip", `polygon(${s.poly.map(([a, b]) => `${a}% ${b}%`).join(",")})`);

    // hover only for real mice; touch uses tap (click) below
    btn.addEventListener("pointerenter", e => { if (e.pointerType === "mouse") show(spot, s); });
    btn.addEventListener("pointerleave", e => { if (e.pointerType === "mouse") hide(spot); });
    btn.addEventListener("pointerdown", () => spot.classList.add("is-pressed"));
    btn.addEventListener("pointerup", () => spot.classList.remove("is-pressed"));
    btn.addEventListener("focus", () => show(spot, s));
    btn.addEventListener("blur", () => { if (!coarse.matches) hide(spot); });
    btn.addEventListener("click", () => {
      if (s.slug === "hawkins-national-laboratory") { hide(spot); openLab(); return; }
      show(spot, s);
      status.textContent = `${s.name}: ${s.blurb}`;
    });

    spot.append(fig, btn);
    map.appendChild(spot);
    idle.observe(spot);
  });
});

// tap anywhere outside a sticker closes the open one (touch screens)
document.addEventListener("pointerdown", e => {
  if (active && !e.target.closest(".hit")) hide(active);
});

document.addEventListener("keydown", e => {
  if (e.key === "Escape" && active) { const a = active; document.activeElement?.blur(); hide(a); }
});

// Smooth, eased scrolling (Lenis)
if (window.Lenis) {
  const lenis = window.lenis = new Lenis({ lerp: 0.075, smoothWheel: true, wheelMultiplier: 0.9, touchMultiplier: 1.4 });
  const raf = t => { lenis.raf(t); requestAnimationFrame(raf); };
  requestAnimationFrame(raf);
}

// Lab popup: floor plan + appearances, one season at a time (no scrolling)
const labDlg = document.getElementById("lab");
let labData = null;
function labSeason(n) {
  const s = labData.seasons.find(x => x.season === n);
  document.querySelectorAll(".lab-tabs button").forEach(b => {
    const on = +b.dataset.s === n;
    b.setAttribute("aria-selected", on);
    b.tabIndex = on ? 0 : -1;
  });
  const ol = document.getElementById("lab-eps");
  ol.replaceChildren();
  ol.classList.remove("swap"); void ol.offsetWidth; ol.classList.add("swap");
  if (!s.episodes.length) {
    const li = document.createElement("li");
    li.className = "lab-empty";
    li.textContent = `Season ${n} lab scenes are not verified yet.`;
    ol.append(li);
    return;
  }
  s.episodes.forEach((e, i) => {
    const li = document.createElement("li");
    li.style.setProperty("--i", i);
    const ep = document.createElement("span");
    ep.className = "lab-epn";
    ep.textContent = `E${e.ep}`;
    const body = document.createElement("div");
    const t = document.createElement("p");
    t.className = "lab-ept";
    t.textContent = e.title;
    if (e.time || e.flashback) {
      const tag = document.createElement("span");
      tag.className = "lab-tag";
      tag.textContent = [e.time, e.flashback && "Flashback"].filter(Boolean).join(" · ");
      t.append(tag);
    }
    const d = document.createElement("p");
    d.className = "lab-epd";
    d.textContent = e.event;
    body.append(t, d);
    li.append(ep, body);
    ol.append(li);
  });
}
async function openLab() {
  if (!labData) {
    labData = await fetch("lab.json").then(r => r.json());
    const total = labData.seasons.reduce((n, s) => n + s.episodes.length, 0);
    document.getElementById("lab-note").textContent = labData.note;
    labDlg.style.setProperty("--pct", (total / labData.totalEpisodes * 100).toFixed(1));
    labDlg.dataset.total = total;
    const tabs = document.getElementById("lab-tabs");
    for (const s of labData.seasons) {
      const b = document.createElement("button");
      b.type = "button";
      b.role = "tab";
      b.dataset.s = s.season;
      b.innerHTML = `<span>S${s.season}</span><small>${s.episodes.length || "?"}</small>`;
      b.setAttribute("aria-label", `Season ${s.season}, ${s.episodes.length || "unverified"} episodes`);
      b.addEventListener("click", () => labSeason(s.season));
      tabs.append(b);
    }
    tabs.addEventListener("keydown", e => {
      if (!["ArrowLeft", "ArrowRight"].includes(e.key)) return;
      const btns = [...tabs.children], i = btns.indexOf(document.activeElement);
      const n = btns[(i + (e.key === "ArrowRight" ? 1 : btns.length - 1)) % btns.length];
      n.focus(); n.click();
    });
    labSeason(1);
  }
  window.lenis?.stop();
  labDlg.showModal();
  // count-up for the meter
  const num = document.getElementById("lab-num"), end = +labDlg.dataset.total, t0 = performance.now();
  labDlg.classList.remove("go"); void labDlg.offsetWidth; labDlg.classList.add("go");
  const tick = t => { const k = Math.min(1, (t - t0) / 900); num.textContent = Math.round(end * (1 - (1 - k) ** 3)); if (k < 1) requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
}
labDlg.addEventListener("close", () => window.lenis?.start());
labDlg.querySelector(".lab-close").addEventListener("click", () => labDlg.close());
labDlg.addEventListener("click", e => { if (e.target === labDlg) labDlg.close(); });

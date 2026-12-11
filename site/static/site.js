// RSA Lean. Explore view, as-at dates, search, theme. No dependencies.
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = d => new Date(d + "T00:00:00Z").toLocaleDateString("en-ZA", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  const DAY = 86400000;
  const iso = t => new Date(t).toISOString().slice(0, 10);

  // ---- theme
  const tb = $(".theme");
  if (tb) tb.addEventListener("click", () => {
    const root = document.documentElement;
    const dark = getComputedStyle(root).getPropertyValue("color-scheme").trim() === "dark";
    root.dataset.theme = dark ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch (e) {}
    window.dispatchEvent(new Event("themechange"));
  });

  // ---- as at, on a provision page
  const prov = $(".prov[data-asat]");
  if (prov) {
    const info = JSON.parse(prov.dataset.asat);
    const box = $(".asat"), input = $("input", box), out = $("output", box);
    const cur = $('[data-version="current"]', prov), before = $('[data-version="before"]', prov);
    box.hidden = false;
    const today = iso(Date.now());
    input.value = today;
    const ORDA = ["", "First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth", "Eleventh",
                  "Twelfth", "Thirteenth", "Fourteenth", "Fifteenth", "Sixteenth", "Seventeenth", "Eighteenth"];
    const blocks = [...prov.querySelectorAll(".version[data-from]")];
    const showV = () => {
      // every version is rebuilt word for word: show the one in force on the day
      const d = input.value || today;
      let k = -1;
      info.versions.forEach((v, i) => { if (v.d <= d) k = i; });
      blocks.forEach((b, i) => { b.hidden = i !== Math.max(0, k); b.classList.toggle("dim", k < 0); });
      if (k < 0) out.textContent = info.inserted ? `Not yet in the Constitution on that day: the ${ORDA[info.versions[0].n]} Amendment inserted it on ${fmt(info.versions[0].d)}.`
                                                 : "The Constitution took effect on 4 February 1997. Before that, the interim Constitution (Act 200 of 1993) applied.";
      else {
        const v = info.versions[k], nxt = info.versions[k + 1];
        out.dataset.lead = blocks[k] && blocks[k].querySelector(".vnote") && !blocks[k].querySelector("p:not(.vnote)") ? "Repealed" : "";
        out.textContent = (out.dataset.lead ? "Repealed by then"
          : info.inserted && k === 0 ? `The words as the ${ORDA[v.n]} Amendment inserted them`
          : v.n ? `The words in force on that day, as amended by the ${ORDA[v.n]} Amendment` : "The words in force on that day, as the section took effect in 1997")
          + (/^Repealed/.test(out.dataset.lead || "") ? "." : nxt ? `, until the ${ORDA[nxt.n]} Amendment on ${fmt(nxt.d)}.` : ". This is today’s text.");
      }
    };
    if (info.versions) {
      input.addEventListener("input", showV);
      if (info.shown !== info.versions.length - 1) { input.value = info.versions[info.shown].d; }
      showV();
    }
    const show = () => {
      const d = input.value || today;
      const pending = info.history.filter(h => !h.date || h.date > d);
      cur.hidden = false; cur.classList.remove("dim"); if (before) before.hidden = true;
      if (d < info.commenced) {
        out.textContent = "The Constitution took effect on 4 February 1997. Before that, the interim Constitution (Act 200 of 1993) applied.";
        cur.classList.add("dim");
      } else if (!pending.length) {
        out.textContent = info.history.length ? "This is the text in force on that day." : "Never amended: this is the text on every day since 4 February 1997.";
      } else if (info.exactBefore && d < info.exactBefore.date &&
                 info.history.every(h => h.n === info.exactBefore.n || (h.date && h.date <= d))) {
        cur.hidden = true; before.hidden = false;
        out.textContent = "The words in force on that day, before the Eighteenth Amendment. Replayed exactly.";
      } else {
        cur.classList.add("dim");
        out.innerHTML = "Not yet in force on that day: " +
          pending.map(h => `<a href="/amendments/#a${h.n}">${esc(h.title)}</a> (${h.date ? fmt(h.date) : "date unknown"})`).join("; ") +
          ". The earlier words are not rebuilt yet, so today's text is shown faded.";
      }
    };
    if (!info.versions) { input.addEventListener("input", show); show(); }
  }

  // ---- search
  const res = $("#results");
  if (res) {
    const q = new URLSearchParams(location.search).get("q") || "";
    $(".bigsearch input").value = q;
    const status = $("#search-status");
    if (q.trim()) {
      status.textContent = "Searching…";
      fetch("/search.json").then(r => r.json()).then(idx => {
        const terms = q.toLowerCase().replace(/[“”"]/g, "").split(/\s+/).filter(Boolean);
        const m = q.trim().match(/^(?:s|sec|section)?\.?\s*(\d{1,3}[a-z]?)$/i);
        const hits = [];
        for (const it of idx) {
          const hay = (it.t + " " + it.h + " " + it.x).toLowerCase();
          let score = 0, all = true;
          if (m && it.id.toLowerCase() === "s" + m[1].toLowerCase()) score += 1000;
          for (const t of terms) {
            const n = hay.split(t).length - 1;
            if (!n) { all = false; break; }
            score += n + (it.h.toLowerCase().includes(t) ? 25 : 0);
          }
          if (all || score >= 1000) hits.push([score, it]);
        }
        hits.sort((a, b) => b[0] - a[0]);
        status.textContent = `${hits.length} ${hits.length === 1 ? "provision matches" : "provisions match"} “${q}”.`;
        res.innerHTML = hits.slice(0, 60).map(([, it]) => {
          const low = it.x.toLowerCase(); const i = Math.max(0, low.indexOf(terms[0] || ""));
          let snip = esc(it.x.slice(Math.max(0, i - 90), i + 200));
          for (const t of terms) snip = snip.replace(new RegExp(t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"), x => `<mark>${x}</mark>`);
          return `<li><a href="${it.u}">${esc(it.t)}. ${esc(it.h)}</a><p>…${snip}…</p></li>`;
        }).join("");
      });
    }
  }

  // ---- every section at a glance: two views, and a card on hover
  const atlas = $("#atlas");
  if (atlas) {
    const grid = $(".atlas-grid", atlas), card = $(".tcard", atlas);
    atlas.querySelectorAll(".tabs button").forEach(b => b.addEventListener("click", () => {
      atlas.querySelectorAll(".tabs button").forEach(x => x.classList.toggle("on", x === b));
      const v = b.dataset.view;
      grid.classList.toggle("v-hard-on", v === "hard"); grid.classList.toggle("v-last-on", v === "last");
      $(".v-hard", atlas).hidden = v !== "hard"; $(".v-last", atlas).hidden = v !== "last";
    }));
    grid.addEventListener("mouseover", ev => {
      const t = ev.target.closest(".tile"); if (!t) return;
      const f = +t.dataset.f;
      card.innerHTML = `<small>${esc(t.dataset.l)}</small><b>${esc(t.dataset.h)}</b>To change it: ${esc(t.dataset.req)}.
        <div class="m">${esc(t.dataset.when)}${f ? ` · ${f} finding${f > 1 ? "s" : ""}` : ""}</div>`;
      card.hidden = false;
      const a = atlas.getBoundingClientRect(), r = t.getBoundingClientRect();
      let x = r.left - a.left, y = r.bottom - a.top + 8;
      if (x + 300 > a.width) x = a.width - 300;
      card.style.left = Math.max(0, x) + "px"; card.style.top = y + "px";
    });
    grid.addEventListener("mouseleave", () => { card.hidden = true; });
  }

  // ---- explore: every word of the Constitution, coloured by who wrote it, with the findings woven in
  const cloth = $("#cloth");
  if (!cloth) return;
  const wrap = $(".cloth-wrap"), tip = $("#tip"), flist = $("#flist");
  const ticks = $("#ticks"), when = $("#when"), playBtn = $("#play");
  const dateEl = $("#date"), countEl = $("#count"), capEl = $("#caption"), pane = $("#pane-body"), paneBox = $("#pane");
  const touch = matchMedia("(hover: none)").matches;
  if (touch) pane.innerHTML = pane.innerHTML.replace("Hover over a line", "Tap a line");
  const hint = pane.innerHTML;
  const ERA = n => n === 0 ? 0 : n <= 5 ? 1 : n <= 11 ? 2 : n <= 16 ? 3 : n === 17 ? 4 : 5;
  const ORD = ["", "First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth", "Eleventh",
               "Twelfth", "Thirteenth", "Fourteenth", "Fifteenth", "Sixteenth", "Seventeenth", "Eighteenth"];
  let data, byId = {}, colors, rects = [], marks = [], chapRows = [], u = 1, g;
  let hover = null, open = null, ffocus = null, afocus = null, playing = false, raf = 0;
  // the amendment the picture is about: its words are drawn bright, everything else quiet
  let sel = null;
  const start = Date.parse("1997-02-04T00:00:00Z"), end = Date.parse(iso(Date.now()) + "T00:00:00Z");
  when.min = 0; when.max = Math.round((end - start) / DAY); when.value = when.max;
  const today = () => iso(start + when.value * DAY);

  const geom = () => {
    const m = cloth.clientWidth < 600;
    return { G: 0, R: m ? 22 : 64, lh: m ? 10 : 14, bar: m ? 7 : 10, gp: m ? 1.5 : 2.5, gs: m ? 4 : 8, rad: m ? 6 : 7, hh: m ? 18 : 22 };
  };
  const readColors = () => {
    const cs = getComputedStyle(document.documentElement);
    colors = [0, 1, 2, 3, 4, 5].map(i => cs.getPropertyValue("--e" + i).trim());
    for (const k of ["bg", "hair", "muted", "fg", "find", "bar", "hi"]) colors[k] = cs.getPropertyValue("--" + k).trim();
  };
  // who wrote a run of words, as at day d (null: the words were not in the text that day)
  function state(r, d) {
    if ((r.from && r.from > d) || (r.to && r.to <= d)) return null;
    if (!r.history) return { by: r.by, exact: r.exact, now: true };
    const evs = r.history.filter(h => h.date && h.date <= d && h.op !== "deleted" && h.op !== "repealed");
    if (!evs.length) return { by: 0, exact: true, now: r.by === 0 };
    const last = evs[evs.length - 1];
    return { by: last.n, exact: last.op !== "amended", now: last.n === r.by };
  }
  // an amended provision: the version in force on day d, and who wrote each of its words as at then
  const verAt = (p, d) => { let k = 0; p.vs.forEach((v, i) => { if (v.d <= d) k = i; }); return k; };
  function versionRuns(p, d) {
    if (d < p.vs[0].d) return [];
    const k = verAt(p, d), last = k === p.vs.length - 1;
    p._vq = p._vq || [];
    if (!p._vq[k]) {
      // paths from the labels, as the parser works them out: (2)(a)(i) is 2.a.i
      let stack = [], prevL = null;
      p._vq[k] = p.vs[k].q.map(([label, rr], i) => {
        for (const lab of (label.match(/\(([^)]+)\)/g) || []).map(x => x.slice(1, -1))) {
          const num = s => s.filter(y => /^\d/.test(y));
          if (/^\d/.test(lab)) { stack = [lab]; prevL = null; }
          else if (/^[ivxl]+$/.test(lab) && !("iv".includes(lab) && prevL && lab.charCodeAt(0) === prevL.charCodeAt(0) + 1)) stack = [...num(stack), ...(prevL ? [prevL] : []), lab];
          else { stack = [...num(stack), lab]; prevL = lab; }
        }
        return { label, i, k, vp: p, runs: rr.map(([w, by]) => ({ w, by })), path: label ? stack.join(".") : (last && p.paras[i] ? p.paras[i].path : "") };
      });
    }
    return p._vq[k].flatMap(q => (q.runs.length ? q.runs : [{ w: 1, by: 0 }]).map(r => [q, r, { by: r.by, exact: true, now: last }]));
  }
  // the words of a paragraph of a version (from history.json, loaded after the picture)
  function paraText(p, q) {
    if (!q.vp) return q.t || "";
    if (q.k === p.vs.length - 1 && p.paras[q.i] && p.paras[q.i].t && !(hist && hist[p.id] && hist[p.id].slip)) return p.paras[q.i].t;
    if (!hist || !hist[p.id]) return null;
    const line = hist[p.id].t[q.k].split("\n")[q.i] || "";
    return q.label && line.startsWith(q.label + " ") ? line.slice(q.label.length + 1) : line;
  }
  // the same words, each run an Act wrote marked in its colour
  function wordsHtml(text, runs) {
    const flat = runs.flatMap(r => Array(r.w).fill(r.by));
    let i = 0, cur = null, seg = [], out = [];
    for (const t of text.split(/\s+/).filter(Boolean)) {
      const by = /[\p{L}\p{N}_]/u.test(t) && i < flat.length ? flat[i++] : (cur ?? 0);
      if (by !== cur && seg.length) { out.push([cur, seg]); seg = []; }
      cur = by; seg.push(t);
    }
    if (seg.length) out.push([cur, seg]);
    return out.map(([by, ws]) => by ? `<mark class="w e${ERA(by)}" title="${esc(amend(by).title)}">${esc(ws.join(" "))}</mark>` : esc(ws.join(" "))).join(" ");
  }
  let hist = null;
  const provName = p => p.kind === "section" ? `Section ${p.num}` : p.kind === "schedule" ? `Schedule ${p.num}` : "Preamble";
  const short = p => p.kind === "section" ? `s ${p.num}` : p.kind === "schedule" ? `Sch ${p.num}` : "Preamble";
  const cite = (p, q) => {
    if (!q || !q.path) return short(p);
    const parts = q.path.split(".");
    return p.kind === "schedule" ? `Sch ${p.num} item ${parts[0]}${parts.slice(1).map(x => `(${x})`).join("")}`
                                 : `${short(p)}${parts.map(x => `(${x})`).join("")}`;
  };
  const amend = n => data.amendments.find(a => a.n === n);
  const actShort = n => `${ORD[n]} Amendment`;
  const year = d => d ? d.slice(0, 4) : "";

  function layout(d) {
    const W = cloth.clientWidth, { G, R, lh, gp, gs } = g, right = W - R;
    let x = G, y = 0, chap = -1, words = 0, nprov = 0;
    const out = [], chaps = [], first = {};
    const nl = () => { x = G; y += lh; };
    for (const p of data.provisions) {
      const runs = p.vs ? versionRuns(p, d) : p.paras.flatMap(q => q.runs.map(r => [q, r, state(r, d)]).filter(x => x[2]));
      if (!runs.length) continue;
      nprov++;
      if (p.chapter !== chap) {
        // each chapter starts on a new line, under its name
        if (chap !== -1) { if (x > G) nl(); y += 8; }
        chap = p.chapter;
        chaps.push({ y, label: p.kind === "schedule" ? "SCHEDULES" : p.chapter === 0 ? "PREAMBLE" : "CHAPTER " + p.chapter,
                     title: p.kind === "schedule" || p.chapter === 0 ? "" : p.chapterTitle });
        y += g.hh;
      } else if (x > G) x += gs;
      let lastQ = null;
      for (const [q, r, st] of runs) {
        if (q !== lastQ && lastQ && x > G) x += gp;
        lastQ = q;
        words += r.w;
        let L = Math.max(2, r.w * u);
        while (L > 0.01) {
          if (x >= right - 1) nl();
          const seg = Math.min(L, right - x);
          const k = { x, y, w: seg, p, q, r, s: st, d };
          if (!first[p.id]) first[p.id] = k;
          out.push(k);
          x += seg; L -= seg;
        }
      }
    }
    return { rects: out, chaps, first, height: y + lh, words, nprov };
  }

  function fit() {
    g = geom();
    const W = cloth.clientWidth, TW = W - g.G - g.R, H = W < 600 ? 560 : Math.max(640, Math.min(980, innerHeight - 200));
    let total = 0, paras = 0, provs = 0;
    for (const p of data.provisions) { provs++; for (const q of p.paras) { paras++; for (const r of q.runs) total += r.w; } }
    const lines = H / g.lh - 16 * (g.hh + 8) / g.lh;
    u = Math.max(0.25, (lines * TW - paras * g.gp - provs * g.gs) / total);
    // the canvas is as tall as the longest version of the text (2003 to 2009 had the floor-crossing schedules)
    const h = Math.max(layout(iso(end)).height, layout("2005-01-01").height);
    cloth.style.height = h + "px";
  }

  // which provisions are lit, and which are lit faintly
  function focusSets() {
    if (ffocus !== null) return { lit: new Set(data.findings[ffocus].provs), rel: new Set() };
    if (afocus !== null) return { lit: new Set(amend(afocus).targets), rel: new Set() };
    if (hover && !hover.q) return { lit: new Set([hover.p.id]), rel: new Set() };
    const f = open || hover;
    if (!f) return null;
    return { lit: new Set([f.p.id]), rel: open ? new Set([...(f.p.out || []), ...(f.p.in || [])]) : new Set() };
  }

  function draw() {
    const dpr = window.devicePixelRatio || 1, W = cloth.clientWidth, H = cloth.clientHeight;
    if (cloth.width !== Math.round(W * dpr) || cloth.height !== Math.round(H * dpr)) { cloth.width = Math.round(W * dpr); cloth.height = Math.round(H * dpr); }
    const ctx = cloth.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const d = today(), L = layout(d), { bar, G, R, rad } = g;
    rects = L.rects;
    const fs = focusSets();
    const findProv = new Set(data.findings.flatMap(f => f.provs));
    const lit = sel ?? 0;
    for (const k of rects) {
      // the highlighted amendment's words bright; the 1996 words grey; other amendments' words faintly in their colour
      const by = k.s.by;
      const c = by && by === lit ? colors.hi : by ? colors[ERA(by)] : colors.bar;
      const base = by && by === lit ? 1 : by ? 0.55 : 1;
      ctx.globalAlpha = base * (!fs ? 1 : fs.lit.has(k.p.id) ? 1 : fs.rel.has(k.p.id) ? 0.6 : 0.2);
      ctx.fillStyle = c;
      ctx.fillRect(k.x, k.y, k.w, bar);
    }
    ctx.globalAlpha = 1;
    // the paragraph under the pointer, or the one open in the pane
    const fq = (hover && hover.q) || (open && open.q);
    if (fq) {
      ctx.strokeStyle = colors.fg; ctx.lineWidth = 1.5;
      for (const k of rects) if (k.q === fq) ctx.strokeRect(k.x + .75, k.y - 1.25, k.w - 1.5, bar + 2.5);
    }
    // chapter names above their lines
    ctx.textBaseline = "top"; ctx.textAlign = "left";
    chapRows = L.chaps;
    for (const c of L.chaps) {
      ctx.font = `500 ${W < 600 ? 9 : 10}px Inter, sans-serif`; ctx.fillStyle = colors.muted;
      ctx.fillText(c.label, 0, c.y + 4);
      if (c.title) { const w = ctx.measureText(c.label).width; ctx.font = `${W < 600 ? 11 : 12}px Inter, sans-serif`; ctx.fillStyle = colors.fg; ctx.fillText(c.title, w + 8, c.y + 3); }
    }
    // findings in the right margin, level with the first line of each provision they are about
    marks = [];
    const used = {};
    data.findings.forEach((f, i) => {
      const k = f.provs.map(id => L.first[id]).filter(Boolean).sort((a, b) => a.y - b.y || a.x - b.x)[0];
      if (!k) return;
      // as many circles as fit in the margin on a line; the rest go to the next line down
      const per = Math.max(1, Math.floor((R - 4) / (rad * 2 + 2)));
      let y = k.y;
      while ((used[y] || 0) >= per) y += g.lh;
      const n = used[y] = (used[y] || 0) + 1;
      marks.push({ i, cx: W - R + rad + 4 + (n - 1) * (rad * 2 + 2), cy: y + bar / 2, k });
    });
    ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.font = `600 ${W < 600 ? 8 : 9}px Inter, sans-serif`;
    for (const m of marks) {
      const on = ffocus === m.i;
      ctx.beginPath(); ctx.arc(m.cx, m.cy, rad, 0, 7);
      ctx.fillStyle = on ? colors.find : colors.bg; ctx.fill();
      ctx.strokeStyle = colors.find; ctx.lineWidth = 1.2; ctx.stroke();
      ctx.fillStyle = on ? colors.bg : colors.find; ctx.fillText(String(m.i + 1), m.cx, m.cy + .5);
    }
    ctx.textAlign = "left";
    dateEl.textContent = fmt(d);
    countEl.textContent = `${L.nprov} provisions, about ${(Math.round(L.words / 100) * 100).toLocaleString("en-ZA")} words`;
    const last = lastBy(d);
    if (!pinnedSel) sel = last ? last.n : null;
    const sa = sel ? amend(sel) : null;
    capEl.textContent = sa ? `${ORD[sa.n]} Amendment, in force ${fmt(sa.date)}. ${sa.caption}`
                           : "The Constitution takes effect. Adopted by the Constitutional Assembly on 8 May 1996, and amended by it on 11 October 1996.";
    if (!open && !hover && ffocus === null && afocus === null && !pane.dataset.keep) idlePane(sa, d);
    for (const li of flist.children) li.classList.toggle("on", +li.dataset.f === ffocus);
  }
  let pinnedSel = false;
  const lastBy = d => data.amendments.filter(a => a.date && a.date <= d).sort((a, b) => a.date < b.date ? -1 : 1).pop();

  let tickX = [];
  function drawTicks() {
    const dpr = window.devicePixelRatio || 1, W = ticks.clientWidth, H = ticks.clientHeight;
    ticks.width = W * dpr; ticks.height = H * dpr;
    const ctx = ticks.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const xOf = t => (t - start) / (end - start) * W;
    const maxw = Math.max(...data.amendments.map(a => a.words || 1));
    ctx.font = "11px Inter, sans-serif";
    ctx.fillStyle = colors.muted;
    for (let y = 2000; y <= 2025; y += 5) {
      const x = xOf(Date.parse(y + "-01-01T00:00:00Z"));
      ctx.fillRect(x, H - 4, 1, 4);
      ctx.fillText(String(y), x + 3, H - 6);
    }
    tickX = [];
    for (const a of data.amendments) {
      if (!a.date) continue;
      const x = Math.round(xOf(Date.parse(a.date + "T00:00:00Z")));
      const h = 8 + 26 * Math.sqrt((a.words || 1) / maxw);
      const on = a.n === sel || a.n === afocus;
      ctx.fillStyle = on ? colors.hi : colors[ERA(a.n)];
      ctx.globalAlpha = on ? 1 : 0.55;
      ctx.fillRect(x - 1, H - 16 - h, on ? 4 : 3, h);
      tickX.push({ x, n: a.n, top: H - 16 - h });
    }
    ctx.globalAlpha = 1;
  }

  // ---- the pane
  function idlePane(a, d) {
    if (!a) {
      pane.innerHTML = `<p class="where">4 February 1997</p><h2>The Constitution as adopted</h2>
        <p class="fx">Every grey line is a paragraph, in the order of the Constitution. Press play, or pick an amendment on the
        timeline, to see the words each one wrote light up.</p>`;
      return;
    }
    const i = data.amendments.findIndex(x => x.n === a.n);
    const prev = data.amendments[i - 1], next = data.amendments[i + 1];
    const tg = (a.targets || []).map(provBtn).join("");
    pane.innerHTML = `<p class="where"><i class="sw e${ERA(a.n)}"></i>In force ${a.date ? fmt(a.date) : "date unknown"}</p>
      <h2>${esc(a.title)}</h2>
      <p class="fx">${esc(a.caption)}</p>
      <p class="act">${esc(a.longTitle)}</p>
      <p class="act">Its words are the bright lines in the picture${a.words ? `: about ${a.words.toLocaleString("en-ZA")} words` : ""}.</p>
      ${tg ? `<section><h3>What it changed</h3><p class="pls">${tg}</p></section>` : ""}
      <p class="pnav">${prev ? `<button type="button" class="nav" data-a="${prev.n}">← ${esc(actShort(prev.n))}</button>` : "<span></span>"}
      ${next ? `<button type="button" class="nav" data-a="${next.n}">${esc(actShort(next.n))} →</button>` : "<span></span>"}</p>`;
  }
  function selectAmendment(n) {
    const a = amend(n); if (!a || !a.date) return;
    stop(); sel = n; pinnedSel = true; open = null; ffocus = null; afocus = null; delete pane.dataset.keep;
    when.value = Math.round((Date.parse(a.date + "T00:00:00Z") - start) / DAY);
    draw(); drawTicks();
  }

  function hoverPane(k) {
    const p = k.p, q = k.q, a = k.s.by ? amend(k.s.by) : null;
    const by = a ? `${k.s.exact ? "Written" : "Amended"} by the <a href="/amendments/#a${a.n}">${esc(a.title)}</a>, in force ${fmt(a.date)}.${k.s.exact ? "" : " Which words it changed is not yet separated out."}`
                 : "Written by the Constitutional Assembly, 1996.";
    const txt = paraText(p, q);
    const shown = txt == null ? "" : q.vp ? wordsHtml(txt.length > 700 ? txt.slice(0, 700) + " …" : txt, q.runs) : esc(txt.length > 600 ? txt.slice(0, 600) + "…" : txt);
    pane.innerHTML = `<p class="where">${esc(where(p))}</p>
      <h2>${esc(provName(p))}. ${esc(p.heading)}</h2>
      ${txt ? `<p class="words e${ERA(k.s.by)}">${q.label ? `<span class="lab">${esc(q.label)}</span> ` : ""}${shown}</p>` : txt == null ? `<p class="hint">Loading the words…</p>` : ""}
      ${q.vp && !k.s.now ? `<p class="by">The words in force on ${fmt(k.d)}, rebuilt from the 1996 text and the Acts.</p>` : ""}
      ${!q.vp && !k.s.now ? `<p class="by">These are today's words. On ${fmt(k.d)} this part read differently.</p>` : ""}
      ${q.gone ? `<p class="by">No longer in the text: ${esc(q.gone)}${k.r.to ? `, on ${fmt(k.r.to)}` : ""}.</p>` : ""}
      <p class="by">${by}</p>
      ${a ? `<p class="act">${esc(a.caption)}</p>` : ""}
      ${(p.f || []).map(i => `<p class="fnote"><span class="fn">${i + 1}</span>${esc(data.findings[i].t)}</p>`).join("")}
      <p class="hint">${touch ? "Tap" : "Click"} to open the whole section.</p>`;
  }
  const where = p => p.kind === "section" ? `Chapter ${p.chapter} · ${p.chapterTitle}` : p.kind === "schedule" ? "Schedules" : "";
  const provBtn = id => { const p = byId[id]; return p ? `<button type="button" class="pl" data-pid="${id}">${esc(short(p))}</button>` : ""; };

  function openPane(p, q) {
    const d = today();
    const vk = p.vs ? verAt(p, d) : -1;
    if (p.vs) versionRuns(p, d);
    const vparas = p.vs ? (p._vq[vk] || []).map(qq => {
      const txt = paraText(p, qq);
      const bys = qq.runs.map(r => r.by).filter(Boolean);
      const top = bys.length ? bys.reduce((a, b) => ((amend(b).date || "") > (amend(a).date || "") ? b : a)) : 0;
      const depth = Math.min(3, (qq.label.match(/\(/g) || []).length - 1 + (/^\(\d/.test(qq.label) ? 0 : 1));
      return `<p class="pp d${Math.max(0, depth)} e${ERA(top)}${top ? " by" : ""}${q && qq.i === q.i && q.vp ? " sel" : ""}">${qq.label ? `<span class="lab">${esc(qq.label)}</span>` : ""}${txt == null ? "…" : wordsHtml(txt, qq.runs)}</p>`;
    }).join("") : null;
    const paras = vparas !== null ? vparas : p.paras.map(qq => {
      const st = qq.runs.map(r => state(r, d)).find(Boolean);
      if (!st) return "";
      const depth = qq.path ? Math.min(3, qq.path.split(".").length - 1) : 0;
      const cls = `pp d${depth} e${ERA(st.by)}${st.by && !st.exact ? " part" : ""}${st.by ? " by" : ""}${qq === q ? " sel" : ""}${st.now ? "" : " old"}`;
      const body = qq.t ? esc(qq.t) : `<i>${esc(qq.gone ? "Text " + qq.gone : "")}</i>`;
      const who = st.by ? `<span class="pw">${st.exact ? "" : "amended by the "}${actShort(st.by)}, ${year(amend(st.by).date)}</span>` : "";
      return `<p class="${cls}" data-path="${esc(qq.path)}">${qq.label ? `<span class="lab">${esc(qq.label)}</span>` : ""}${body}${who}</p>`;
    }).join("");
    const words = p.vs ? (p._vq[vk] || []).reduce((s, qq) => s + qq.runs.reduce((t, r) => t + r.w, 0), 0)
                       : p.paras.reduce((s, qq) => s + qq.runs.reduce((t, r) => t + (state(r, d) ? r.w : 0), 0), 0);
    const anyOld = !p.vs && p.paras.some(qq => qq.runs.some(r => { const s = state(r, d); return s && !s.now; }));
    const H = hist && hist[p.id];
    const clip = (t, n = 220) => t.length <= n ? t : t.slice(0, n).replace(/\s\S*$/, "") + " …";
    const stepsHtml = H ? H.steps.map((st, i) => { const a = amend(st.n), live = a.date && a.date <= d;
      return `<li class="e${ERA(st.n)}${live ? "" : " later"}"><i></i><a href="/amendments/#a${st.n}">${actShort(st.n)}</a>, ${a.date ? fmt(a.date) : ""}<span>${esc(a.caption)}</span>
        <ul class="edits">${st.e.filter(([o, n]) => (o + n).trim()).slice(0, 6).map(([o, n]) => `<li>${o.trim() ? `<del>${esc(clip(o))}</del> ` : ""}${n.trim() ? `<ins>${esc(clip(n))}</ins>` : ""}</li>`).join("")}${st.e.length > 6 ? `<li>and ${st.e.length - 6} more</li>` : ""}</ul></li>`; }).join("") : "";
    const slipHtml = H && H.slip ? `<p class="by">${esc(H.slip.notes.join(" "))}</p>` : "";
    const fnd = (p.f || []).map(i => { const f = data.findings[i];
      return `<li><button type="button" class="fl" data-f="${i}"><span class="fn">${i + 1}</span>${esc(f.t)}</button></li>`; }).join("");
    const hist_ = (p.hist || []).map(h => { const a = amend(h.n);
      return `<li class="e${ERA(h.n)}"><i></i><a href="/amendments/#a${h.n}">${actShort(h.n)}</a>, ${a.date ? fmt(a.date) : "date unknown"}<span>${esc(a.caption)}</span></li>`; }).join("");
    pane.innerHTML = `<div class="phead"><p class="where">${esc(where(p))}</p><button type="button" class="x" aria-label="Close">×</button></div>
      <h2>${esc(provName(p))}. ${esc(p.heading)}</h2>
      <p class="where">As at ${fmt(d)} · ${words.toLocaleString("en-ZA")} words · <a href="${p.u}">Full page, with the Lean</a></p>
      ${anyOld ? `<p class="by">Faded paragraphs show today's words. On this date they read differently.</p>` : ""}
      ${p.vs ? `<p class="by">${vk === p.vs.length - 1 ? "Today’s words" : `The words in force on ${fmt(d)}`}, each Act’s words marked in its colour. Rebuilt from the 1996 text and the Acts, and checked in Lean.</p>` : ""}
      <div class="ptext">${paras}</div>
      ${slipHtml}
      ${fnd ? `<section><h3>Findings</h3><ul class="plain">${fnd}</ul></section>` : ""}
      <section><h3>${stepsHtml ? "Changes, Act by Act" : "Amendments"}</h3>${stepsHtml ? `<ul class="who changes">${stepsHtml}</ul>` : hist_ ? `<ul class="who">${hist_}</ul>` : "<p>Never amended since 4 February 1997.</p>"}</section>
      ${p.checks ? `<section><h3>Checked in Lean · ${p.checks}</h3><p class="sts">${p.st.map(n => `<a href="/checks/#${n}"><code>${esc(n)}</code></a>`).join(" ")}${p.checks > p.st.length ? " …" : ""}</p></section>` : ""}
      ${(p.out || []).length ? `<section><h3>Refers to</h3><p class="pls">${p.out.map(provBtn).join("")}</p></section>` : ""}
      ${(p.in || []).length ? `<section><h3>Referred to by</h3><p class="pls">${p.in.map(provBtn).join("")}</p></section>` : ""}`;
    const sel = $(".pp.sel", pane);
    paneBox.scrollTop = 0;
    if (sel) paneBox.scrollTop = Math.max(0, sel.offsetTop - 140);
    if (innerWidth <= 980) paneBox.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function findingPane(i) {
    const f = data.findings[i];
    pane.innerHTML = `<div class="phead"><p class="where">Finding ${i + 1} of ${data.findings.length}</p><button type="button" class="x" aria-label="Close">×</button></div>
      <h2>${esc(f.t)}</h2>
      <p class="fx">${esc(f.x)}</p>
      ${f.proofs.length ? `<section><h3>Proved in Lean</h3><p class="sts">${f.proofs.map(n => `<a href="/checks/#${n}"><code>${esc(n)}</code></a>`).join(" ")}</p></section>` : `<section><h3>Source</h3><p>From the primary sources. Lean does not prove this one.</p></section>`}
      <section><h3>In the text</h3><p class="pls">${f.provs.map(provBtn).join("")}</p><p><a href="${f.u}">See it in the text</a> · <a href="/findings/">All findings</a></p></section>`;
    paneBox.scrollTop = 0;
  }

  function amendPane(n) {
    const a = amend(n);
    pane.innerHTML = `<div class="phead"><p class="where">${a.date ? "In force " + fmt(a.date) : "Date unknown"}</p><button type="button" class="x" aria-label="Close">×</button></div>
      <h2>${esc(a.title)}</h2>
      <p class="quote e${ERA(n)}">${esc(a.longTitle)}</p>
      <p class="act">${esc(a.caption)} About ${(a.words || 0).toLocaleString("en-ZA")} words of new text.</p>
      <section><h3>What it changed</h3><p class="pls">${a.targets.map(provBtn).join("")}</p><p><a href="/amendments/#a${n}">The Act, its dates and sources</a></p></section>`;
    paneBox.scrollTop = 0;
  }

  // ---- interaction
  const tipAt = (html, cx, cy) => {
    const b = wrap.getBoundingClientRect();
    tip.innerHTML = html; tip.hidden = false;
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    let x = cx - b.left + 16, y = cy - b.top + 18;
    if (x + tw > b.width) x = cx - b.left - tw - 12;
    if (cy + th + 30 > innerHeight) y = cy - b.top - th - 12;
    x = Math.max(0, Math.min(x, b.width - tw));
    tip.style.transform = `translate(${Math.round(x)}px,${Math.round(y)}px)`;
  };
  const hideTip = () => { tip.hidden = true; };

  function hit(ev) {
    const b = cloth.getBoundingClientRect(), x = ev.clientX - b.left, y = ev.clientY - b.top;
    for (const m of marks) if ((x - m.cx) ** 2 + (y - m.cy) ** 2 <= (g.rad + 3) ** 2) return { mark: m };
    for (const c of chapRows) if (y >= c.y && y < c.y + g.hh) return null;
    // the nearest words on the line under the pointer, within a few pixels (the gaps between sections are narrow)
    const half = (g.lh - g.bar) / 2;
    let best = null, bd = 7;
    for (const k of rects) {
      if (y < k.y - half || y >= k.y + g.bar + half) continue;
      const dx = x < k.x ? k.x - x : x > k.x + k.w ? x - k.x - k.w : 0;
      if (dx < bd) { bd = dx; best = k; if (!dx) break; }
    }
    return best ? { k: best } : null;
  }
  function tipFor(k) {
    const a = k.s.by ? amend(k.s.by) : null;
    const words = k.q.runs.reduce((s, r) => s + r.w, 0);
    const hereBy = k.q.vp ? [...new Set(k.q.runs.map(r => r.by).filter(Boolean))] : [];
    const who = a ? `${k.s.exact ? "" : "Amended in part by the "}${k.s.exact ? actShort(a.n) : actShort(a.n).toLowerCase()}, ${year(a.date)}` : "Constitutional Assembly, 1996";
    const mix = hereBy.length ? `<br><span>Words in it by: 1996${hereBy.map(n => `, <i class="sw e${ERA(n)}"></i>${actShort(n)}`).join("")}</span>` : "";
    const extra = [k.p.f && k.p.f.length ? `${k.p.f.length} finding${k.p.f.length > 1 ? "s" : ""}` : "",
                   k.p.checks ? `${k.p.checks} checked` : "", (k.p.in || []).length ? `cited by ${k.p.in.length}` : ""].filter(Boolean).join(" · ");
    return `<b>${esc(cite(k.p, k.q))}</b> <span>${esc(k.p.heading)}</span><br><i class="sw e${ERA(k.s.by)}"></i>${esc(who)} · ${words} words${mix}${extra ? `<br><span>${extra}</span>` : ""}`;
  }
  cloth.addEventListener("mousemove", ev => {
    const h = hit(ev);
    cloth.style.cursor = h ? "pointer" : "default";
    if (h && h.mark) {
      tipAt(`<b>Finding ${h.mark.i + 1}</b><br>${esc(data.findings[h.mark.i].t)}`, ev.clientX, ev.clientY);
      if (ffocus !== h.mark.i) { ffocus = h.mark.i; hover = null; if (!open) findingPane(ffocus); draw(); }
      return;
    }
    if (h && h.chap) { tipAt(`<b>${h.chap.label === "Sch" ? "Schedules" : h.chap.label === "Pre" ? "Preamble" : "Chapter " + h.chap.label}</b><br>${esc(h.chap.title)}`, ev.clientX, ev.clientY); return; }
    const k = h && h.k;
    if (ffocus !== null) { ffocus = null; if (!open && !k) draw(); }
    if (!k) { hideTip(); if (hover) { hover = null; draw(); } return; }
    tipAt(tipFor(k), ev.clientX, ev.clientY);
    if (hover && k.q === hover.q) return;
    hover = k;
    if (!open) hoverPane(k);
    draw();
  });
  cloth.addEventListener("mouseleave", () => { hideTip(); hover = null; ffocus = null; draw(); if (open) return; });
  cloth.addEventListener("click", ev => {
    if (touch) hideTip();
    const h = hit(ev);
    if (!h) { closeOpen(); return; }
    if (h.mark) { open = null; ffocus = h.mark.i; findingPane(h.mark.i); pane.dataset.keep = "1"; draw(); return; }
    if (h.chap) return;
    const k = h.k;
    if (open && open.q === k.q) { closeOpen(); return; }
    open = { p: k.p, q: k.q }; delete pane.dataset.keep;
    openPane(k.p, k.q); draw();
  });
  function closeOpen() { open = null; ffocus = null; afocus = null; delete pane.dataset.keep; hover = null; draw(); drawTicks(); }
  addEventListener("keydown", ev => { if (ev.key === "Escape") closeOpen(); });

  // buttons inside the pane: open another section, or a finding
  pane.addEventListener("click", ev => {
    const b = ev.target.closest("button"); if (!b) return;
    if (b.classList.contains("x")) return closeOpen();
    if (b.dataset.a) return selectAmendment(+b.dataset.a);
    if (b.dataset.pid) { const p = byId[b.dataset.pid]; ffocus = null; afocus = null; open = { p, q: p.paras.find(q => q.t) || p.paras[0] }; delete pane.dataset.keep; openPane(open.p, open.q); draw(); drawTicks(); }
    if (b.dataset.f) { open = null; ffocus = +b.dataset.f; pane.dataset.keep = "1"; findingPane(ffocus); draw(); }
  });
  pane.addEventListener("mouseover", ev => {
    const b = ev.target.closest("button[data-pid]");
    if (!b || open && open.p.id === b.dataset.pid) return;
    const p = byId[b.dataset.pid];
    hover = { p, q: null }; draw();
  });
  pane.addEventListener("mouseout", ev => { if (ev.target.closest("button[data-pid]")) { hover = null; draw(); } });

  // the findings list under the picture
  flist.addEventListener("mouseover", ev => {
    const li = ev.target.closest("li[data-f]"); if (!li) return;
    if (ffocus === +li.dataset.f) return;
    ffocus = +li.dataset.f; if (!open) findingPane(ffocus); draw();
  });
  flist.addEventListener("mouseleave", () => { if (pane.dataset.keep) return; ffocus = null; draw(); });
  flist.addEventListener("click", ev => {
    const li = ev.target.closest("li[data-f]"); if (!li) return;
    ev.preventDefault();
    open = null; ffocus = +li.dataset.f; pane.dataset.keep = "1"; findingPane(ffocus); draw();
    if (innerWidth <= 980) paneBox.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  // the timeline: hover an amendment to see what it touched, click to go to the day it took effect
  const tickAt = ev => { const b = ticks.getBoundingClientRect(), x = ev.clientX - b.left, y = ev.clientY - b.top;
    let best = null; for (const t of tickX) if (Math.abs(t.x - x) <= 5 && y >= t.top - 6 && (!best || Math.abs(t.x - x) < Math.abs(best.x - x))) best = t; return best; };
  const tl = $(".timeline");
  tl.addEventListener("mousemove", ev => {
    const t = tickAt(ev);
    tl.style.cursor = t ? "pointer" : "";
    if (!t) { if (afocus !== null) { afocus = null; hideTip(); draw(); drawTicks(); } return; }
    const a = amend(t.n);
    tipAt(`<b>${esc(a.title)}</b><br><span>${a.date ? "In force " + fmt(a.date) : ""}</span><br>${esc(a.caption)}`, ev.clientX, ev.clientY);
    if (afocus !== t.n) { afocus = t.n; draw(); drawTicks(); }
  });
  tl.addEventListener("mouseleave", () => { hideTip(); if (afocus !== null && !pane.dataset.keep) { afocus = null; draw(); drawTicks(); } });
  ticks.addEventListener("click", ev => { const t = tickAt(ev); if (t) selectAmendment(t.n); });
  when.addEventListener("input", () => { stop(); pinnedSel = false; if (open) openPane(open.p, open.q); draw(); drawTicks(); });
  // play: from 1997, one amendment at a time, a moment on each
  let timer = 0;
  function stop() { playing = false; clearTimeout(timer); playBtn.textContent = "▶"; playBtn.setAttribute("aria-label", "Play"); }
  playBtn.addEventListener("click", () => {
    if (playing) return stop();
    const order = data.amendments.filter(a => a.date).sort((a, b) => a.date < b.date ? -1 : 1);
    let i = sel && pinnedSel ? order.findIndex(a => a.n === sel) + 1 : 0;
    if (i >= order.length) i = 0;
    playing = true; playBtn.textContent = "❚❚"; playBtn.setAttribute("aria-label", "Pause");
    const step = () => {
      if (!playing) return;
      const a = order[i++];
      sel = a.n; pinnedSel = true; open = null; ffocus = null; delete pane.dataset.keep;
      when.value = Math.round((Date.parse(a.date + "T00:00:00Z") - start) / DAY);
      draw(); drawTicks();
      if (i >= order.length) { playing = false; playBtn.textContent = "▶"; return; }
      timer = setTimeout(step, 2600);
    };
    step();
  });

  const all = () => { readColors(); fit(); draw(); drawTicks(); };
  let lastW = 0;
  window.addEventListener("resize", () => { if (cloth.clientWidth === lastW) return; lastW = cloth.clientWidth; clearTimeout(all.t); all.t = setTimeout(all, 120); });
  window.addEventListener("themechange", all);
  fetch("/data/threads.json").then(r => r.json()).then(j => {
    data = j; for (const p of data.provisions) byId[p.id] = p;
    lastW = cloth.clientWidth; all();
    fetch("/data/history.json").then(r => r.json()).then(h => { hist = h; if (open) openPane(open.p, open.q); });
    // a link such as /#s37 opens that section
    const h = location.hash.slice(1); if (byId[h]) { const p = byId[h]; open = { p, q: p.paras[0] }; openPane(p, p.paras[0]); draw(); }
  });
})();

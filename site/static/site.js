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
    input.addEventListener("input", show); show();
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

  // ---- explore: every word of the Constitution, coloured by who wrote it
  const cloth = $("#cloth");
  if (!cloth) return;
  const ticks = $("#ticks"), when = $("#when"), playBtn = $("#play");
  const dateEl = $("#date"), countEl = $("#count"), capEl = $("#caption"), pane = $("#pane-body");
  const touch = matchMedia("(hover: none)").matches;
  if (touch) pane.innerHTML = pane.innerHTML.replace("Hover over", "Tap");
  const hint = pane.innerHTML;
  const ERA = n => n === 0 ? 0 : n <= 5 ? 1 : n <= 11 ? 2 : n <= 16 ? 3 : n === 17 ? 4 : 5;
  const ORD = ["", "First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth", "Eleventh",
               "Twelfth", "Thirteenth", "Fourteenth", "Fifteenth", "Sixteenth", "Seventeenth", "Eighteenth"];
  let data, colors, rects = [], hover = null, pinned = null, u = 1, playing = false, raf = 0;
  const start = Date.parse("1997-02-04T00:00:00Z"), end = Date.parse(iso(Date.now()) + "T00:00:00Z");
  when.min = 0; when.max = Math.round((end - start) / DAY); when.value = when.max;

  const readColors = () => {
    const cs = getComputedStyle(document.documentElement);
    colors = [0, 1, 2, 3, 4, 5].map(i => cs.getPropertyValue("--e" + i).trim());
    colors.bg = cs.getPropertyValue("--bg").trim();
    colors.hair = cs.getPropertyValue("--hair").trim();
    colors.muted = cs.getPropertyValue("--muted").trim();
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

  function layout(d) {
    const W = cloth.clientWidth, lh = W < 600 ? 4 : 5;
    let x = 0, y = 0, chap = -1, words = 0, nprov = 0;
    const out = [];
    const nl = () => { x = 0; y += lh; };
    for (const p of data.provisions) {
      const runs = p.paras.flatMap(q => q.runs.map(r => [q, r, state(r, d)]).filter(x => x[2]));
      if (!runs.length) continue;
      nprov++;
      if (p.chapter !== chap) { if (chap !== -1) { if (x) nl(); y += lh * 2; } chap = p.chapter; }
      else if (x) x += 6;
      let lastQ = null;
      for (const [q, r, st] of runs) {
        if (q !== lastQ && lastQ && x) x += 2;
        lastQ = q;
        words += r.w;
        let L = Math.max(1.2, r.w * u);
        while (L > 0.01) {
          if (x >= W - 1) nl();
          const seg = Math.min(L, W - x);
          out.push({ x, y, w: seg, p, q, r, s: st, d });
          x += seg; L -= seg;
        }
      }
    }
    return { rects: out, height: y + lh, words, nprov, lh };
  }

  function fit() {
    // scale so that the longest version of the text fills about the height of the canvas
    const W = cloth.clientWidth, H = cloth.clientHeight, lh = W < 600 ? 4 : 5;
    let total = 0, paras = 0, provs = 0;
    for (const p of data.provisions) { provs++; for (const q of p.paras) { paras++; for (const r of q.runs) total += r.w; } }
    const lines = H / lh - 15 * 2 - 6;
    u = Math.max(0.3, (lines * W - paras * 2 - provs * 6) / total);
  }

  function draw() {
    const dpr = window.devicePixelRatio || 1, W = cloth.clientWidth, H = cloth.clientHeight;
    if (cloth.width !== W * dpr || cloth.height !== H * dpr) { cloth.width = W * dpr; cloth.height = H * dpr; }
    const ctx = cloth.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const d = iso(start + when.value * DAY);
    const L = layout(d);
    rects = L.rects;
    const focus = pinned || hover;
    const bar = L.lh - 2;
    for (const k of rects) {
      const c = colors[ERA(k.s.by)];
      ctx.globalAlpha = focus && k.p !== focus.p ? 0.28 : 1;
      if (k.s.by && !k.s.exact) {
        for (let i = 0; i < k.w; i += 4) {
          ctx.fillStyle = (Math.floor((k.x + i) / 4) % 2) ? c : colors[0];
          ctx.fillRect(k.x + i, k.y, Math.min(4, k.w - i), bar);
        }
      } else {
        ctx.fillStyle = c;
        ctx.fillRect(k.x, k.y, k.w, bar);
      }
    }
    ctx.globalAlpha = 1;
    if (focus && focus.q) {
      ctx.fillStyle = colors[ERA(focus.s.by)] || colors[0];
      for (const k of rects) if (k.q === focus.q) ctx.fillRect(k.x, k.y + bar, k.w, 1);
    }
    dateEl.textContent = fmt(d);
    countEl.textContent = `${L.nprov} provisions, about ${(Math.round(L.words / 100) * 100).toLocaleString("en-ZA")} words`;
    const past = data.amendments.filter(a => a.date && a.date <= d).sort((a, b) => a.date < b.date ? -1 : 1);
    const last = past[past.length - 1];
    capEl.textContent = last ? `${ORD[last.n]} Amendment, in force ${fmt(last.date)}. ${last.caption}`
                             : "The Constitution takes effect. Adopted by the Constitutional Assembly on 8 May 1996, and amended by it on 11 October 1996.";
    if (!hover && !pinned) idlePane(last, d);
  }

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
    for (const a of data.amendments) {
      if (!a.date) continue;
      const x = xOf(Date.parse(a.date + "T00:00:00Z"));
      const h = 6 + 24 * Math.sqrt((a.words || 1) / maxw);
      ctx.fillStyle = colors[ERA(a.n)];
      ctx.fillRect(Math.round(x), H - 16 - h, 2, h);
    }
  }

  function idlePane(last, d) {
    if (!last) { pane.innerHTML = hint; return; }
    pane.innerHTML = `<p class="where">Latest change in force on ${fmt(d)}</p>
      <h2>${esc(last.title)}</h2>
      <p class="where">In force ${fmt(last.date)}</p>
      <p class="act e${ERA(last.n)}" style="border-left:2px solid var(--c);padding-left:12px;color:var(--soft)">${esc(last.longTitle)}</p>
      <p class="act">That is the Act's own long title. <a href="/amendments/#a${last.n}">All eighteen amendments</a></p>
      <p class="hint" style="margin-top:18px">${touch ? "Tap" : "Hover over"} the lines to read the words.</p>`;
  }

  function showPane(k) {
    const p = k.p, q = k.q, r = { by: k.s.by, exact: k.s.exact, to: k.r.to };
    const where = p.kind === "section" ? `Chapter ${p.chapter}, ${p.chapterTitle}` : p.kind === "schedule" ? "Schedules" : "";
    const name = p.kind === "section" ? `Section ${p.num}` : p.kind === "schedule" ? `Schedule ${p.num}` : "Preamble";
    const a = r.by ? data.amendments.find(x => x.n === r.by) : null;
    const by = r.by
      ? `${r.exact ? "Written" : "Amended"} by the <a href="/amendments/#a${a.n}">${esc(a.title)}</a>, in force ${fmt(a.date)}.${r.exact ? "" : " Which words it changed is not yet separated out."}`
      : "Written by the Constitutional Assembly, 1996.";
    const gone = q.gone ? `<p class="by">No longer in the text: ${esc(q.gone)}${r.to ? `, until ${fmt(r.to)}` : ""}.</p>` : "";
    const older = !k.s.now ? `<p class="by">These are today's words. On ${fmt(k.d)} this part read differently, and that earlier wording is not rebuilt yet.</p>` : "";
    const words = q.t ? `<p class="words e${ERA(r.by)}">${q.label ? `<span class="lab">${esc(q.label)}</span> ` : ""}${esc(q.t)}${q.t.length >= 400 ? "…" : ""}</p>` : "";
    pane.innerHTML = `<p class="where">${esc(where)}</p>
      <h2>${esc(name)}. ${esc(p.heading)}</h2>
      ${words}${older}${gone}
      <p class="by">${by}</p>
      ${a ? `<p class="act">${esc(a.caption)}</p>` : ""}
      <p class="act">${p.checks ? `${p.checks} checked statement${p.checks > 1 ? "s" : ""}. ` : ""}<a href="${p.u}">Open ${esc(name.toLowerCase())}</a></p>
      ${pinned ? '<p class="hint">Pinned. Click again to let go.</p>' : ""}`;
  }

  function hit(ev) {
    const b = cloth.getBoundingClientRect(), x = ev.clientX - b.left, y = ev.clientY - b.top;
    for (const k of rects) if (y >= k.y - 1 && y < k.y + 5 && x >= k.x && x <= k.x + k.w + 1) return k;
    return null;
  }
  cloth.addEventListener("mousemove", ev => {
    const k = hit(ev);
    if ((k && hover && k.q === hover.q) || (!k && !hover)) return;
    hover = k;
    if (!pinned) { if (k) showPane(k); draw(); }
  });
  cloth.addEventListener("mouseleave", () => { hover = null; if (!pinned) draw(); });
  cloth.addEventListener("click", ev => {
    const k = hit(ev);
    pinned = (pinned && (!k || k.q === pinned.q)) ? null : k;
    if (pinned) showPane(pinned);
    draw();
  });

  when.addEventListener("input", () => { stop(); draw(); });
  const stop = () => { playing = false; playBtn.textContent = "▶"; playBtn.setAttribute("aria-label", "Play"); cancelAnimationFrame(raf); };
  playBtn.addEventListener("click", () => {
    if (playing) return stop();
    if (+when.value >= +when.max) when.value = 0;
    playing = true; playBtn.textContent = "❚❚"; playBtn.setAttribute("aria-label", "Pause");
    let lastT = 0;
    const step = t => {
      if (!playing) return;
      if (t - lastT > 33) {
        lastT = t;
        // slow down for a moment as each amendment comes into force
        const d = iso(start + when.value * DAY);
        const near = data.amendments.some(a => a.date && a.date > d && Date.parse(a.date) - Date.parse(d) < 40 * DAY);
        when.value = Math.min(+when.max, +when.value + (near ? 4 : 22));
        draw();
        if (+when.value >= +when.max) return stop();
      }
      raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
  });

  const all = () => { readColors(); fit(); draw(); drawTicks(); };
  window.addEventListener("resize", () => { clearTimeout(all.t); all.t = setTimeout(all, 120); });
  window.addEventListener("themechange", all);
  fetch("/data/threads.json").then(r => r.json()).then(j => { data = j; all(); });
})();

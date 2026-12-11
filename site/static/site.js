// RSA Lean: search, and "as at" dates on provision pages. No dependencies.
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const fmt = d => new Date(d + "T00:00:00").toLocaleDateString("en-ZA", { day: "numeric", month: "long", year: "numeric" });

  // ---- as at
  const prov = $(".prov[data-asat]");
  if (prov) {
    const info = JSON.parse(prov.dataset.asat);
    const box = $(".asat", prov), input = $("input", box), out = $("output", box);
    const cur = $('[data-version="current"]', prov), before = $('[data-version="before"]', prov);
    box.hidden = false;
    const today = new Date().toISOString().slice(0, 10);
    input.value = today;
    const show = () => {
      const d = input.value || today;
      const pending = info.history.filter(h => !h.date || h.date > d);
      cur.hidden = false; cur.classList.remove("dim"); if (before) before.hidden = true;
      if (d < info.commenced) {
        out.textContent = "The Constitution took effect on 4 February 1997. Before that, the interim Constitution (Act 200 of 1993) applied.";
        cur.classList.add("dim");
      } else if (!pending.length) {
        out.textContent = info.history.length
          ? `On ${fmt(d)} this section read as below. ${info.history.length > 1 ? "All " + info.history.length + " amendments" : "The one amendment"} touching it had taken effect.`
          : `On ${fmt(d)} this section read as below. It has never been amended.`;
      } else if (info.exactBefore && d < info.exactBefore.date &&
                 info.history.every(h => h.n === info.exactBefore.n || (h.date && h.date <= d))) {
        cur.hidden = true; before.hidden = false;
        out.textContent = `On ${fmt(d)} the ${pending.map(h => h.title).join(", ")} had not yet taken effect. These are the words then in force (replayed exactly).`;
      } else {
        cur.classList.add("dim");
        out.innerHTML = `On ${fmt(d)}, ${pending.length} amendment${pending.length > 1 ? "s" : ""} to this section had not yet taken effect: ` +
          pending.map(h => `<a href="/amendments/#a${h.n}">${h.title}</a> (${h.date ? fmt(h.date) : "date unknown"})`).join("; ") +
          ". The words as they stood then are not yet rebuilt word for word. Today's text is shown faded.";
      }
    };
    input.addEventListener("input", show); show();
  }

  // ---- search
  const res = $("#results");
  if (res) {
    const q = new URLSearchParams(location.search).get("q") || "";
    const field = $(".bigsearch input"); field.value = q;
    const status = $("#search-status");
    if (!q.trim()) return;
    status.textContent = "Searching…";
    fetch("/search.json").then(r => r.json()).then(idx => {
      const terms = q.toLowerCase().replace(/[“”"]/g, "").split(/\s+/).filter(Boolean);
      // "s 36", "section 36", "36" jump straight to the section
      const m = q.trim().match(/^(?:s|sec|section)?\.?\s*(\d{1,3}[a-z]?)$/i);
      const hits = [];
      for (const it of idx) {
        const hay = (it.t + " " + it.h + " " + it.x).toLowerCase();
        let score = 0;
        if (m && it.id.toLowerCase() === "s" + m[1].toLowerCase()) score += 1000;
        let all = true;
        for (const t of terms) {
          const n = hay.split(t).length - 1;
          if (!n) { all = false; break; }
          score += n + (it.h.toLowerCase().includes(t) ? 25 : 0);
        }
        if (all || score >= 1000) hits.push([score, it]);
      }
      hits.sort((a, b) => b[0] - a[0]);
      status.textContent = `${hits.length} provision${hits.length === 1 ? "" : "s"} match “${q}”.`;
      const esc = s => s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
      res.innerHTML = hits.slice(0, 60).map(([, it]) => {
        const low = it.x.toLowerCase(); const i = Math.max(0, low.indexOf(terms[0] || ""));
        let snip = esc(it.x.slice(Math.max(0, i - 90), i + 200));
        for (const t of terms) snip = snip.replace(new RegExp(t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"), x => `<mark>${x}</mark>`);
        return `<li><a href="${it.u}">${esc(it.t)}. ${esc(it.h)}</a> <span class="muted">${esc(it.c)}</span><p>…${snip}…</p></li>`;
      }).join("");
    });
  }
})();

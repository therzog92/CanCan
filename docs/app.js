const DATA = window.CANNING_DATA;
const main = document.querySelector("#main");
const favBtn = document.querySelector("#fav-toggle");

function tidy(value) {
  return String(value || "")
    .replace(/\u0091|\u0092/g, "'")
    .replace(/\uFFFD/g, "—")
    .replace(/\s+/g, " ")
    .trim();
}

function esc(value) {
  return tidy(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function altitude() {
  const n = Number(localStorage.getItem("canning-altitude") || "0");
  return Number.isFinite(n) ? Math.max(0, n) : 0;
}

function saveAltitude(n, manual) {
  localStorage.setItem("canning-altitude", String(Math.max(0, Number(n) || 0)));
  if (manual) localStorage.setItem("canning-altitude-manual", "1");
}

function favorites() {
  try {
    return JSON.parse(localStorage.getItem("canning-favs") || "[]");
  } catch {
    return [];
  }
}

function isFav(id) {
  return favorites().includes(id);
}

function toggleFav(id) {
  const set = new Set(favorites());
  if (set.has(id)) set.delete(id);
  else set.add(id);
  localStorage.setItem("canning-favs", JSON.stringify([...set]));
}

function remember(id) {
  const ids = JSON.parse(localStorage.getItem("canning-recent") || "[]").filter((x) => x !== id);
  ids.unshift(id);
  localStorage.setItem("canning-recent", JSON.stringify(ids.slice(0, 12)));
}

function parseHash() {
  const raw = (location.hash || "#/").replace(/^#/, "");
  const [path, query] = raw.split("?");
  const parts = path.split("/").filter(Boolean);
  return { parts, params: new URLSearchParams(query || "") };
}

function bandFor(elev) {
  if (elev <= 1000) return "0–1,000 ft";
  if (elev <= 3000) return "1,001–3,000 ft";
  if (elev <= 6000) return "3,001–6,000 ft";
  return "Above 6,000 ft";
}

function badges(methods) {
  return (methods || [])
    .map((m) => {
      const water = m === "boiling-water";
      return `<span class="badge ${water ? "water" : "pressure"}">${water ? "Water bath" : "Pressure"}</span>`;
    })
    .join("");
}

function columnHit(columns, elev) {
  let idx = -1;
  columns.forEach((col, i) => {
    const nums = String(col).replace(/,/g, "").match(/\d+/g) || [];
    if (!nums.length) return;
    const a = Number(nums[0]);
    const b = nums.length > 1 ? Number(nums[1]) : a;
    if (/above|over/i.test(col) && elev >= a) idx = i;
    else if (!/above|over/i.test(col) && elev >= Math.min(a, b) && elev <= Math.max(a, b)) idx = i;
  });
  return idx;
}

function renderTable(table, elev) {
  const cols = table.columns || [];
  const hit = columnHit(cols, elev);
  const head = cols.map((c, i) => `<th class="${i === hit ? "hit" : ""}">${esc(c)}</th>`).join("");
  const body = (table.rows || [])
    .map((row) => {
      if (row && row.group) {
        return `<tr class="group"><td colspan="${Math.max(cols.length, 1)}">${esc(row.group)}</td></tr>`;
      }
      const cells = (Array.isArray(row) ? row : [])
        .map((cell, i) => `<td class="${i === hit ? "hit" : ""}">${esc(cell)}</td>`)
        .join("");
      return `<tr>${cells}</tr>`;
    })
    .join("");
  return `
    <h2 class="sec">${esc(table.title)}</h2>
    <div class="table-wrap">
      <table class="process"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>
    </div>`;
}

function recipes() {
  return DATA.items.filter((i) => i.kind === "recipe");
}

function highlightDock(name) {
  document.querySelectorAll(".dock a").forEach((a) => {
    a.classList.toggle("on", a.dataset.nav === name);
  });
  favBtn.hidden = true;
}

function itemLink(r) {
  const g = DATA.guides.find((x) => x.id === r.guide);
  return `<a class="row" href="#/item/${r.id}">
    <div>
      <h3>${esc(r.title)}</h3>
      <p class="meta">${esc(g?.short || g?.title || "")}${r.yield ? " · " + esc(r.yield) : ""}</p>
    </div>
    <div class="badges">${badges(r.methods)}</div>
  </a>`;
}

function homePage() {
  highlightDock("home");
  const recent = (JSON.parse(localStorage.getItem("canning-recent") || "[]") || [])
    .map((id) => DATA.items.find((i) => i.id === id))
    .filter(Boolean)
    .slice(0, 5);
  const favs = favorites()
    .map((id) => DATA.items.find((i) => i.id === id))
    .filter(Boolean);
  const cards = DATA.guides
    .map(
      (g) => `<a class="card" href="#/guide/${g.id}">
        <div class="kicker">${g.id === 0 ? "Start here" : `Guide ${g.id}`}</div>
        <h2>${esc(g.title)}</h2>
        <p class="meta">${esc(g.blurb)}</p>
      </a>`
    )
    .join("");
  main.innerHTML = `
    <section class="hero">
      <h1>USDA canning, in your pocket.</h1>
      <p>Recipes, process times, and safety notes from the 2015 Complete Guide to Home Canning.</p>
      <div class="alert"><strong>Botulism warning.</strong> Low-acid foods must be pressure-canned using the time and pressure in this guide. Do not invent recipes.</div>
    </section>
    <p class="meta">Using ${bandFor(altitude())} · <a href="#/tools">${altitude().toLocaleString()} ft</a></p>
    ${favs.length ? `<h2 class="sec">Saved</h2><div class="grid">${favs.map(itemLink).join("")}</div>` : ""}
    ${recent.length ? `<h2 class="sec">Recently opened</h2><div class="grid">${recent.map(itemLink).join("")}</div>` : ""}
    <h2 class="sec">Guides</h2>
    <div class="grid cards">${cards}</div>`;
}

function guidePage(id) {
  highlightDock("home");
  const guide = DATA.guides.find((g) => String(g.id) === String(id));
  if (!guide) return homePage();
  const items = DATA.items.filter((it) => it.guide === guide.id);
  const rec = items.filter((i) => i.kind === "recipe");
  const arts = items.filter((i) => i.kind === "article");
  main.innerHTML = `
    <p class="crumbs"><a href="#/">Home</a></p>
    <section class="hero">
      <h1>${esc(guide.title)}</h1>
      <p>${esc(guide.blurb)}</p>
    </section>
    ${rec.length ? `<h2 class="sec">Recipes</h2><div class="grid">${rec.map(itemLink).join("")}</div>` : ""}
    ${arts.length ? `<h2 class="sec">Chapters</h2><div class="grid">${arts.map(itemLink).join("")}</div>` : ""}`;
}

function itemPage(id) {
  const item = DATA.items.find((it) => it.id === id);
  if (!item) return homePage();
  remember(id);
  const guide = DATA.guides.find((g) => g.id === item.guide);
  const elev = altitude();
  highlightDock(item.kind === "recipe" ? "index" : "home");
  favBtn.hidden = false;
  favBtn.textContent = isFav(id) ? "★" : "☆";
  favBtn.onclick = () => {
    toggleFav(id);
    favBtn.textContent = isFav(id) ? "★" : "☆";
  };

  if (item.kind === "article") {
    const blocks = (item.blocks || [])
      .map((b) => {
        if (b.type === "caution") return `<div class="alert">${esc(b.text)}</div>`;
        if (b.type === "list") return `<li>${esc(b.text)}</li>`;
        return `<p>${esc(b.text)}</p>`;
      })
      .join("");
    main.innerHTML = `
      <p class="crumbs"><a href="#/">Home</a> / <a href="#/guide/${item.guide}">${esc(guide?.title || "")}</a></p>
      <article>
        <h1>${esc(item.title)}</h1>
        ${blocks}
        ${(item.tables || []).map((t) => renderTable(t, elev)).join("")}
      </article>`;
    return;
  }

  const facts = [
    item.quantity && ["Quantity", item.quantity],
    item.quality && ["Quality", item.quality],
    item.yield && ["Yield", item.yield],
  ]
    .filter(Boolean)
    .map(([k, v]) => `<div class="fact"><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`)
    .join("");

  const steps = item.steps?.length
    ? `<ol class="steps">${item.steps
        .map(
          (s) =>
            `<li>${s.label ? `<span class="step-label">${esc(s.label)}</span>` : ""}${esc(s.text)}</li>`
        )
        .join("")}</ol>`
    : (item.procedure || []).map((p) => `<p>${esc(p)}</p>`).join("");

  main.innerHTML = `
    <p class="crumbs"><a href="#/index">Index</a> / <a href="#/guide/${item.guide}">${esc(guide?.title || "")}</a></p>
    <article class="recipe">
      <div class="badges">${badges(item.methods)}</div>
      <h1>${esc(item.title)}</h1>
      ${(item.intro || []).map((p) => `<p>${esc(p)}</p>`).join("")}
      ${facts ? `<dl class="facts">${facts}</dl>` : ""}
      ${
        item.ingredients?.length
          ? `<h2 class="sec">Ingredients</h2><ul class="ingredients">${item.ingredients
              .map((x) => `<li>${esc(x)}</li>`)
              .join("")}</ul>`
          : ""
      }
      ${(item.cautions || []).map((c) => `<div class="alert">${esc(c)}</div>`).join("")}
      ${steps ? `<h2 class="sec">Procedure</h2>${steps}` : ""}
      ${(item.tables || []).map((t) => renderTable(t, elev)).join("")}
      <p class="meta">Times highlighted for <strong>${elev.toLocaleString()} ft</strong> (${bandFor(elev)}). <a href="#/tools">Change altitude</a></p>
    </article>`;
}

function indexPage() {
  highlightDock("index");
  const list = recipes().slice().sort((a, b) => a.title.localeCompare(b.title));
  const letters = [...new Set(list.map((r) => r.title[0].toUpperCase()))];
  let html = `<section class="hero"><h1>Recipe index</h1><p>${list.length} USDA recipes, A to Z.</p></section>
    <div class="letter-jump">${letters.map((L) => `<button type="button" data-letter="${L}">${L}</button>`).join("")}</div>`;
  let current = "";
  for (const r of list) {
    const L = r.title[0].toUpperCase();
    if (L !== current) {
      if (current) html += "</div>";
      html += `<h2 class="sec" id="letter-${L}">${L}</h2><div class="grid">`;
      current = L;
    }
    html += itemLink(r);
  }
  html += "</div>";
  main.innerHTML = html;
  main.querySelectorAll(".letter-jump [data-letter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById(`letter-${btn.dataset.letter}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });
}

function searchPage(preset) {
  highlightDock("search");
  main.innerHTML = `
    <section class="hero"><h1>Search</h1></section>
    <form class="search-box" id="sform">
      <input id="sq" type="search" placeholder="Peaches, salsa, headspace…" value="${esc(preset || "")}" enterkeyhint="search">
      <button type="submit">Go</button>
    </form>
    <div class="chips">
      <button class="chip" data-q="salsa" type="button">Salsa</button>
      <button class="chip" data-q="tomato" type="button">Tomato</button>
      <button class="chip" data-q="pickle" type="button">Pickle</button>
      <button class="chip" data-q="jam" type="button">Jam</button>
      <button class="chip" data-q="pressure" type="button">Pressure</button>
    </div>
    <div id="sresults"></div>`;
  const input = main.querySelector("#sq");
  const results = main.querySelector("#sresults");
  const run = (q) => {
    const needle = tidy(q).toLowerCase();
    if (!needle) {
      results.innerHTML = "<p class='meta'>Try a fruit, vegetable, or method.</p>";
      return;
    }
    const hits = DATA.items.filter((it) => `${it.title} ${it.search || ""}`.toLowerCase().includes(needle));
    results.innerHTML = `<p class="meta">${hits.length} match${hits.length === 1 ? "" : "es"}</p><div class="grid">${hits
      .slice(0, 80)
      .map(itemLink)
      .join("")}</div>`;
  };
  main.querySelector("#sform").addEventListener("submit", (e) => {
    e.preventDefault();
    location.hash = `#/search?q=${encodeURIComponent(input.value.trim())}`;
  });
  main.querySelectorAll(".chip").forEach((c) =>
    c.addEventListener("click", () => {
      input.value = c.dataset.q;
      location.hash = `#/search?q=${encodeURIComponent(c.dataset.q)}`;
    })
  );
  input.focus();
  run(preset || "");
}

function glossaryPage() {
  highlightDock("glossary");
  const terms = DATA.glossary || [];
  main.innerHTML = `
    <section class="hero">
      <h1>Glossary</h1>
      <p>USDA terms from Guide 1, rewritten for the counter.</p>
    </section>
    <dl class="glossary">${terms
      .map((t) => `<dt>${esc(t.term)}</dt><dd>${esc(t.def)}</dd>`)
      .join("")}</dl>`;
}

let remain = 0;
let tick = null;

function toolsPage() {
  highlightDock("tools");
  const elev = altitude();
  const place = localStorage.getItem("canning-altitude-place") || "";
  const status = localStorage.getItem("canning-altitude-manual")
    ? "Saved on this device"
    : place
      ? `Estimated from ${place}`
      : "Default band 0–1,000 ft until location loads";
  main.innerHTML = `
    <section class="hero">
      <h1>Kitchen tools</h1>
      <p>Altitude changes USDA times and pressure. This device is using <strong>${elev.toLocaleString()} ft</strong> (${bandFor(elev)}).</p>
    </section>
    <div class="panel">
      <h2>Altitude</h2>
      <p class="meta" id="alt-status">${esc(status)}</p>
      <label class="field" for="alt">Feet above sea level</label>
      <input id="alt" type="number" min="0" max="14000" step="50" value="${elev}" inputmode="numeric">
      <div class="btn-row">
        <button class="btn ghost" id="redetect" type="button">Detect from location</button>
      </div>
    </div>
    <div class="panel">
      <h2>Process timer</h2>
      <label class="field" for="mins">Minutes</label>
      <input id="mins" type="number" min="1" max="200" value="20" inputmode="numeric">
      <div class="timer" id="clock">20:00</div>
      <div class="btn-row">
        <button class="btn" id="start" type="button">Start</button>
        <button class="btn ghost" id="reset" type="button">Reset</button>
      </div>
    </div>
    <div class="panel">
      <h2>Usual headspace</h2>
      <p>Fruit &amp; tomatoes: ½ inch · Jams &amp; jellies: ¼ inch · Vegetables, meats, poultry: 1 inch. Always use the recipe if it differs.</p>
    </div>`;
  const alt = main.querySelector("#alt");
  alt.addEventListener("change", () => saveAltitude(alt.value, true));
  main.querySelector("#redetect").addEventListener("click", async () => {
    localStorage.removeItem("canning-altitude-manual");
    main.querySelector("#alt-status").textContent = "Looking up elevation…";
    await detectAltitude(true);
    toolsPage();
  });
  const clock = main.querySelector("#clock");
  const mins = main.querySelector("#mins");
  const start = main.querySelector("#start");
  const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  start.addEventListener("click", () => {
    if (tick) {
      clearInterval(tick);
      tick = null;
      start.textContent = "Start";
      return;
    }
    if (!remain) remain = Number(mins.value) * 60;
    start.textContent = "Pause";
    tick = setInterval(() => {
      remain -= 1;
      clock.textContent = fmt(Math.max(remain, 0));
      if (remain <= 0) {
        clearInterval(tick);
        tick = null;
        start.textContent = "Start";
        try {
          const ctx = new AudioContext();
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.frequency.value = 880;
          osc.start();
          gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 1.2);
          osc.stop(ctx.currentTime + 1.2);
        } catch (_) {}
      }
    }, 1000);
  });
  main.querySelector("#reset").addEventListener("click", () => {
    clearInterval(tick);
    tick = null;
    remain = Number(mins.value) * 60;
    clock.textContent = fmt(remain);
    start.textContent = "Start";
  });
}

async function detectAltitude(force) {
  if (!force && localStorage.getItem("canning-altitude-manual")) return;
  if (!force && localStorage.getItem("canning-altitude-auto")) return;
  try {
    const geo = await fetch("https://ipwho.is/").then((r) => r.json());
    const lat = geo.latitude;
    const lon = geo.longitude;
    if (lat == null || lon == null) throw new Error("no coords");
    const el = await fetch(
      `https://api.open-meteo.com/v1/elevation?latitude=${lat}&longitude=${lon}`
    ).then((r) => r.json());
    const meters = Array.isArray(el.elevation) ? el.elevation[0] : el.elevation;
    if (meters == null) throw new Error("no elev");
    const feet = Math.round(Number(meters) * 3.28084);
    saveAltitude(feet, false);
    localStorage.setItem("canning-altitude-auto", "1");
    localStorage.setItem("canning-altitude-place", [geo.city, geo.region, geo.country_code].filter(Boolean).join(", "));
  } catch {
    if (!localStorage.getItem("canning-altitude")) saveAltitude(0, false);
  }
}

function route() {
  const { parts, params } = parseHash();
  const head = parts[0];
  if (!head) return homePage();
  if (head === "guide") return guidePage(parts[1]);
  if (head === "item") return itemPage(parts[1]);
  if (head === "index") return indexPage();
  if (head === "search") return searchPage(params.get("q") || "");
  if (head === "glossary") return glossaryPage();
  if (head === "tools") return toolsPage();
  homePage();
}

window.addEventListener("hashchange", route);
if (!DATA) {
  main.innerHTML = `<div class="alert">Guide data failed to load.</div>`;
} else {
  detectAltitude(false).finally(route);
}

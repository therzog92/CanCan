const DATA = window.CANNING_DATA;
const main = document.querySelector("#main");
const favBtn = document.querySelector("#fav-toggle");
const backBtn = document.querySelector("#back-btn");
const navStack = [];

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

function byTitle(a, b) {
  return tidy(a.title).localeCompare(tidy(b.title), undefined, { sensitivity: "base" });
}

function isHidden(item) {
  return Boolean(item.hidden);
}

function isHub(item) {
  return Boolean(item.hub) || /^(salsa recipes|pie fillings)$/i.test(tidy(item.title));
}

function recipeLike(item) {
  return !isHidden(item) && (item.kind === "recipe" || item.listed || isHub(item));
}

function recipes() {
  return DATA.items.filter(recipeLike);
}

function findItem(id) {
  return DATA.items.find((i) => i.id === id);
}

function currentHash() {
  return location.hash || "#/";
}

function rememberHash() {
  const h = currentHash();
  if (navStack.length >= 2 && navStack[navStack.length - 2] === h) {
    navStack.pop();
    return;
  }
  if (navStack[navStack.length - 1] !== h) navStack.push(h);
  if (navStack.length > 40) navStack.shift();
}

function goBack() {
  if (navStack.length >= 2) location.hash = navStack[navStack.length - 2];
  else location.hash = "#/";
}

function updateBackBtn() {
  const { parts } = parseHash();
  backBtn.hidden = !parts[0];
}

const HINTS = {
  "1-11": {
    title: "Ascorbic acid solution",
    body: `<p>To keep peeled or cut fruit from darkening, hold it in a solution of 3 grams (3,000 milligrams) ascorbic acid per gallon of cold water. That also helps mushrooms and potatoes, and it prevents stem-end darkening in cherries and grapes.</p>
      <ul>
        <li><strong>Pure powder:</strong> 1 level teaspoon is about 3 grams — use 1 teaspoon per gallon of water.</li>
        <li><strong>Vitamin C tablets:</strong> crush six 500-milligram tablets per gallon of water.</li>
        <li><strong>Commercial ascorbic/citric mixes:</strong> follow the label. Citric acid alone is less effective.</li>
      </ul>`,
  },
  "1-14": {
    title: "Sterilizing empty jars",
    body: `<p>Jams, jellies, and pickled products processed less than 10 minutes need sterile jars. Wash jars, then submerge them right-side-up in a boiling-water canner with 1 inch of water above the tops. Boil 10 minutes below 1,000 ft; add 1 minute per extra 1,000 ft. Keep jars in the hot water until you fill them.</p>
      <p>Do not presterilize jars for pressure-canned food, or for fruits, tomatoes, and pickled foods processed 10 minutes or longer in boiling water. Wash those jars and keep them hot until filling.</p>`,
  },
  "1-30": {
    title: "Jams with added pectin",
    related: "making-jams-and-jellies-with-added-pectin",
    relatedTitle: "Making jams and jellies with added pectin",
    body: `<p>Use a tested pectin recipe. Do not cut the sugar in a regular pectin recipe — the gel will fail and the product may spoil.</p>`,
  },
  "1-31": {
    title: "Canned foods for special diets",
    related: "canned-foods-for-special-diets",
    relatedTitle: "Canned foods for special diets",
    body: `<p>You can can fruit without sugar, and some vegetables without salt, if you still use the USDA process time. Sugar and salt are for flavor, not safety, in those products.</p>`,
  },
  "2-5": {
    title: "Canning syrups",
    related: "general",
    relatedTitle: "Preparing and using syrups",
    body: `<p>Syrup is optional — fruit can also be packed in juice or water. A very light syrup is closest to the fruit’s own sugar.</p>
      <p>For a 9-pint load, combine water and sugar and bring to a boil:</p>
      <ul>
        <li>Very light (10%): 6½ cups water + ¾ cup sugar</li>
        <li>Light (20%): 5¾ cups water + 1½ cups sugar</li>
        <li>Medium (30%): 5¼ cups water + 2¼ cups sugar</li>
        <li>Heavy (40%): 5 cups water + 3¼ cups sugar</li>
        <li>Very heavy (50%): 4¼ cups water + 4¼ cups sugar</li>
      </ul>`,
  },
  "2-19": {
    title: "Same process as peaches",
    related: "peaches-halved-or-sliced",
    relatedTitle: "Peaches—Halved or Sliced",
    body: `<p>Apricots and nectarines use the peach procedure and the same process times.</p>`,
  },
  "3-5": {
    title: "Acidifying tomatoes",
    related: "general-2",
    relatedTitle: "Tomato quality and acidification",
    body: `<p>Add bottled lemon juice or citric acid to every jar of whole, crushed, or juiced tomatoes: 2 tablespoons lemon juice or ½ teaspoon citric acid per quart; 1 tablespoon lemon juice or ¼ teaspoon citric acid per pint. Add it to the jar before filling. You may add a little sugar to offset the taste. Do not can tomatoes from dead or frost-killed vines.</p>`,
  },
  "3-9": {
    title: "Tomatoes packed in juice",
    related: "tomatoes-whole-or-halved-packed-in-tomato-juice",
    relatedTitle: "Tomatoes—whole or halved (packed in tomato juice)",
    body: `<p>Use the packed-in-juice tomato recipe for this style of pack, including acidification.</p>`,
  },
  "3-10": {
    title: "Tomatillos",
    related: "tomatillos",
    relatedTitle: "Tomatillos",
    body: `<p>Remove the husk, wash well, and follow the tomatillo recipe. They do not need peeling or seeding.</p>`,
  },
  "3-13": {
    title: "Spaghetti sauce with meat",
    related: "spaghetti-sauce-with-meat",
    relatedTitle: "Spaghetti Sauce with Meat",
    body: `<p>This variation uses the spaghetti sauce with meat recipe. Do not thicken with flour or add extra low-acid ingredients.</p>`,
  },
  "3-17": {
    title: "Country Western ketchup",
    related: "country-western-ketchup",
    relatedTitle: "Country Western Ketchup",
    body: `<p>Use the Country Western ketchup recipe for this variation.</p>`,
  },
  "3-18": {
    title: "Blender ketchup",
    related: "blender-ketchup",
    relatedTitle: "Blender Ketchup",
    body: `<p>Use the blender ketchup recipe for this variation.</p>`,
  },
  "3-20": {
    title: "Peeling chile peppers",
    related: "selection-and-preparation-of-ingredients",
    relatedTitle: "Selection and preparation of ingredients",
    body: `<p>Wear gloves. Wash and dry peppers; slit each along one side. Blister skins in a 400°F oven or under a broiler for 6 to 8 minutes, or on a range-top burner covered with heavy wire mesh, until the skins blister. Cover with a damp cloth, cool a few minutes, then peel. Discard seeds and chop. You may swap pepper types, but do not increase the total amount of peppers in a salsa recipe.</p>`,
  },
  "4-6": {
    title: "Baked beans",
    related: "beans-baked",
    relatedTitle: "Beans, Baked",
    body: `<p>Use the baked beans recipe for this variation.</p>`,
  },
  "4-7": {
    title: "Baked beans",
    related: "beans-baked",
    relatedTitle: "Beans, Baked",
    body: `<p>Use the baked beans recipe for this variation.</p>`,
  },
  "4-18": {
    title: "Pumpkins and winter squash",
    related: "pumpkins-and-winter-squash-cubed",
    relatedTitle: "Pumpkins and Winter Squash—Cubed",
    body: `<p>Cube winter squash the same way as pumpkin. Do not mash or puree before canning.</p>`,
  },
  "6-5": {
    title: "Low-temperature pasteurization",
    body: `<p>Use this only when a pickle recipe says you may. It gives a firmer pickle, but the temperature has to stay in a narrow range.</p>
      <p>Stand jars in a canner half-filled with 120–140°F water, then add hot water to 1 inch above the jars. Hold the water at 180–185°F for 30 minutes. Check with a candy or jelly thermometer. Above 185°F the pickles soften. Below 180°F they may spoil.</p>`,
  },
  "6-6": {
    title: "Fermenting containers",
    body: `<p>Use 1 gallon of container space per 5 pounds of vegetables. Food-grade plastic, glass, or a stone crock is fine. Keep cabbage or cucumbers 1 to 2 inches under the brine with a plate weighted by water-filled jars, or a sealed food-grade bag of brine. Do not use garbage bags. Wash the container, plate, and weights in hot soapy water and rinse with very hot water before use.</p>`,
  },
  "7-5": {
    title: "Jam without added pectin",
    related: "making-jam-without-added-pectin",
    relatedTitle: "Making jam without added pectin",
    body: `<p>Cook fruit with sugar until it sheets from a spoon or reaches 220°F at sea level (8°F above the boiling point of water at your altitude).</p>`,
  },
};

function renderHint(hint) {
  const related = hint.related
    ? `<p><a href="#/item/${hint.related}">${esc(hint.relatedTitle || "Open that page")}</a> — stay here if you only needed the note.</p>`
    : "";
  return `<details class="hint"><summary>${esc(hint.title)}</summary><div class="hint-body">${hint.body}${related}</div></details>`;
}

function hintify(text) {
  let t = wrapGlossary(esc(text));
  t = t.replace(
    /(?:\(\s*)?(?:to sterilize jars,\s*)?(?:see|as directed on|as described on|described on)\s+pages?\s+(\d)(?:—|–|&mdash;|[^\d\w])(\d+)(?:\s+to sterilize jars)?\s*\)?/gi,
    (full, a, b) => {
      const hint = HINTS[`${a}-${b}`];
      return hint ? renderHint(hint) : full;
    }
  );
  t = t.replace(/\bon pages?\s+(\d)(?:—|–|[^\d\w])(\d+)/gi, (full, a, b) => {
    const hint = HINTS[`${a}-${b}`];
    return hint ? renderHint(hint) : full;
  });
  return t;
}

const GLOSS_ALIASES = {
  "raw pack": "Raw pack",
  "raw packs": "Raw pack",
  "hot packs": "Hot pack",
  "cold packs": "Cold pack",
  "yeast": "Yeasts",
};

let glossRe = undefined;
let glossPop = null;
let glossAnchor = null;

function glossLookup(word) {
  const key = tidy(word).toLowerCase();
  const canonical = GLOSS_ALIASES[key] || word;
  const needle = tidy(canonical).toLowerCase();
  return (DATA.glossary || []).find((g) => tidy(g.term).toLowerCase() === needle) || null;
}

function glossaryPattern() {
  if (glossRe !== undefined) return glossRe;
  const skip = new Set(["canning"]);
  const phrases = new Set();
  for (const g of DATA.glossary || []) {
    const term = tidy(g.term);
    if (!term || skip.has(term.toLowerCase())) continue;
    phrases.add(term);
  }
  for (const [alias, canonical] of Object.entries(GLOSS_ALIASES)) {
    if (glossLookup(canonical)) phrases.add(alias);
  }
  const terms = [...phrases].sort((a, b) => b.length - a.length);
  if (!terms.length) {
    glossRe = null;
    return null;
  }
  const alt = terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
  glossRe = new RegExp(`\\b(?:${alt})\\b`, "gi");
  return glossRe;
}

function wrapGlossary(escaped) {
  const re = glossaryPattern();
  if (!re) return escaped;
  re.lastIndex = 0;
  return escaped.replace(re, (match) => {
    const entry = glossLookup(match);
    if (!entry) return match;
    return `<button type="button" class="gloss" data-term="${esc(entry.term)}" aria-expanded="false">${match}</button>`;
  });
}

function glossPopover() {
  if (glossPop) return glossPop;
  glossPop = document.createElement("div");
  glossPop.id = "gloss-pop";
  glossPop.className = "gloss-pop";
  glossPop.hidden = true;
  glossPop.setAttribute("role", "tooltip");
  document.body.appendChild(glossPop);
  return glossPop;
}

function hideGloss() {
  if (glossAnchor) glossAnchor.setAttribute("aria-expanded", "false");
  glossAnchor = null;
  if (glossPop) glossPop.hidden = true;
}

function placeGloss(anchor) {
  const pop = glossPopover();
  const box = anchor.getBoundingClientRect();
  pop.style.visibility = "hidden";
  pop.hidden = false;
  const width = pop.offsetWidth;
  const height = pop.offsetHeight;
  let top = box.bottom + 8;
  let left = box.left;
  if (left + width > window.innerWidth - 12) left = window.innerWidth - width - 12;
  if (left < 12) left = 12;
  if (top + height > window.innerHeight - 12) top = Math.max(12, box.top - height - 8);
  pop.style.top = `${top}px`;
  pop.style.left = `${left}px`;
  pop.style.visibility = "visible";
}

function showGloss(anchor) {
  const entry = glossLookup(anchor.dataset.term || anchor.textContent);
  if (!entry) return;
  if (glossAnchor === anchor) {
    hideGloss();
    return;
  }
  hideGloss();
  const pop = glossPopover();
  pop.innerHTML = `<p class="gloss-pop-term">${esc(entry.term)}</p><p>${esc(entry.def)}</p>`;
  anchor.setAttribute("aria-expanded", "true");
  glossAnchor = anchor;
  placeGloss(anchor);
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

function badges(item) {
  if (isHub(item)) return `<span class="badge water">Section</span>`;
  return (item.methods || [])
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

function tidyTableTitle(title) {
  return tidy(title)
    .replace(/\s*Canner Pressure\s*\(PSI\)\s*at Altitudes of\s*$/i, "")
    .replace(/\s*Process Time(?:\s+Time)?\s*at Altitudes of\s*$/i, "")
    .replace(/\s*at Altitudes of\s*$/i, "")
    .trim();
}

function tidyJarCell(cell) {
  const key = tidy(cell).toLowerCase();
  if (/^pints? or$/.test(key) || /^pints? and or$/.test(key) || /^or quarts?$/.test(key)) {
    return "Pints or quarts";
  }
  if (/^half-pints? or$/.test(key)) return "Half-pints or pints";
  return cell;
}

function renderTable(table, elev) {
  const cols = table.columns || [];
  const hit = columnHit(cols, elev);
  const jarCol = cols.findIndex((c) => /jar size/i.test(c));
  const head = cols.map((c, i) => `<th class="${i === hit ? "hit" : ""}">${esc(c)}</th>`).join("");
  const body = (table.rows || [])
    .map((row) => {
      if (row && row.group) {
        return `<tr class="group"><td colspan="${Math.max(cols.length, 1)}">${esc(row.group)}</td></tr>`;
      }
      const cells = (Array.isArray(row) ? row : [])
        .map((cell, i) => {
          const text = i === jarCol ? tidyJarCell(cell) : cell;
          return `<td class="${i === hit ? "hit" : ""}">${esc(text)}</td>`;
        })
        .join("");
      return `<tr>${cells}</tr>`;
    })
    .join("");
  return `
    <h2 class="sec">${esc(tidyTableTitle(table.title))}</h2>
    <div class="table-wrap">
      <table class="process"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>
    </div>`;
}

function highlightDock(name) {
  document.querySelectorAll(".dock a").forEach((a) => {
    a.classList.toggle("on", a.dataset.nav === name);
  });
  favBtn.hidden = true;
}

function listMeta(item) {
  const g = DATA.guides.find((x) => x.id === item.guide);
  const y = tidy(item.yield || "");
  const bits = [g?.short || g?.title || ""];
  if (item.blurb) bits.push(item.blurb);
  else if (y && y.length <= 72) bits.push(y);
  if (isHub(item)) bits.push("recipe list");
  return bits.filter(Boolean).join(" · ");
}

function itemLink(r) {
  return `<a class="row" href="#/item/${r.id}">
    <div class="row-text">
      <h3>${esc(r.title)}</h3>
      <p class="meta">${esc(listMeta(r))}</p>
    </div>
    <div class="badges">${badges(r)}</div>
  </a>`;
}

function relatedBlock(item) {
  const ids = [...(item.children || []), ...(item.related || [])];
  const seen = new Set();
  const recs = [];
  for (const id of ids) {
    if (seen.has(id)) continue;
    seen.add(id);
    const it = findItem(id);
    if (it && !isHidden(it)) recs.push(it);
  }
  recs.sort(byTitle);
  if (!recs.length) return "";
  let heading = "Related";
  if (isHub(item) || (item.children || []).length) heading = "Recipes in this section";
  else if (!(item.ingredients || []).length && (item.steps || []).length <= 3) heading = "Use this recipe";
  return `<h2 class="sec">${heading}</h2><div class="grid">${recs.map(itemLink).join("")}</div>`;
}

function homePage() {
  highlightDock("home");
  const recent = (JSON.parse(localStorage.getItem("canning-recent") || "[]") || [])
    .map((id) => findItem(id))
    .filter(Boolean)
    .slice(0, 5);
  const favs = favorites()
    .map((id) => findItem(id))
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
  const items = DATA.items.filter((it) => it.guide === guide.id && !isHidden(it));
  let rec = items.filter(recipeLike);
  let arts = items.filter((i) => !recipeLike(i));
  if (guide.id >= 2) {
    rec = rec.slice().sort(byTitle);
    arts = arts.slice().sort(byTitle);
  }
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
  const item = findItem(id);
  if (!item) return homePage();
  remember(id);
  const guide = DATA.guides.find((g) => g.id === item.guide);
  const elev = altitude();
  highlightDock(item.kind === "recipe" || item.listed ? "index" : "home");
  favBtn.hidden = false;
  favBtn.textContent = isFav(id) ? "★" : "☆";
  favBtn.onclick = () => {
    toggleFav(id);
    favBtn.textContent = isFav(id) ? "★" : "☆";
  };

  if (item.kind === "article") {
    const blocks = (item.blocks || [])
      .map((b) => {
        if (b.type === "h2") return `<h2 class="sec">${esc(b.text)}</h2>`;
        if (b.type === "caution") return `<div class="alert">${hintify(b.text)}</div>`;
        if (b.type === "list") return `<li>${hintify(b.text)}</li>`;
        return `<p>${hintify(b.text)}</p>`;
      })
      .join("");
    const kicker = item.kicker ? `<p class="lede">${esc(item.kicker)}</p>` : "";
    main.innerHTML = `
      <p class="crumbs"><a href="#/">Home</a> / <a href="#/guide/${item.guide}">${esc(guide?.title || "")}</a></p>
      <article>
        <h1>${esc(item.title)}</h1>
        ${kicker}
        ${blocks}
        ${relatedBlock(item)}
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
    .map(([k, v]) => `<div class="fact"><dt>${esc(k)}</dt><dd>${hintify(v)}</dd></div>`)
    .join("");

  const steps = item.steps?.length
    ? `<ol class="steps">${item.steps
        .map(
          (s) =>
            `<li>${s.label ? `<span class="step-label">${hintify(s.label)}</span>` : ""}${hintify(s.text)}</li>`
        )
        .join("")}</ol>`
    : (item.procedure || []).map((p) => `<p>${hintify(p)}</p>`).join("");

  const notes = (item.notes || []).map((n) => `<p>${hintify(n)}</p>`).join("");
  const kicker = item.kicker ? `<p class="lede">${esc(item.kicker)}</p>` : "";
  const stub = !(item.ingredients || []).length && (item.steps || []).length <= 3;
  const related = relatedBlock(item);
  const times = (item.tables || []).length
    ? `<p class="meta">Times highlighted for <strong>${elev.toLocaleString()} ft</strong> (${bandFor(elev)}). <a href="#/tools">Change altitude</a></p>`
    : "";

  main.innerHTML = `
    <p class="crumbs"><a href="#/index">Index</a> / <a href="#/guide/${item.guide}">${esc(guide?.title || "")}</a></p>
    <article class="recipe">
      <div class="badges">${badges(item)}</div>
      <h1>${esc(item.title)}</h1>
      ${kicker}
      ${stub ? related : ""}
      ${(item.intro || []).map((p) => `<p class="lede">${hintify(p)}</p>`).join("")}
      ${facts ? `<dl class="facts">${facts}</dl>` : ""}
      ${
        item.ingredients?.length
          ? `<h2 class="sec">Ingredients</h2><ul class="ingredients">${item.ingredients
              .map((x) => `<li>${hintify(x)}</li>`)
              .join("")}</ul>`
          : ""
      }
      ${(item.cautions || []).map((c) => `<div class="alert">${hintify(c)}</div>`).join("")}
      ${steps ? `<h2 class="sec">Procedure</h2>${steps}` : ""}
      ${notes ? `<h2 class="sec">Notes</h2>${notes}` : ""}
      ${stub ? "" : related}
      ${(item.tables || []).map((t) => renderTable(t, elev)).join("")}
      ${times}
    </article>`;
}

function indexPage() {
  highlightDock("index");
  const list = recipes().slice().sort(byTitle);
  const letters = [...new Set(list.map((r) => tidy(r.title)[0].toUpperCase()))];
  let html = `<section class="hero"><h1>Recipe index</h1><p>${list.length} USDA recipes, A to Z.</p></section>
    <div class="letter-jump">${letters.map((L) => `<button type="button" data-letter="${L}">${L}</button>`).join("")}</div>`;
  let current = "";
  for (const r of list) {
    const L = tidy(r.title)[0].toUpperCase();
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
      <input id="sq" type="search" placeholder="Peaches, salsa, headspace…" value="${esc(preset || "")}" enterkeyhint="search" autocomplete="off">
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
    const tools = kitchenSearchHits(needle);
    const hits = DATA.items.filter(
      (it) => !isHidden(it) && `${it.title} ${it.search || ""}`.toLowerCase().includes(needle)
    );
    const toolRows = tools
      .map(
        (t) => `<a class="row" href="${t.href}">
        <div class="row-text"><h3>${esc(t.title)}</h3><p class="meta">${esc(t.meta)}</p></div>
        <div class="badges"><span class="badge water">Tool</span></div>
      </a>`
      )
      .join("");
    const n = tools.length + hits.length;
    results.innerHTML = `<p class="meta">${n} match${n === 1 ? "" : "es"}</p><div class="grid">${toolRows}${hits
      .slice(0, 80)
      .map(itemLink)
      .join("")}</div>`;
  };
  main.querySelector("#sform").addEventListener("submit", (e) => {
    e.preventDefault();
    const q = input.value.trim();
    const next = q ? `#/search?q=${encodeURIComponent(q)}` : "#/search";
    if (location.hash !== next) location.hash = next;
  });
  input.addEventListener("input", () => run(input.value));
  main.querySelectorAll(".chip").forEach((c) =>
    c.addEventListener("click", () => {
      input.value = c.dataset.q;
      run(input.value);
      const next = `#/search?q=${encodeURIComponent(c.dataset.q)}`;
      if (location.hash !== next) location.hash = next;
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

const TIMER_DEFAULT = 20 * 60;
let timerLeft = TIMER_DEFAULT;
let timerEnds = 0;
let timerTick = null;
let timerRunning = false;
let timerDone = false;
let timerPaused = false;
const pageTitle = document.title;

function fmtTime(secs) {
  const s = Math.max(0, secs);
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

function timerSeconds() {
  if (timerRunning && timerEnds) return Math.max(0, Math.round((timerEnds - Date.now()) / 1000));
  return timerLeft;
}

function minutesToSeconds(raw) {
  const n = Number(raw);
  if (!Number.isFinite(n) || n <= 0) return TIMER_DEFAULT;
  return Math.max(1, Math.round(n * 60));
}

function paintTimer() {
  const wrap = document.getElementById("timer-float");
  const secs = timerSeconds();
  const clock = fmtTime(secs);
  const live = document.getElementById("timer-chip-time");
  const display = document.getElementById("timer-display");
  const start = document.getElementById("timer-start");
  const status = document.getElementById("timer-status");
  const chip = document.getElementById("timer-chip");
  const label = document.getElementById("timer-chip-label");
  if (!wrap || !live) return;
  live.textContent = clock;
  if (display) display.textContent = clock;
  wrap.classList.toggle("running", timerRunning);
  wrap.classList.toggle("done", timerDone);
  if (start) start.textContent = timerRunning ? "Pause" : "Start";
  if (label) {
    label.textContent = timerDone ? "Done" : timerRunning ? "Left" : timerPaused ? "Paused" : "Timer";
  }
  if (status) {
    status.textContent = timerDone
      ? "Time's up — check the canner"
      : timerRunning
        ? "Running"
        : timerPaused
          ? "Paused"
          : "Process timer";
  }
  if (chip) {
    chip.setAttribute("aria-expanded", wrap.classList.contains("open") ? "true" : "false");
    chip.setAttribute(
      "aria-label",
      timerDone ? `Timer finished, ${clock}` : `Process timer ${clock}`
    );
  }
  if (live) live.setAttribute("aria-live", timerDone ? "assertive" : "polite");
}

let timerAudio = null;

function ensureTimerAudio() {
  try {
    if (!timerAudio) timerAudio = new AudioContext();
    if (timerAudio.state === "suspended") timerAudio.resume();
  } catch (_) {}
  return timerAudio;
}

function beepTimer() {
  const ctx = ensureTimerAudio();
  if (!ctx) return;
  try {
    [0, 0.18, 0.36, 0.72, 0.9, 1.08, 1.44, 1.62].forEach((delay, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "square";
      osc.frequency.value = i % 2 === 0 ? 880 : 1320;
      osc.connect(gain);
      gain.connect(ctx.destination);
      const t = ctx.currentTime + delay;
      osc.start(t);
      gain.gain.setValueAtTime(0.22, t);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.16);
      osc.stop(t + 0.18);
    });
  } catch (_) {}
}

let alarmLoop = null;
let alarmTitleTick = null;

function stopAlarmNoise() {
  if (alarmLoop) {
    clearInterval(alarmLoop);
    alarmLoop = null;
  }
  if (alarmTitleTick) {
    clearInterval(alarmTitleTick);
    alarmTitleTick = null;
  }
}

function hideTimerAlarm() {
  stopAlarmNoise();
  const alarm = document.getElementById("timer-alarm");
  if (alarm) alarm.hidden = true;
  document.title = timerDone ? "Time's up — CanCan" : pageTitle;
}

function showTimerAlarm() {
  const alarm = document.getElementById("timer-alarm");
  if (alarm) alarm.hidden = false;
  document.getElementById("timer-alarm-ok")?.focus();
  stopAlarmNoise();
  beepTimer();
  alarmLoop = setInterval(beepTimer, 1700);
  let on = true;
  alarmTitleTick = setInterval(() => {
    document.title = on ? "Time's up — CanCan" : "Check the canner";
    on = !on;
  }, 700);
  try {
    navigator.vibrate?.([400, 100, 400, 100, 700, 160, 900]);
  } catch (_) {}
}

function stopTimerLoop() {
  if (timerTick) {
    clearInterval(timerTick);
    timerTick = null;
  }
}

function onTimerDone() {
  timerRunning = false;
  timerLeft = 0;
  timerEnds = 0;
  timerDone = true;
  timerPaused = false;
  stopTimerLoop();
  document.getElementById("timer-float")?.classList.add("open", "done");
  document.title = "Time's up — CanCan";
  paintTimer();
  showTimerAlarm();
  if (typeof Notification !== "undefined" && Notification.permission === "granted") {
    try {
      new Notification("CanCan timer", { body: "Process time is up. Check the canner.", tag: "cancan-timer" });
    } catch (_) {}
  }
}

function startTimerLoop() {
  stopTimerLoop();
  timerTick = setInterval(() => {
    if (!timerRunning) return;
    if (timerSeconds() <= 0) onTimerDone();
    else paintTimer();
  }, 200);
}

function bindTimer() {
  const wrap = document.getElementById("timer-float");
  const chip = document.getElementById("timer-chip");
  const mins = document.getElementById("timer-mins");
  const start = document.getElementById("timer-start");
  const reset = document.getElementById("timer-reset");
  const alarmOk = document.getElementById("timer-alarm-ok");
  if (!wrap || !chip || !mins || !start || !reset) return;
  wrap.addEventListener("click", (e) => e.stopPropagation());
  chip.addEventListener("click", () => {
    wrap.classList.toggle("open");
    paintTimer();
  });
  document.addEventListener("click", () => {
    if (!timerDone) wrap.classList.remove("open");
  });
  start.addEventListener("click", () => {
    if (timerRunning) {
      timerLeft = timerSeconds();
      timerRunning = false;
      timerPaused = true;
      timerEnds = 0;
      stopTimerLoop();
      paintTimer();
      return;
    }
    ensureTimerAudio();
    if (typeof Notification !== "undefined" && Notification.permission === "default") {
      Notification.requestPermission().catch(() => {});
    }
    if (!timerPaused) timerLeft = minutesToSeconds(mins.value);
    timerEnds = Date.now() + timerLeft * 1000;
    timerRunning = true;
    timerDone = false;
    timerPaused = false;
    wrap.classList.remove("done");
    hideTimerAlarm();
    document.title = pageTitle;
    startTimerLoop();
    paintTimer();
  });
  reset.addEventListener("click", () => {
    timerRunning = false;
    timerDone = false;
    timerPaused = false;
    timerLeft = minutesToSeconds(mins.value);
    timerEnds = 0;
    stopTimerLoop();
    wrap.classList.remove("done");
    hideTimerAlarm();
    document.title = pageTitle;
    paintTimer();
  });
  mins.addEventListener("input", () => {
    if (!timerRunning && !timerDone && !timerPaused) {
      timerLeft = minutesToSeconds(mins.value);
      paintTimer();
    }
  });
  alarmOk?.addEventListener("click", () => {
    hideTimerAlarm();
  });
  paintTimer();
}

const KITCHEN = window.CANNING_KITCHEN || { problems: [], produce: [], sources: "" };
const PROBLEM_CATS = [
  ["all", "All"],
  ["seal", "Seals"],
  ["liquid", "Liquid"],
  ["color", "Color"],
  ["spoilage", "Spoilage"],
];

function kitchenCite() {
  return `<p class="meta">${esc(KITCHEN.sources)}</p>`;
}

function kitchenSearchHits(needle) {
  const out = [];
  const seen = new Set();
  const add = (t) => {
    if (seen.has(t.href + t.title)) return;
    seen.add(t.href + t.title);
    out.push(t);
  };
  const tools = [
    {
      title: "Problem solver",
      href: "#/tools/problems",
      meta: "Seals, liquid loss, color, spoilage",
      hay: "problem solver seal lid buckle siphon liquid dark spoilage botulism rust spots",
    },
    {
      title: "How much produce",
      href: "#/tools/produce",
      meta: "Pounds in, cups after you prep",
      hay: "produce purchase yield cups pounds shopping fruit vegetable how much buy",
    },
  ];
  for (const t of tools) {
    if (`${t.title} ${t.hay}`.toLowerCase().includes(needle)) add(t);
  }
  for (const p of KITCHEN.problems || []) {
    if (`${p.title} ${p.see} ${(p.why || []).join(" ")}`.toLowerCase().includes(needle)) {
      add({ title: p.title, href: "#/tools/problems", meta: "Problem solver" });
    }
  }
  for (const it of KITCHEN.produce || []) {
    if (`${it.name} ${it.prep} ${it.buy}`.toLowerCase().includes(needle)) {
      add({
        title: it.name,
        href: `#/tools/produce?q=${encodeURIComponent(it.name)}`,
        meta: `${it.buy} → ${yieldLabel(it, 1)}`,
      });
    }
  }
  return out;
}

function fracCups(n) {
  const whole = Math.floor(n + 1e-9);
  let frac = Math.round((n - whole) * 4) / 4;
  if (frac >= 1) {
    return String(whole + 1);
  }
  const bits = [];
  if (whole) bits.push(String(whole));
  if (frac === 0.25) bits.push("¼");
  else if (frac === 0.5) bits.push("½");
  else if (frac === 0.75) bits.push("¾");
  else if (frac) bits.push(String(frac).replace(/^0/, ""));
  return bits.join(" ") || "0";
}

function yieldLabel(item, scale) {
  if (item.tbsp) {
    const a = item.tbsp * scale;
    const b = (item.tbspMax || item.tbsp) * scale;
    if (b > a + 0.05) return `${fracCups(a)}–${fracCups(b)} Tbsp`;
    return `${fracCups(a)} Tbsp`;
  }
  const a = item.cups * scale;
  const b = (item.cupsMax || item.cups) * scale;
  if (b > a + 0.05) return `${fracCups(a)}–${fracCups(b)} cups`;
  return `${fracCups(a)} cups`;
}

function problemsPage(params) {
  highlightDock("tools");
  const cat = params.get("cat") || "all";
  const rows = (KITCHEN.problems || []).filter((p) => cat === "all" || p.cat === cat);
  main.innerHTML = `
    <p class="crumbs"><a href="#/tools">Tools</a></p>
    <section class="hero">
      <h1>Problem solver</h1>
      <p>What went wrong in the jar — seals, liquid, color, and spoilage. If low-acid food looks wrong, do not taste it.</p>
    </section>
    <div class="chips">
      ${PROBLEM_CATS.map(
        ([id, label]) =>
          `<a class="chip ${id === cat ? "on" : ""}" href="#/tools/problems${id === "all" ? "" : `?cat=${id}`}">${label}</a>`
      ).join("")}
    </div>
    ${rows
      .map((p) => {
        const links = (p.links || [])
          .map(([id, title]) => `<a class="row" href="#/item/${id}"><div class="row-text"><h3>${esc(title)}</h3></div></a>`)
          .join("");
        return `<details class="solver ${p.danger ? "danger" : ""}">
          <summary>${esc(p.title)}${p.danger ? '<span class="badge pressure">Caution</span>' : ""}</summary>
          <div class="solver-body">
            <h3>What you see</h3>
            <p>${esc(p.see)}</p>
            <h3>Likely why</h3>
            <ul>${p.why.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
            <h3>What to do</h3>
            <ul>${p.do.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
            ${links ? `<h3>In this guide</h3><div class="solver-links">${links}</div>` : ""}
          </div>
        </details>`;
      })
      .join("")}
    ${kitchenCite()}`;
}

function producePage(params) {
  highlightDock("tools");
  const group = params.get("g") || "all";
  const qRaw = params.get("q") || "";
  const q = tidy(qRaw).toLowerCase();
  const list = (KITCHEN.produce || []).filter((it) => {
    if (group !== "all" && it.group !== group) return false;
    if (q && !`${it.name} ${it.prep} ${it.buy}`.toLowerCase().includes(q)) return false;
    return true;
  });
  const phash = (g) => {
    const bits = [];
    if (g !== "all") bits.push(`g=${g}`);
    if (qRaw) bits.push(`q=${encodeURIComponent(qRaw)}`);
    return `#/tools/produce${bits.length ? `?${bits.join("&")}` : ""}`;
  };
  main.innerHTML = `
    <p class="crumbs"><a href="#/tools">Tools</a></p>
    <section class="hero">
      <h1>How much produce</h1>
      <p>Average cups after prep. Buy a little extra — size and trim change the yield.</p>
    </section>
    <form class="search-box" id="pform">
      <input id="pq" type="search" placeholder="Tomato, berry, pepper…" value="${esc(qRaw)}" enterkeyhint="search" autocomplete="off">
    </form>
    <div class="chips">
      <a class="chip ${group === "all" ? "on" : ""}" href="${phash("all")}">All</a>
      <a class="chip ${group === "veg" ? "on" : ""}" href="${phash("veg")}">Vegetables</a>
      <a class="chip ${group === "fruit" ? "on" : ""}" href="${phash("fruit")}">Fruit</a>
    </div>
    <p class="meta">${list.length} item${list.length === 1 ? "" : "s"}</p>
    <div id="produce-list"></div>
    ${kitchenCite()}`;
  const box = main.querySelector("#produce-list");
  if (!list.length) {
    box.innerHTML = "<p class='meta'>No matches. Try a shorter name.</p>";
  } else {
    box.innerHTML = list
      .map((it, i) => {
      const byEach = Boolean(it.each);
      const field = byEach ? "How many of that unit" : "Pounds bought";
      const start = byEach ? it.each : it.lb;
      return `<div class="panel yield-card">
        <h3>${esc(it.name)}</h3>
        <p class="meta">${esc(it.buy)} · ${esc(it.prep)} → ${esc(yieldLabel(it, 1))}</p>
        <div class="yield-math">
          <label class="field" for="p-${i}">${esc(field)}</label>
          <input id="p-${i}" type="number" min="0.25" step="0.25" value="${start}" inputmode="decimal" data-i="${i}">
          <p class="yield-out" id="o-${i}">${esc(yieldLabel(it, 1))}</p>
          <p class="meta" id="r-${i}"></p>
        </div>
      </div>`;
    })
    .join("");
  box.querySelectorAll("input").forEach((inp) => {
    const run = () => {
      const it = list[Number(inp.dataset.i)];
      const n = Number(inp.value);
      if (!it || !(n > 0)) return;
      const base = it.each || it.lb || 1;
      const scale = n / base;
      box.querySelector(`#o-${inp.dataset.i}`).textContent = yieldLabel(it, scale);
      const rev = box.querySelector(`#r-${inp.dataset.i}`);
      if (it.cups && !it.tbsp) {
        const need = 4;
        const mid = ((it.cupsMax || it.cups) + it.cups) / 2;
        const buy = need / (mid / base);
        const unit = it.each ? "of that unit" : "lb";
        rev.textContent = `For 4 cups prepared, plan on about ${fracCups(buy)} ${unit}.`;
      } else rev.textContent = "";
    };
    inp.addEventListener("input", run);
    run();
  });
  }
  main.querySelector("#pform").addEventListener("submit", (e) => {
    e.preventDefault();
    const nextQ = main.querySelector("#pq").value.trim();
    const bits = [];
    if (group !== "all") bits.push(`g=${group}`);
    if (nextQ) bits.push(`q=${encodeURIComponent(nextQ)}`);
    location.hash = `#/tools/produce${bits.length ? `?${bits.join("&")}` : ""}`;
  });
}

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
    <div class="grid">
      <a class="card" href="#/tools/problems">
        <div class="kicker">Troubleshoot</div>
        <h2>Problem solver</h2>
        <p class="meta">Seals, liquid loss, color, and spoilage.</p>
      </a>
      <a class="card" href="#/tools/produce">
        <div class="kicker">Shopping</div>
        <h2>How much produce</h2>
        <p class="meta">Pounds in, cups after you prep.</p>
      </a>
    </div>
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
      <p class="meta">Use the timer chip on any page. Hover or tap it to set minutes, then keep cooking while it runs.</p>
    </div>
    <div class="panel">
      <h2>Usual headspace</h2>
      <ul class="headspace-list">
        <li>Fruit and tomatoes: ½ inch</li>
        <li>Jams and jellies: ¼ inch</li>
        <li>Vegetables, meats, poultry: 1 inch</li>
        <li>Always use the recipe if it differs.</li>
      </ul>
    </div>`;
  const alt = main.querySelector("#alt");
  alt.addEventListener("change", () => saveAltitude(alt.value, true));
  main.querySelector("#redetect").addEventListener("click", async () => {
    localStorage.removeItem("canning-altitude-manual");
    main.querySelector("#alt-status").textContent = "Looking up elevation…";
    await detectAltitude(true);
    toolsPage();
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
  hideGloss();
  rememberHash();
  updateBackBtn();
  const { parts, params } = parseHash();
  const head = parts[0];
  if (!head) return homePage();
  if (head === "guide") return guidePage(parts[1]);
  if (head === "item") return itemPage(parts[1]);
  if (head === "index") return indexPage();
  if (head === "search") return searchPage(params.get("q") || "");
  if (head === "glossary") return glossaryPage();
  if (head === "tools") {
    if (parts[1] === "problems") return problemsPage(params);
    if (parts[1] === "produce") return producePage(params);
    return toolsPage();
  }
  homePage();
}

backBtn.addEventListener("click", goBack);
window.addEventListener("hashchange", route);
document.addEventListener("click", (e) => {
  const btn = e.target.closest(".gloss");
  if (btn) {
    e.preventDefault();
    showGloss(btn);
    return;
  }
  if (glossPop && !glossPop.hidden && !glossPop.contains(e.target)) hideGloss();
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  hideGloss();
  const alarm = document.getElementById("timer-alarm");
  if (alarm && !alarm.hidden) {
    hideTimerAlarm();
    return;
  }
  const wrap = document.getElementById("timer-float");
  if (wrap && !timerDone) wrap.classList.remove("open");
});
window.addEventListener("scroll", hideGloss, { passive: true });
window.addEventListener("resize", hideGloss);
if (!DATA) {
  main.innerHTML = `<div class="alert">Guide data failed to load.</div>`;
} else {
  bindTimer();
  detectAltitude(false).finally(route);
}

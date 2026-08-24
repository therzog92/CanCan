"""Clean titles, split procedures into steps, structure glossary, write docs/data.js."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "app" / "data.json"
if not SRC.exists():
    SRC = ROOT / "docs" / "data.json"
OUT_JSON = ROOT / "docs" / "data.json"
OUT_JS = ROOT / "docs" / "data.js"

GLOSSARY_TERMS = [
    "Acid foods",
    "Altitude",
    "Ascorbic acid",
    "Bacteria",
    "Blancher",
    "Boiling-water canner",
    "Botulism",
    "Canning salt",
    "Canning",
    "Citric acid",
    "Cold pack",
    "Enzymes",
    "Exhausting",
    "Fermentation",
    "Headspace",
    "Hermetic seal",
    "Hot pack",
    "Low-acid foods",
    "Microorganisms",
    "Mold",
    "Open-kettle canning",
    "Pasteurization",
    "pH",
    "Pickling salt",
    "Pressure canner",
    "Raw pack",
    "Spice bag",
    "Style of pack",
    "Vacuum",
    "Yeasts",
    "Yeast",
]

PACK_SPLIT = re.compile(
    r"(?:(?<=^)|(?<=[.!?]\s))(?=(?:Hot pack|Raw pack|Hot Pack|Raw Pack)\b)",
    re.I,
)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"“])")


def fix_text(s: str) -> str:
    if not s:
        return s
    s = s.replace("\ufffd", "'")
    s = s.replace("\x91", "'").replace("\x92", "'")
    s = s.replace("\u0091", "'").replace("\u0092", "'")
    s = s.replace("\x96", "–").replace("\x97", "—")
    s = s.replace("\u0096", "–").replace("\u0097", "—")
    # broken possessives from PDF: Safety—s / Safety s
    s = re.sub(r"([A-Za-z])[—–\-']s\b", r"\1's", s)
    s = re.sub(r"([A-Za-z])�s\b", r"\1's", s)
    s = re.sub(r"(?<![A-Za-z])ish\b", "fish", s)
    s = re.sub(r"\bins,", "fins,", s)
    s = re.sub(r"f+irm packing", "firm packing", s)
    s = re.sub(r"\birm\b", "firm", s)
    s = s.replace("ilets", "fillets")
    s = s.replace("ifinished", "finished")
    s = s.replace("diferent", "different")
    s = s.replace("peel the recipes", "peel the peppers")
    s = s.replace("1or ", "1- or ")
    s = s.replace("ffirmly", "firmly")
    s = s.replace("fflavorful", "flavorful")
    s = s.replace("speciic", "specific")
    s = re.sub(r"\bofer\b", "offer", s)
    s = re.sub(r"\billing\b", "filling", s)
    s = re.sub(r"\blour\b", "flour", s)
    s = s.replace("lowerets", "florets")
    s = s.replace("pepper lakes", "pepper flakes")
    s = s.replace("well-illed", "well-filled")
    s = re.sub(r"\billed\b", "filled", s)
    s = re.sub(r"\binely\b", "finely", s)
    s = re.sub(r"\bingerhot", "fingerhot", s)
    s = re.sub(r"\blesh\b", "flesh", s)
    s = s.replace("tips that it into", "tips that fit into")
    s = s.replace("500milligram", "500-milligram")
    s = s.replace("heatprocessing", "heat-processing")
    s = s.replace("pintand ", "pint- and ")
    s = s.replace("quality-within", "quality, within")
    s = re.sub(r"\b6 inch-square\b", "6-inch-square", s)
    s = re.sub(r"\b1[—–-]1 tsp\b", "1-1/2 tsp", s)
    s = re.sub(r"\b(\d+)to\s+", r"\1 to ", s)
    s = re.sub(r"(\d+)quart\b", r"\1-quart", s)
    s = re.sub(r"page\s+(\d)[^\d\s](\d{1,2})", r"page \1-\2", s, flags=re.I)
    s = re.sub(r"\bTrim of\b", "Trim off", s)
    s = re.sub(r"\btrim of\b", "trim off", s)
    s = re.sub(r"\bslip of\b", "slip off", s)
    s = re.sub(r"\bPeel of\b", "Peel off", s)
    s = re.sub(r"\bpeel of\b", "peel off", s)
    s = re.sub(r"\bill hot\b", "fill hot", s)
    s = re.sub(r"\bill into\b", "fill into", s)
    s = re.sub(r"and ill ", "and fill ", s)
    s = re.sub(r"\birmer\b", "firmer", s)
    s = re.sub(r"\bibrous\b", "fibrous", s)
    s = s.replace("sealing are of", "sealing area of")
    s = s.replace("USDA staf ", "USDA staff ")
    s = s.replace("Cool briely", "Cool briefly")
    s = s.replace("in bases", "fin bases")
    s = s.replace("afects", "affects")
    s = s.replace("strong-lavored", "strong-flavored")
    s = s.replace("rockish", "rockfish")
    s = s.replace("latish", "flatfish")
    s = s.replace("lounder", "flounder")
    s = s.replace("Don—t", "Don't")
    s = s.replace("powered dry mustard", "powdered dry mustard")
    s = re.sub(r"\bwill it\b", "will fit", s)
    s = re.sub(r"\birst\b", "first", s)
    return re.sub(r"\s+", " ", s).strip()


def stitch_paragraphs(paras: list[str]) -> list[str]:
    out: list[str] = []
    for para in paras or []:
        para = fix_text(para)
        if not para:
            continue
        if out and (
            re.search(r"\breaches$", out[-1], re.I)
            or (para[:1].islower() and not re.match(r"^(hot pack|raw pack)\b", para, re.I))
        ):
            out[-1] = out[-1] + " " + para
        else:
            out.append(para)
    return out


def rebuild_search(it: dict) -> None:
    parts = [it.get("title") or ""]
    for key in ("quantity", "quality", "yield", "kicker", "blurb"):
        if it.get(key):
            parts.append(str(it[key]))
    for key in ("ingredients", "intro", "cautions", "notes", "procedure"):
        parts.extend(it.get(key) or [])
    for b in it.get("blocks") or []:
        parts.append(b.get("text") or "")
    for s in it.get("steps") or []:
        parts.append(s.get("text") or "")
    it["search"] = re.sub(r"\s+", " ", " ".join(p for p in parts if p)).strip()


def fix_title(title: str) -> str:
    t = fix_text(title)
    t = re.sub(r"\bIii\b", "III", t)
    t = re.sub(r"\bIi\b", "II", t)
    t = re.sub(r"\bIv\b", "IV", t)
    # leftover all-caps titles
    letters = [c for c in t if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:
        t = title_case_keep_roman(t)
    t = t.replace("For Safety s Sake", "For Safety's Sake")
    t = t.replace("For Safety's Sake", "For Safety's Sake")
    if re.search(r"Safety.s Sake", t):
        t = "For Safety's Sake"
    return t


def title_case_keep_roman(s: str) -> str:
    small = {"and", "or", "of", "in", "a", "an", "the", "to", "for", "with", "without", "using"}
    roman = {"ii", "iii", "iv", "v"}
    parts = re.split(r"([—\-/() ]+)", s)
    out = []
    first = True
    for p in parts:
        if not p or re.fullmatch(r"[—\-/() ]+", p):
            out.append(p)
            continue
        low = p.lower()
        if low in roman:
            out.append(low.upper())
        elif first or low not in small:
            out.append(p[:1].upper() + p[1:].lower())
        else:
            out.append(low)
        first = False
    return "".join(out)


def split_sentences(text: str) -> list[str]:
    text = fix_text(text)
    if not text:
        return []
    parts = SENTENCE_SPLIT.split(text)
    merged: list[str] = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if merged and not re.match(r"^(Caution|Warning)\b", part, re.I) and (
            len(merged[-1]) < 55
            or merged[-1].endswith(("e.g.", "U.S.", "pH", "qt.", "pt."))
            or re.search(r"\b(?:see page|see p\.)\s*$", merged[-1], re.I)
        ):
            merged[-1] = merged[-1] + " " + part
        else:
            merged.append(part)
    return merged


def procedure_steps(paragraphs: list[str]) -> list[dict]:
    steps: list[dict] = []
    for para in paragraphs or []:
        para = fix_text(para)
        if not para:
            continue
        if re.match(r"^Caution\b", para, re.I):
            m = re.match(
                r"^(Caution\b.*?(?:eyes|face)\.)\s*(.*)$",
                para,
                flags=re.I | re.S,
            )
            if not m:
                m = re.match(
                    r"^Caution\s*:?\s*([^.!?]+[.!?])\s*(.*)$",
                    para,
                    flags=re.I | re.S,
                )
            if m:
                steps.append({"kind": "caution", "text": re.sub(r"^Caution\s*:\s*", "", m.group(1), flags=re.I)})
                para = (m.group(2) or "").strip()
                if not para:
                    continue
            else:
                steps.append({"kind": "caution", "text": re.sub(r"^Caution\s*:\s*", "", para, flags=re.I)})
                continue
        chunks = [c.strip() for c in PACK_SPLIT.split(para) if c.strip()]
        if not chunks:
            chunks = [para]
        for chunk in chunks:
            label = None
            m = re.match(r"^(Hot pack|Raw pack)\s*[—:\-–]*\s*(.*)$", chunk, re.I)
            if m:
                label = m.group(1).title().replace("Pack", "pack")
                chunk = m.group(2).strip() or chunk
            for sent in split_sentences(chunk) or [chunk]:
                low = sent.lower()
                if low.startswith("caution") or low.startswith("warning"):
                    steps.append({"kind": "caution", "text": re.sub(r"^(Caution|Warning)\s*:\s*", "", sent, flags=re.I)})
                else:
                    steps.append({"kind": "step", "label": label, "text": sent})
                    label = None  # only first sentence of that pack keeps the label
    # drop duplicate empties
    out = []
    seen = set()
    for st in steps:
        key = st["text"]
        if key in seen:
            continue
        seen.add(key)
        out.append(st)
    return out


def parse_glossary(blocks: list[dict]) -> list[dict]:
    terms = sorted(GLOSSARY_TERMS, key=len, reverse=True)
    entries = []
    for b in blocks or []:
        text = fix_text(b.get("text") or "")
        if not text:
            continue
        matched = None
        for term in terms:
            if text.lower().startswith(term.lower()):
                rest = text[len(term) :].strip()
                matched = (term, rest)
                break
        if not matched:
            m = re.match(r"^([A-Z][A-Za-z\-]+(?:\s+[a-zA-Z\-]+){0,3})\s+([A-Z].+)$", text)
            if m:
                matched = (m.group(1), m.group(2))
        if matched:
            entries.append({"term": matched[0], "def": matched[1]})
    # de-dupe by term
    uniq = {}
    for e in entries:
        uniq.setdefault(e["term"].lower(), e)
    return list(uniq.values())


PICKLED_ASPARAGUS_INGS = [
    "For 6 wide-mouth pint jars:",
    "10 lbs asparagus",
    "6 large garlic cloves",
    "4-1/2 cups water",
    "4-1/2 cups white distilled vinegar (5%)",
    "6 small hot peppers (optional)",
    "1/2 cup canning salt",
    "3 tsp dill seed",
    "For 7 twelve-ounce jars:",
    "7 lbs asparagus",
    "7 large garlic cloves",
    "3 cups water",
    "3 cups white distilled vinegar (5%)",
    "7 small hot peppers (optional)",
    "1/3 cup canning salt",
    "2 tsp dill seed",
]


def looks_like_process_table(table: dict) -> bool:
    title = (table.get("title") or "").lower()
    return "canner" in title or "process" in title


def tidy_table_title(title: str) -> str:
    t = fix_text(title or "")
    t = re.sub(r"\s*Canner Pressure\s*\(PSI\)\s*at Altitudes of\s*$", "", t, flags=re.I)
    t = re.sub(r"\s*Process Time(?:\s+Time)?\s*at Altitudes of\s*$", "", t, flags=re.I)
    t = re.sub(r"\s*at Altitudes of\s*$", "", t, flags=re.I)
    return t.strip()


def tidy_table_cell(cell) -> str:
    if cell is None:
        return ""
    if not isinstance(cell, str):
        return cell
    t = fix_text(cell)
    key = re.sub(r"\s+", " ", t).strip().lower()
    if re.fullmatch(r"pints? or", key) or re.fullmatch(r"pints? and or", key) or re.fullmatch(r"or quarts?", key):
        return "Pints or quarts"
    if re.fullmatch(r"half-pints? or", key):
        return "Half-pints or pints"
    return t


BW4 = ["Style of pack", "Jar size", "0–1,000 ft", "1,001–3,000 ft", "3,001–6,000 ft", "Above 6,000 ft"]
DG = ["Style of pack", "Jar size", "Process time", "0–2,000 ft", "2,001–4,000 ft", "4,001–6,000 ft", "6,001–8,000 ft"]
WG = ["Style of pack", "Jar size", "Process time", "0–1,000 ft", "Above 1,000 ft"]
TABLE_BLEED = re.compile(
    r"Recommended Recommended process|Process Process Time Time at at Altitudes",
    re.I,
)
JUNK_CELL = re.compile(
    r"above or Pints|sliced or Quarts|whole or Quarts|^sour or$|Orange or Quarts",
    re.I,
)
COPY_TABLES = {
    "beans-baked": ("beans-dry-with-tomato-or-molasses-sauce", "Beans, Baked"),
    "squash-winter-cubed": ("pumpkins-and-winter-squash-cubed", "Winter squash (cubed)"),
    "blender-ketchup": ("tomato-ketchup", "Blender Ketchup"),
    "country-western-ketchup": ("tomato-ketchup", "Country Western Ketchup"),
    "pickled-baby-carrots": ("pickled-carrots", "Pickled Baby Carrots"),
}


def bw_table(food: str, rows: list) -> dict:
    return {"title": f"{food} in a boiling-water canner", "canner": "boiling-water", "columns": BW4, "rows": rows}


def dg_table(food: str, rows: list) -> dict:
    return {"title": f"{food} in a dial-gauge pressure canner", "canner": "dial-gauge", "columns": DG, "rows": rows}


def wg_table(food: str, rows: list) -> dict:
    return {"title": f"{food} in a weighted-gauge pressure canner", "canner": "weighted-gauge", "columns": WG, "rows": rows}


def drop_junk_table_rows(tb: dict) -> None:
    kept = []
    for row in tb.get("rows") or []:
        if not isinstance(row, list):
            kept.append(row)
            continue
        joined = " ".join(str(c) for c in row)
        if JUNK_CELL.search(joined):
            continue
        if not any(str(c).strip() for c in row[:2]) and not re.search(r"\d", joined):
            continue
        kept.append(row)
    tb["rows"] = kept


def scrub_table_bleed(it: dict) -> None:
    it["procedure"] = [p for p in (it.get("procedure") or []) if not TABLE_BLEED.search(p)]
    it["steps"] = [s for s in (it.get("steps") or []) if not TABLE_BLEED.search(s.get("text") or "")]
    it["blocks"] = [b for b in (it.get("blocks") or []) if not TABLE_BLEED.search(b.get("text") or "")]


def retitle_copied_tables(tables: list, food: str) -> list:
    out = []
    for tb in tables:
        tb = dict(tb)
        title = tb.get("title") or ""
        m = re.search(r" in a .+", title)
        tb["title"] = food + (m.group(0) if m else "")
        tb["rows"] = [list(r) if isinstance(r, list) else r for r in (tb.get("rows") or [])]
        tb["columns"] = list(tb.get("columns") or [])
        out.append(tb)
    return out


def apply_usda_tables(items: list[dict]) -> None:
    by_id = {it.get("id"): it for it in items}
    overrides = {
        "peach-pie-filling": [
            bw_table("Peach Pie Filling", [["Hot", "Pints or quarts", "30 min", "35", "40", "45"]])
        ],
        "grapes-whole": [
            bw_table(
                "Grapes, whole",
                [
                    ["Hot", "Pints or quarts", "10 min", "15", "15", "20"],
                    ["Raw", "Pints", "15", "20", "20", "25"],
                    ["Raw", "Quarts", "20", "25", "30", "35"],
                ],
            )
        ],
        "soups": [
            dg_table(
                "Soups",
                [
                    ["Hot", "Pints", "60 min*", "11 lb", "12 lb", "13 lb", "14 lb"],
                    ["Hot", "Quarts", "75*", "11", "12", "13", "14"],
                ],
            ),
            wg_table(
                "Soups",
                [
                    ["Hot", "Pints", "60 min*", "10 lb", "15 lb"],
                    ["Hot", "Quarts", "75*", "10", "15"],
                ],
            ),
        ],
        "oysters": [
            dg_table("Oysters", [["", "Half-pints or pints", "75 min", "11 lb", "12 lb", "13 lb", "14 lb"]]),
            wg_table("Oysters", [["", "Half-pints or pints", "75 min", "10 lb", "15 lb"]]),
        ],
        "tuna": [
            dg_table("Tuna", [["", "Half-pints or pints", "100 min", "11 lb", "12 lb", "13 lb", "14 lb"]]),
            wg_table("Tuna", [["", "Half-pints or pints", "100 min", "10 lb", "15 lb"]]),
        ],
    }
    for it in items:
        scrub_table_bleed(it)
        for tb in it.get("tables") or []:
            drop_junk_table_rows(tb)
            if "pie filling" in (it.get("title") or "").lower() and tb.get("canner") == "boiling-water":
                for row in tb.get("rows") or []:
                    if isinstance(row, list) and len(row) > 1 and re.fullmatch(r"pints?", str(row[1]), re.I):
                        row[1] = "Pints or quarts"
        iid = it.get("id")
        if iid in overrides:
            it["tables"] = overrides[iid]
            it["listed"] = True
            methods = []
            for tb in it["tables"]:
                if tb["canner"] == "boiling-water" and "boiling-water" not in methods:
                    methods.append("boiling-water")
                if tb["canner"] in {"dial-gauge", "weighted-gauge"} and "pressure" not in methods:
                    methods.append("pressure")
            if methods:
                it["methods"] = methods
        if iid == "soups":
            note = "Process 100 minutes if soup contains seafood."
            it["cautions"] = list(dict.fromkeys((it.get("cautions") or []) + [note]))
    for dest_id, (src_id, food) in COPY_TABLES.items():
        dest = by_id.get(dest_id)
        src = by_id.get(src_id)
        if not dest or not src or not (src.get("tables") or []):
            continue
        if dest.get("tables"):
            continue
        dest["tables"] = retitle_copied_tables(src["tables"], food)
        dest["methods"] = list(src.get("methods") or dest.get("methods") or [])
        dest["listed"] = True


def short_yield(text: str) -> str:
    text = fix_text(text or "")
    if not text:
        return ""
    extra = ""
    parts = re.split(r"\s+(?=Storage Notes:)", text, maxsplit=1)
    text = parts[0].strip()
    if len(parts) > 1:
        extra = parts[1].strip()
    if re.search(r"\blbs asparagus\b", text, re.I) and "vinegar" in text.lower():
        return "6 wide-mouth pint jars or 7 twelve-ounce jars"
    m = re.match(
        r"^(?:Yield:\s*)?(About\s+.{3,70}?(?:jars?|pints?|quarts?|half-pints?).{0,24})",
        text,
        re.I,
    )
    if m:
        return m.group(1).rstrip(" .")
    if len(text) <= 72 and not re.search(r"\b\d+\s+lbs\b", text):
        return re.sub(r"^Yield:\s*", "", text, flags=re.I)
    m = re.search(r"(About\s+\d+[^.]*?(?:jars?|pints?|quarts?))", text, re.I)
    if m:
        return m.group(1)
    if len(text) > 80:
        return ""
    return text


ING_SPLIT = re.compile(
    r"(?<=\S)\s+(?=\d[\d\s./-]*\s?(?:lb|lbs|pound|pounds|cup|cups|tbsp|tsp|oz)\b)",
    re.I,
)
SALSA_HEAD = re.compile(
    r"^(ACIDS|TOMATOES|TOMATILLOS|PEPPERS|SPICES AND HERBS|OTHER|IMPORTANT)\b\s*",
    re.I,
)
NOT_RECIPE_INDEX = re.compile(
    r"^(example\s+[abc]\b|making |extracting |remaking )|baby food",
    re.I,
)
TITLE_BY_ID = {
    "ingredients": "Pickle ingredients",
    "ingredients-2": "Jam ingredients",
    "preventing-spoilage": "Preventing pickle spoilage",
    "preventing-spoilage-2": "Preventing jam spoilage",
    "tomatoes-crushed-with-no-added-liquid": "Crushed tomatoes (no added liquid)",
    "tomatoes-whole-or-halved-packed-in-water": "Whole or halved tomatoes (packed in water)",
    "tomatoes-whole-or-halved-packed-in-tomato-juice": "Whole or halved tomatoes (packed in tomato juice)",
    "tomatoes-whole-or-halved-packed-raw-without-added-liquid": "Whole or halved tomatoes (packed raw, no added liquid)",
    "refrigerated-apple-spread-made-with-gelatin": "Refrigerated apple spread (made with gelatin)",
    "refrigerator-grape-spread-made-with-gelatin": "Refrigerator grape spread (made with gelatin)",
    "pumpkins-and-winter-squash-cubed": "Pumpkins and winter squash (cubed)",
    "squash-winter-cubed": "Winter squash (cubed)",
    "revised-2015": "Agriculture Information Bulletin No. 539",
}
STUB_RELATED = {
    "peach-salsa": "mango-salsa",
    "apricots-halved-or-sliced": "peaches-halved-or-sliced",
    "nectarines-halved-or-sliced": "peaches-halved-or-sliced",
    "squash-winter-cubed": "pumpkins-and-winter-squash-cubed",
    "pickled-baby-carrots": "pickled-carrots",
    "cantaloupe-pickles-no-sugar-added": "cantaloupe-pickles",
    "country-western-ketchup": "tomato-ketchup",
    "blender-ketchup": "tomato-ketchup",
    "tomatoes-whole-or-halved-packed-in-tomato-juice": "tomatoes-whole-or-halved-packed-in-water",
    "tomatoes-whole-or-halved-packed-raw-without-added-liquid": "tomatoes-whole-or-halved-packed-in-water",
    "beans-baked": "beans-dry-with-tomato-or-molasses-sauce",
    "fish-in-quart-jars": "fish-in-pint-jars",
    "fish-in-pint-jars": "fish-in-quart-jars",
}
SALSA_HEAD_LABEL = {
    "ACIDS": "Acids",
    "TOMATOES": "Tomatoes",
    "TOMATILLOS": "Tomatillos",
    "PEPPERS": "Peppers",
    "SPICES AND HERBS": "Spices and herbs",
    "OTHER": "Onions and other ingredients",
    "IMPORTANT": "What you may change",
}


def salsa_ingredient_chapter(it: dict) -> None:
    it["kind"] = "article"
    it["title"] = "Salsa ingredients"
    it["kicker"] = "This is not a recipe. It is the USDA ingredient rules that apply to every salsa in this guide."
    it["blurb"] = "Not a recipe"
    it["methods"] = []
    it["ingredients"] = []
    it["steps"] = []
    it["listed"] = False
    it["hub"] = False
    if it.get("procedure"):
        blocks: list[dict] = [
            {
                "type": "p",
                "text": "Read this before you make Chile Salsa, tomato salsa, fruit salsa, or taco sauce. Amounts of tomatoes, peppers, onions, and acid are safety limits, not suggestions.",
            }
        ]
        for para in it.get("procedure") or []:
            para = fix_text(para)
            if not para:
                continue
            m = SALSA_HEAD.match(para)
            if m:
                key = m.group(1).upper()
                blocks.append({"type": "h2", "text": SALSA_HEAD_LABEL.get(key, key.title())})
                rest = para[m.end() :].strip()
                if rest:
                    blocks.append({"type": "p", "text": rest})
                continue
            if para[0].islower() and blocks and blocks[-1].get("type") == "p":
                blocks[-1]["text"] = blocks[-1]["text"] + " " + para
                continue
            blocks.append({"type": "p", "text": para})
        for c in it.get("cautions") or []:
            blocks.append({"type": "caution", "text": fix_text(c)})
        it["blocks"] = blocks
        it["procedure"] = []
        it["cautions"] = []
        it["intro"] = []
    it["blocks"] = tidy_salsa_blocks(it.get("blocks") or [])


def tidy_salsa_blocks(blocks: list[dict]) -> list[dict]:
    out: list[dict] = []
    saw_tomatoes = any((b.get("text") or "") == "Tomatoes" for b in blocks)
    for b in blocks:
        text = (b.get("text") or "").replace("peel the recipes", "peel the peppers")
        block = {**b, "text": text}
        if (
            not saw_tomatoes
            and block.get("type") == "p"
            and text.startswith("The type of tomato")
        ):
            out.append({"type": "h2", "text": "Tomatoes"})
            saw_tomatoes = True
        out.append(block)
    return out


def promote_chile_salsa(it: dict) -> None:
    if it.get("kind") == "recipe" and it.get("ingredients"):
        return
    if it.get("id") != "chile-salsa-hot-tomato-pepper-sauce":
        return
    ings: list[str] = []
    procedure: list[str] = []
    yld = it.get("yield")
    for b in it.get("blocks") or []:
        t = fix_text(b.get("text") or "")
        low = t.lower()
        if low.startswith("yield:"):
            yld = t.split(":", 1)[1].strip()
        elif low.startswith("procedure:"):
            procedure.append(re.sub(r"^Procedure:\s*", "", t, flags=re.I))
        elif re.match(r"^\d", t) and re.search(r"\b(tomato|pepper|onion)\b", t, re.I):
            ings = [fix_text(x) for x in ING_SPLIT.split(t) if x.strip()]
    if not ings and not procedure:
        return
    it["kind"] = "recipe"
    it["listed"] = True
    it["ingredients"] = ings
    it["procedure"] = procedure
    it["yield"] = yld
    it["blocks"] = []
    it["steps"] = []


FIELD_LABEL = re.compile(
    r"^(Quantity|Quality|Yield|Note|Notes|Optional|Procedure(?:\s+for\b[^:]*)?)\s*:\s*(.*)$",
    re.I | re.S,
)
ARTICLE_HEAD = re.compile(
    r"^(Quantity|Quality|Yield|Note|Notes|Optional|Acidification|Recommendation|Procedure(?:\s+for\b[^:]*)?)\s*:\s*(.*)$",
    re.I | re.S,
)
PROC_START = re.compile(
    r"^(raw pack|hot pack|fill hot|cut the|cut cleaned|split fish|for most|for halibut|carefully clean|processing change|remove air)\b",
    re.I,
)
SKIP_PROMOTE = {
    "selection-and-preparation-of-ingredients",
    "chile-salsa-hot-tomato-pepper-sauce",
    "acknowledgments",
    "revised-2015",
    "salsa-recipes",
    "pie-fillings",
    "ensuring-high-quality-canned-foods",
    "glossary-of-terms",
}


def apply_labeled_field(it: dict, label: str, rest: str) -> None:
    key = label.lower()
    rest = fix_text(rest)
    if not rest:
        return
    if key.startswith("quantity") and not it.get("quantity"):
        it["quantity"] = rest
    elif key.startswith("quality") and not it.get("quality"):
        it["quality"] = rest
    elif key.startswith("yield") and not it.get("yield"):
        it["yield"] = rest
    elif key.startswith("note") or key.startswith("optional"):
        notes = it.get("notes") or []
        prefix = "Optional: " if key.startswith("optional") else ""
        notes.append(prefix + rest)
        it["notes"] = list(dict.fromkeys(notes))
    elif key.startswith("procedure"):
        proc = it.get("procedure") or []
        proc.append(rest)
        it["procedure"] = proc


def lift_labeled_fields(it: dict) -> None:
    kept_intro = []
    for text in it.get("intro") or []:
        m = FIELD_LABEL.match(text)
        if m:
            apply_labeled_field(it, m.group(1), m.group(2))
        else:
            kept_intro.append(text)
    it["intro"] = kept_intro
    kept_proc = []
    for text in it.get("procedure") or []:
        m = FIELD_LABEL.match(text)
        if m:
            apply_labeled_field(it, m.group(1), m.group(2))
        else:
            kept_proc.append(text)
    it["procedure"] = kept_proc


def headingize_article_labels(it: dict) -> None:
    if it.get("kind") != "article":
        return
    if it.get("id") in SKIP_PROMOTE:
        return
    out: list[dict] = []
    for b in it.get("blocks") or []:
        text = fix_text(b.get("text") or "")
        if not text:
            continue
        m = ARTICLE_HEAD.match(text) if b.get("type") in (None, "p") else None
        if m:
            raw = m.group(1)
            heading = "Procedure" if raw.lower().startswith("procedure") else raw[:1].upper() + raw[1:].lower()
            if heading.lower() == "notes":
                heading = "Notes"
            out.append({"type": "h2", "text": heading})
            rest = (m.group(2) or "").strip()
            if rest:
                out.append({"type": "p", "text": rest})
            continue
        out.append({**b, "text": text})
    it["blocks"] = out


def promote_from_blocks(it: dict) -> None:
    if it.get("kind") != "article":
        return
    if it.get("id") in SKIP_PROMOTE or it.get("hub") or it.get("hidden"):
        return
    intro: list[str] = []
    procedure: list[str] = []
    cautions = list(it.get("cautions") or [])
    pending: list[tuple[str, str]] = []
    ingredients = list(it.get("ingredients") or [])
    for b in it.get("blocks") or []:
        text = fix_text(b.get("text") or "")
        if not text:
            continue
        if b.get("type") == "caution":
            cautions.append(text)
            continue
        m = FIELD_LABEL.match(text)
        if m:
            label, rest = m.group(1), m.group(2)
            if label.lower().startswith("procedure"):
                procedure.append(fix_text(rest))
            else:
                pending.append((label, rest))
            continue
        if PROC_START.match(text):
            procedure.append(text)
            continue
        if (
            not ingredients
            and re.match(r"^\d", text)
            and re.search(r"\b(lb|lbs|cup|tsp|tbsp)\b", text, re.I)
        ):
            ingredients = [fix_text(x) for x in ING_SPLIT.split(text) if x.strip()]
            continue
        intro.append(text)
    if not procedure and not ingredients:
        return
    for label, rest in pending:
        apply_labeled_field(it, label, rest)
    if intro and not it.get("quality") and re.search(r"salmon|mackerel|trout|blue,", intro[0], re.I):
        it["quality"] = intro.pop(0)
    it["kind"] = "recipe"
    it["intro"] = intro
    it["procedure"] = procedure
    it["ingredients"] = ingredients
    it["cautions"] = list(dict.fromkeys(cautions))
    it["blocks"] = []
    it["steps"] = []


def polish_item(it: dict) -> None:
    title = it.get("title") or ""
    if title == "General" and it.get("guide") == 2:
        it["title"] = "Preparing and using syrups"
    elif title == "General" and it.get("guide") == 3:
        it["title"] = "Tomato quality and acidification"
    elif title.startswith("FISH "):
        it["title"] = "Fish" + title[4:]
    elif title.startswith("CHILE SALSA"):
        it["title"] = "Chile Salsa (Hot Tomato-Pepper Sauce)"

    raw_yield = it.get("yield") or ""
    if "Storage Notes:" in raw_yield:
        y, note = re.split(r"\s+Storage Notes:\s*", raw_yield, maxsplit=1)
        it["yield"] = short_yield(y) or y.strip()
        notes = it.get("notes") or []
        notes.append("Storage notes: " + note.strip())
        it["notes"] = list(dict.fromkeys(notes))
    elif raw_yield:
        cleaned = short_yield(raw_yield)
        it["yield"] = cleaned

    if it.get("id") == "pickled-asparagus" or title == "Pickled Asparagus":
        it["yield"] = "6 wide-mouth pint jars or 7 twelve-ounce jars"
        if not it.get("ingredients"):
            it["ingredients"] = PICKLED_ASPARAGUS_INGS

    tlow = (it.get("title") or "").lower()
    proc = " ".join(it.get("procedure") or [])
    if tlow == "peach salsa" or re.search(r"Follow directions for Mango Salsa", proc, re.I):
        it["related"] = list(dict.fromkeys((it.get("related") or []) + ["mango-salsa"]))

    tables = it.get("tables") or []
    if any(looks_like_process_table(tb) for tb in tables):
        it["listed"] = True
        if not it.get("methods"):
            blob = " ".join((tb.get("title") or "") for tb in tables).lower()
            methods = []
            if "pressure" in blob:
                methods.append("pressure")
            if "boiling" in blob or "water" in blob:
                methods.append("boiling-water")
            if methods:
                it["methods"] = methods

    empty = (
        not (it.get("ingredients") or [])
        and not (it.get("steps") or [])
        and not (it.get("procedure") or [])
        and not (it.get("blocks") or [])
        and not tables
    )
    if tlow == "recipes" and empty:
        it["hidden"] = True

    if tlow in ("salsa recipes", "pie fillings"):
        it["hub"] = True
        it["methods"] = []

    iid = it.get("id") or ""
    if iid in TITLE_BY_ID:
        it["title"] = TITLE_BY_ID[iid]
    if iid in ("revised-2015", "acknowledgments", "glossary-of-terms"):
        it["hidden"] = True
    promote_from_blocks(it)
    lift_labeled_fields(it)
    if iid == "selection-and-preparation-of-ingredients":
        salsa_ingredient_chapter(it)
    promote_chile_salsa(it)
    headingize_article_labels(it)
    if iid in STUB_RELATED:
        it["related"] = list(dict.fromkeys((it.get("related") or []) + [STUB_RELATED[iid]]))

    if it.get("listed") and NOT_RECIPE_INDEX.search(it.get("title") or ""):
        it["listed"] = False

    kept_cautions = []
    moved = False
    for c in it.get("cautions") or []:
        if re.search(r"\bFill hot jars\b", c, re.I) and re.search(r"\bAdjust lids\b", c, re.I):
            proc = it.get("procedure") or []
            proc.append(c)
            it["procedure"] = proc
            moved = True
        else:
            kept_cautions.append(c)
    it["cautions"] = kept_cautions
    if moved:
        it["steps"] = []

    if it.get("kind") == "recipe" and not it.get("steps"):
        it["steps"] = procedure_steps(it.get("procedure") or [])
        extra = [s["text"] for s in it["steps"] if s["kind"] == "caution"]
        if extra:
            it["cautions"] = list(dict.fromkeys((it.get("cautions") or []) + extra))
            it["steps"] = [s for s in it["steps"] if s["kind"] != "caution"]

    if iid == "ensuring-high-quality-canned-foods":
        it["kind"] = "article"
        it["listed"] = False
        if not it.get("blocks"):
            texts = [t for t in (it.get("intro") or []) + (it.get("procedure") or []) if t]
            it["blocks"] = [{"type": "p", "text": t} for t in texts]
        it["steps"] = []
        it["procedure"] = []
        it["ingredients"] = []


def attach_hubs(items: list[dict]) -> None:
    by_id = {it["id"]: it for it in items}

    def kids(predicate):
        return [it["id"] for it in items if predicate(it)]

    salsa = by_id.get("salsa-recipes")
    if salsa:
        salsa["hub"] = True
        salsa["methods"] = []
        salsa["kicker"] = "Every salsa below must follow the USDA ingredient rules. Open Salsa ingredients before you start."
        salsa["children"] = kids(
            lambda it: it["id"] != "salsa-recipes"
            and not it.get("hidden")
            and (
                "salsa" in it["title"].lower()
                or it["id"]
                in (
                    "chile-salsa-hot-tomato-pepper-sauce",
                    "tomato-taco-sauce",
                    "selection-and-preparation-of-ingredients",
                )
            )
        )
        sel = by_id.get("selection-and-preparation-of-ingredients")
        if sel:
            sel["children"] = [c for c in salsa["children"] if c != sel["id"]]

    pies = by_id.get("pie-fillings")
    if pies:
        pies["hub"] = True
        pies["methods"] = []
        pies["kicker"] = "These are the USDA pie filling recipes. The notes above are about ClearJel, not a filling by themselves."
        pies["children"] = kids(
            lambda it: it["id"] != "pie-fillings" and "pie filling" in it["title"].lower()
        )


def main() -> None:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    glossary = []
    cleaned_items = []
    for it in data["items"]:
        it["title"] = fix_title(it.get("title") or "")
        if it["title"].startswith("Index of Foods"):
            continue
        for key in ("quantity", "quality", "yield"):
            if it.get(key):
                it[key] = fix_text(it[key])
        it["ingredients"] = [fix_text(x) for x in (it.get("ingredients") or [])]
        it["notes"] = [fix_text(x) for x in (it.get("notes") or [])]
        it["procedure"] = stitch_paragraphs(it.get("procedure") or [])
        it["cautions"] = stitch_paragraphs(it.get("cautions") or [])
        it["intro"] = stitch_paragraphs(it.get("intro") or [])
        if it.get("kind") == "recipe":
            it["steps"] = procedure_steps(it.get("procedure") or [])
            # pull leading caution steps into cautions too
            extra = [s["text"] for s in it["steps"] if s["kind"] == "caution"]
            if extra:
                it["cautions"] = list(dict.fromkeys((it.get("cautions") or []) + extra))
                it["steps"] = [s for s in it["steps"] if s["kind"] != "caution"]
        if it.get("blocks"):
            for b in it["blocks"]:
                b["text"] = fix_text(b.get("text") or "")
        if it["title"] == "Glossary of Terms":
            glossary = parse_glossary(it.get("blocks") or [])
        for tb in it.get("tables") or []:
            tb["title"] = tidy_table_title(tb.get("title") or "")
            tb["columns"] = [fix_text(c).replace("—", "–") for c in (tb.get("columns") or [])]
            tb["rows"] = [
                [tidy_table_cell(c) for c in row] if isinstance(row, list) else row
                for row in (tb.get("rows") or [])
            ]
        polish_item(it)
        rebuild_search(it)
        cleaned_items.append(it)

    attach_hubs(cleaned_items)
    apply_usda_tables(cleaned_items)
    for it in cleaned_items:
        rebuild_search(it)
    data["items"] = cleaned_items
    data["glossary"] = glossary
    data["source"]["app"] = "CanCan"
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    OUT_JSON.write_text(payload + "\n", encoding="utf-8")
    OUT_JS.write_text("window.CANNING_DATA = " + payload + ";\n", encoding="utf-8")
    recipes = [i for i in cleaned_items if i["kind"] == "recipe"]
    stepped = [i for i in recipes if len(i.get("steps") or []) > 1]
    print(f"items={len(cleaned_items)} recipes={len(recipes)} multi-step={len(stepped)} glossary={len(glossary)}")
    salsa = next(i for i in recipes if "Chile Salsa" in i["title"])
    print("salsa title:", salsa["title"], "steps", len(salsa["steps"]))
    safety = next(i for i in cleaned_items if "Safety" in i["title"])
    print("safety title:", safety["title"])
    print("wrote", OUT_JS, OUT_JS.stat().st_size)


if __name__ == "__main__":
    main()

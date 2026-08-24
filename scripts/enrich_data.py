"""Clean titles, split procedures into steps, structure glossary, write docs/data.js."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "app" / "data.json"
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
    r"(?=(?:Hot pack|Raw pack|Hot Pack|Raw Pack)\b)",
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
    s = s.replace("6to ", "6- to ").replace("heatprocessing", "heat-processing")
    s = s.replace("1or ", "1- or ")
    s = re.sub(r"page\s+(\d)[^\d\s](\d{1,2})", r"page \1-\2", s, flags=re.I)
    return re.sub(r"\s+", " ", s).strip()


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
        if merged and (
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
            if m:
                steps.append({"kind": "caution", "text": re.sub(r"^Caution\s*:\s*", "", m.group(1), flags=re.I)})
                para = m.group(2).strip()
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
        it["intro"] = [fix_text(x) for x in (it.get("intro") or [])]
        it["cautions"] = [fix_text(x) for x in (it.get("cautions") or [])]
        it["notes"] = [fix_text(x) for x in (it.get("notes") or [])]
        it["procedure"] = [fix_text(x) for x in (it.get("procedure") or [])]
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
            tb["title"] = fix_text(tb.get("title") or "")
            tb["columns"] = [fix_text(c).replace("—", "–") for c in (tb.get("columns") or [])]
        cleaned_items.append(it)

    data["items"] = cleaned_items
    data["glossary"] = glossary
    data["source"]["app"] = "CanCan"
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False)
    OUT_JSON.write_text(payload, encoding="utf-8")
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

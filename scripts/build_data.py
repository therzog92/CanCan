"""Build public/data.json from the USDA Complete Guide PDF."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "USDA-Complete-Guide-to-Home-Canning-2015.pdf"
OUT = ROOT / "public" / "data.json"

GUIDES = [
    {
        "id": 0,
        "title": "Front matter",
        "subtitle": "Safety, altitude, and how to use this guide",
        "startPrinted": "i",
    },
    {
        "id": 1,
        "title": "Principles of Home Canning",
        "subtitle": "Why canning works, equipment, and safe process",
        "startPrinted": "1-3",
    },
    {
        "id": 2,
        "title": "Fruit and Fruit Products",
        "subtitle": "Syrups, fruit, salsas, and pie fillings",
        "startPrinted": "2-3",
        "defaultMethod": "boiling-water",
    },
    {
        "id": 3,
        "title": "Tomatoes and Tomato Products",
        "subtitle": "Juice, sauce, ketchup, and salsa",
        "startPrinted": "3-3",
        "defaultMethod": "both",
    },
    {
        "id": 4,
        "title": "Vegetables and Vegetable Products",
        "subtitle": "Pressure-canned vegetables, soups, and succotash",
        "startPrinted": "4-3",
        "defaultMethod": "pressure",
    },
    {
        "id": 5,
        "title": "Poultry, Red Meats, and Seafoods",
        "subtitle": "Meat, broth, fish, and shellfish",
        "startPrinted": "5-3",
        "defaultMethod": "pressure",
    },
    {
        "id": 6,
        "title": "Fermented Foods and Pickled Vegetables",
        "subtitle": "Pickles, sauerkraut, and relishes",
        "startPrinted": "6-3",
        "defaultMethod": "boiling-water",
    },
    {
        "id": 7,
        "title": "Jams and Jellies",
        "subtitle": "Jams, jellies, and fruit spreads",
        "startPrinted": "7-3",
        "defaultMethod": "boiling-water",
    },
]

SECTION_TITLES = {
    "acknowledgments",
    "preface",
    "for safety's sake",
    "do your canned foods pass this test?",
    "determining your altitude above sea level",
    "general",
    "preparing and using syrups",
    "fruit salsas",
    "pie fillings",
    "process times for some acid foods in a dial-gauge pressure canner",
    "process times for some acid foods in a weighted-gauge pressure canner",
    "salsa recipes",
    "selection and preparation of ingredients",
    "selection of fresh cucumbers",
    "low-temperature pasteurization treatment",
    "suitable containers, covers, and weights for fermenting food",
    "salts used in pickling",
    "fermented foods",
    "cucumber pickles",
    "other vegetable pickles",
    "pickled vegetable relishes",
    "pickled foods for special diets",
    "making jelly without added pectin",
    "extracting juices and making jelly",
    "making jam without added pectin",
    "making jams and jellies with added pectin",
    "making reduced-sugar fruit spreads",
    "glossary of terms",
    "index of foods",
    "why can foods?",
    "how canning preserves foods",
    "ensuring safe canned foods",
    "ensuring high-quality canned foods",
    "jars and lids",
    "recommended canners",
    "selecting the correct processing time",
    "cooling jars",
    "testing jar seals",
    "reprocessing unsealed jars",
    "storing canned food",
    "identifying and handling spoiled canned food",
    "preparing pickled and fermented foods",
    "preparing butters, jams, jellies, and marmalades",
    "canned foods for special diets",
    "canning fruit-based baby foods",
    "how much should you can?",
    "remaking soft jellies",
}


def fix_text(text: str) -> str:
    replacements = [
        ("Oice", "Office"),
        ("oicial", "official"),
        ("Oicial", "Official"),
        ("efort", "effort"),
        ("Efort", "Effort"),
        ("diference", "difference"),
        ("diferences", "differences"),
        ("Diference", "Difference"),
        ("suficient", "sufficient"),
        ("Suficient", "Sufficient"),
        ("efective", "effective"),
        ("Efective", "Effective"),
        ("aford", "afford"),
        ("irmly", "firmly"),
        ("identiied", "identified"),
        ("speciied", "specified"),
        ("scientiic", "scientific"),
        ("beneit", "benefit"),
        ("Beneit", "Benefit"),
        ("deinition", "definition"),
        ("signiicant", "significant"),
        ("signiicantly", "significantly"),
        ("artiicial", "artificial"),
        ("ofcial", "official"),
        ("iltering", "filtering"),
        ("ile a complaint", "file a complaint"),
        ("To ile", "To file"),
        ("nished", "finished"),
        ("Nished", "Finished"),
        ("pie illing", "pie filling"),
        ("Pie illing", "Pie filling"),
        ("caulilower", "cauliflower"),
        ("Caulilower", "Cauliflower"),
        ("of-lavors", "off-flavors"),
        ("of-flavor", "off-flavor"),
        ("Smoked ish", "Smoked fish"),
        ("smoked ish", "smoked fish"),
        ("\x13", " "),
        ("\x16", " "),
        ("\x17", " "),
        ("�", "-"),
        ("", " "),
        ("", " "),
        ("", " "),
        ("", " "),
        ("	", " "),
    ]
    for a, b in replacements:
        text = text.replace(a, b)
    text = re.sub(r"\bavor(s)?\b", r"flavor\1", text)
    text = re.sub(r"\bAvor(s)?\b", r"Flavor\1", text)
    text = re.sub(r"\birst\b", "first", text)
    text = re.sub(r"\biling\b", "filling", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def printed_page(text: str) -> str | None:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    candidates = []
    for ln in lines[:12] + lines[-8:]:
        if re.fullmatch(r"[1-7]-\d{1,2}", ln):
            candidates.append(ln)
        if re.fullmatch(r"[ivx]+", ln) and len(ln) <= 4:
            candidates.append(ln)
    if candidates:
        for c in candidates:
            if re.fullmatch(r"[1-7]-\d{1,2}", c):
                return c
        return candidates[0]
    m = re.search(r"(?m)^\s*([1-7]-\d{1,2})\s*$", text)
    return m.group(1) if m else None


def slugify(title: str) -> str:
    s = title.lower()
    s = s.replace("—", "-").replace("–", "-")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def classify(title: str, guide: int) -> str:
    key = re.sub(r"\s+", " ", title).strip().lower()
    if key.startswith("guide "):
        return "guide"
    if key in SECTION_TITLES:
        return "section"
    if guide <= 1:
        return "topic"
    return "recipe"


def detect_methods(text: str, default: str | None) -> list[str]:
    t = text.lower()
    methods = []
    if "boiling-water" in t or "boiling water" in t:
        methods.append("boiling-water")
    if "pressure canner" in t or "dial-gauge" in t or "weighted-gauge" in t:
        methods.append("pressure")
    if not methods and default:
        methods = [default] if default != "both" else ["boiling-water", "pressure"]
    return methods


def parse_toc(pages_text: str) -> list[dict]:
    raw_lines = [ln.strip() for ln in pages_text.splitlines()]
    lines = []
    buf = ""
    for ln in raw_lines:
        if not ln:
            continue
        if ln in {"v", "vi", "vii", "viii", "ix"}:
            continue
        if ln.startswith("Table of Contents") or ln.startswith("Section"):
            continue
        if re.fullmatch(r"\.+", ln):
            continue
        combined = f"{buf} {ln}".strip() if buf else ln
        # Guide 4 is split across two lines
        if re.fullmatch(r"Guide \d\.", ln):
            buf = ln
            continue
        has_page = re.search(
            r"([1-7]-\d{1,2}|not numbered|[ivx]{1,4})\s*$", combined
        )
        if has_page and not combined.lower().startswith("section"):
            lines.append(combined)
            buf = ""
        else:
            buf = combined
    if buf:
        lines.append(buf)

    items = []
    current_guide = 0
    for line in lines:
        line = re.sub(r"\s+\.{2,}\s*", "  ", line)
        line = re.sub(r"\s{2,}", "  ", line).strip()
        m = re.search(
            r"^(.*?)\s{1,}(not numbered|[ivx]{1,4}|[1-7]-\d{1,2})$", line
        )
        if not m:
            continue
        title = re.sub(r"\s+", " ", m.group(1)).strip(" .")
        printed = m.group(2)
        gm = re.match(r"Guide (\d)\.\s*(.*)$", title)
        if gm:
            current_guide = int(gm.group(1))
            rest = gm.group(2).strip()
            title = f"Guide {current_guide}. {rest}" if rest else f"Guide {current_guide}"
            kind = "guide"
        else:
            kind = classify(title, current_guide)
        items.append(
            {
                "title": title,
                "printed": printed,
                "guide": current_guide,
                "kind": kind,
            }
        )
    return items


def main() -> None:
    doc = pymupdf.open(PDF)
    pages = []
    printed_to_pdf: dict[str, int] = {}
    for i, page in enumerate(doc):
        raw = page.get_text()
        cleaned = fix_text(raw).strip()
        printed = printed_page(raw)
        pdf_page = i + 1
        pages.append(
            {
                "pdfPage": pdf_page,
                "printed": printed,
                "text": cleaned,
            }
        )
        if printed and printed not in printed_to_pdf:
            printed_to_pdf[printed] = pdf_page

    # Cover / divider pages without printed numbers
    printed_to_pdf.setdefault("cover", 1)
    for p in pages:
        if p["printed"] is None:
            t = p["text"]
            if t.startswith("Complete Guide to\nHome Canning\nGuide "):
                m = re.search(r"Guide (\d)", t)
                if m:
                    printed_to_pdf[f"guide-{m.group(1)}-cover"] = p["pdfPage"]

    toc_text = "\n".join(p["text"] for p in pages[6:11])
    toc = parse_toc(toc_text)

    entries = []
    for item in toc:
        pdf_page = printed_to_pdf.get(item["printed"])
        if pdf_page is None and item["printed"] == "not numbered":
            pdf_page = 2
        entries.append({**item, "pdfPage": pdf_page, "slug": slugify(item["title"])})

    # Attach search text spanning until the next entry's page
    for i, entry in enumerate(entries):
        start = entry["pdfPage"] or 1
        next_pages = [e["pdfPage"] for e in entries[i + 1 :] if e.get("pdfPage")]
        end = (next_pages[0] - 1) if next_pages else pages[-1]["pdfPage"]
        if end < start:
            end = start
        # include one extra page so process tables on the following page are searchable
        search_end = min(end + 1, pages[-1]["pdfPage"])
        blob = "\n\n".join(
            p["text"] for p in pages if start <= p["pdfPage"] <= search_end
        )
        default = next((g.get("defaultMethod") for g in GUIDES if g["id"] == entry["guide"]), None)
        entry["endPdfPage"] = end
        entry["methods"] = detect_methods(blob, default if entry["kind"] == "recipe" else None)
        entry["excerpt"] = re.sub(r"\s+", " ", blob)[:280].strip()
        entry["searchText"] = re.sub(r"\s+", " ", blob).lower()

    # Deduplicate slugs
    seen = {}
    for entry in entries:
        base = entry["slug"]
        n = seen.get(base, 0)
        seen[base] = n + 1
        if n:
            entry["slug"] = f"{base}-{n + 1}"

    search_pages = [
        {
            "pdfPage": p["pdfPage"],
            "printed": p["printed"],
            "text": p["text"],
        }
        for p in pages
    ]

    data = {
        "source": {
            "title": "Complete Guide to Home Canning",
            "bulletin": "Agriculture Information Bulletin No. 539",
            "revision": "2015",
            "publisher": "United States Department of Agriculture",
            "note": "U.S. government publication. Public domain.",
            "pdf": "usda-guide.pdf",
            "pageCount": len(pages),
        },
        "guides": GUIDES,
        "entries": entries,
        "pages": [
            {
                "pdfPage": p["pdfPage"],
                "printed": p["printed"],
                "preview": re.sub(r"\s+", " ", p["text"])[:180],
            }
            for p in pages
        ],
        "searchPages": [
            {
                "pdfPage": p["pdfPage"],
                "printed": p["printed"],
                "text": p["text"][:8000],
            }
            for p in search_pages
        ],
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    recipes = [e for e in entries if e["kind"] == "recipe"]
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")
    print(f"pages={len(pages)} entries={len(entries)} recipes={len(recipes)}")
    print("sample recipes:", ", ".join(r["title"] for r in recipes[:8]))


if __name__ == "__main__":
    main()

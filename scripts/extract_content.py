"""
Extract the USDA Complete Guide into structured JSON/JS for a self-contained web app.
Native text only — no page images.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "USDA-Complete-Guide-to-Home-Canning-2015.pdf"
OUT_JSON = ROOT / "app" / "data.json"
OUT_JS = ROOT / "app" / "data.js"

HEADER_RE = re.compile(
    r"^(fruit|products|tomatoes|tomato|vegetables|vegetable|"
    r"poultry,|red|meats,|seafoods|fermented|pickled|jams|jellies|"
    r"principles of home canning|complete guide to|home canning)$",
    re.I,
)
PAGE_RE = re.compile(r"^[1-7]-\d{1,2}$")
GUIDE_NUM_RE = re.compile(r"^[1-7]$")
INGREDIENT_RE = re.compile(
    r"^(\d|about |\u00bd|\u00bc)",
    re.I,
)

LIGATURES = [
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
    ("lavorful", "flavorful"),
    ("Smoked ish", "Smoked fish"),
    ("smoked ish", "smoked fish"),
    ("trim of ", "trim off "),
    ("Break of ", "Break off "),
    ("cut of ", "cut off "),
    ("Take of ", "Take off "),
    ("take of ", "take off "),
]


def fix_text(s: str) -> str:
    if not s:
        return s
    s = s.replace("\u00ad", "").replace("\ufb01", "fi").replace("\ufb02", "fl")
    s = "".join(" " if ord(ch) < 32 else ch for ch in s)
    s = s.replace("\ufffd", "–")
    s = s.replace("\x96", "–").replace("\x97", "—").replace("\u0096", "–").replace("\u0097", "—")
    s = re.sub(r"(?<=\d)[^\d\w\s,./%()](?=\s*\d)", "–", s)
    s = re.sub(r"(?<=[A-Za-z])[^\d\w\s,./%();:\-](?=[A-Za-z])", "—", s)
    for a, b in LIGATURES:
        s = s.replace(a, b)
    s = re.sub(r"[\u2010-\u2015\u2212]", "—", s)
    s = re.sub(r"\birst\b", "first", s)
    s = re.sub(r"\blavor(s)?\b", r"flavor\1", s)
    s = re.sub(r"(?<![A-Za-z])avor(s)?\b", r"flavor\1", s)
    return re.sub(r"\s+", " ", s).strip()


def title_case(s: str) -> str:
    small = {"and", "or", "of", "in", "a", "an", "the", "to", "for", "with", "without"}
    s = s.replace("—", "—").replace("–", "—")
    parts = re.split(r"([—\-/ ]+)", s.lower())
    out = []
    first = True
    for p in parts:
        if not p or re.fullmatch(r"[—\-/ ]+", p):
            out.append(p)
            continue
        if first or p not in small:
            out.append(p[:1].upper() + p[1:])
        else:
            out.append(p)
        first = False
    text = "".join(out)
    return re.sub(r"\s+[—]\s+", "—", text)


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).lower()
    s = s.replace("—", "-").replace("–", "-")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def is_all_caps_title(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 4:
        return False
    if sum(c.isupper() for c in letters) / len(letters) < 0.86:
        return False
    if text.lower().startswith("recommended"):
        return False
    return text.lower() not in {"style of pack", "jar size", "process time", "hot pack", "raw pack"}


def cluster_columns(xs: list[float], gap: float = 28) -> list[float]:
    if not xs:
        return []
    xs = sorted(xs)
    groups = [[xs[0]]]
    for x in xs[1:]:
        if x - groups[-1][-1] > gap:
            groups.append([x])
        else:
            groups[-1].append(x)
    return [sum(g) / len(g) for g in groups]


def nearest_col(x: float, cols: list[float]) -> int:
    return min(range(len(cols)), key=lambda i: abs(cols[i] - x))


GUIDE_PAGES = {
    0: (1, 6),
    1: (16, 51),
    2: (56, 83),
    3: (88, 109),
    4: (114, 130),
    5: (135, 145),
    6: (150, 180),
    7: (185, 193),
}

GUIDES = [
    {
        "id": 0,
        "short": "Safety",
        "title": "Before You Can",
        "blurb": "Botulism warnings, altitude, and how to use this guide.",
        "icon": "alert",
    },
    {
        "id": 1,
        "short": "Principles",
        "title": "Principles of Home Canning",
        "blurb": "Why canning works, jars, canners, and safe process times.",
        "icon": "book",
    },
    {
        "id": 2,
        "short": "Fruit",
        "title": "Fruit and Fruit Products",
        "blurb": "Syrups, fruit, salsas, chutneys, and pie fillings.",
        "icon": "apple",
        "defaultMethod": "boiling-water",
    },
    {
        "id": 3,
        "short": "Tomatoes",
        "title": "Tomatoes and Tomato Products",
        "blurb": "Juice, sauce, ketchup, and salsa — acidify every time.",
        "icon": "tomato",
        "defaultMethod": "both",
    },
    {
        "id": 4,
        "short": "Vegetables",
        "title": "Vegetables and Vegetable Products",
        "blurb": "Pressure-canned vegetables, soups, and succotash.",
        "icon": "carrot",
        "defaultMethod": "pressure",
    },
    {
        "id": 5,
        "short": "Meats",
        "title": "Poultry, Red Meats, and Seafoods",
        "blurb": "Meat, broth, fish, and shellfish — pressure canner only.",
        "icon": "fish",
        "defaultMethod": "pressure",
    },
    {
        "id": 6,
        "short": "Pickles",
        "title": "Fermented Foods and Pickled Vegetables",
        "blurb": "Dill pickles, sauerkraut, relishes, and pickled vegetables.",
        "icon": "jar",
        "defaultMethod": "boiling-water",
    },
    {
        "id": 7,
        "short": "Jams",
        "title": "Jams and Jellies",
        "blurb": "Jams, jellies, and fruit spreads.",
        "icon": "jam",
        "defaultMethod": "boiling-water",
    },
]


class Line:
    __slots__ = ("y", "x", "text", "size", "bold", "italic", "words", "page", "guide")

    def __init__(self, y, x, text, size, bold, italic, words, page, guide):
        self.y = y
        self.x = x
        self.text = text
        self.size = size
        self.bold = bold
        self.italic = italic
        self.words = words
        self.page = page
        self.guide = guide


def extract_lines(doc: pymupdf.Document) -> list[Line]:
    lines: list[Line] = []
    for guide, (start, end) in GUIDE_PAGES.items():
        for pno in range(start - 1, min(end, doc.page_count)):
            page = doc[pno]
            d = page.get_text("dict")
            raw: list[Line] = []
            for b in d["blocks"]:
                if b.get("type") != 0:
                    continue
                for ln in b["lines"]:
                    spans = ln["spans"]
                    if not spans:
                        continue
                    x0, y0, x1, y1 = ln["bbox"]
                    if x0 > 500:
                        continue
                    text = "".join(s["text"] for s in spans).strip()
                    if not text:
                        continue
                    if HEADER_RE.match(text) or PAGE_RE.match(text) or GUIDE_NUM_RE.match(text):
                        continue
                    if y0 > 740:
                        continue
                    size = max(s["size"] for s in spans)
                    flags = 0
                    for s in spans:
                        flags |= s["flags"]
                    bold = bool(flags & 16) or "Bold" in spans[0]["font"]
                    italic = bool(flags & 2) or "It" in spans[0]["font"]
                    words = []
                    kept_spans = []
                    for s in spans:
                        if s["bbox"][0] > 500:
                            continue
                        kept_spans.append(s)
                        bits = re.split(r"(\s+)", s["text"])
                        x = s["bbox"][0]
                        total = max(len(s["text"]), 1)
                        width = s["bbox"][2] - s["bbox"][0]
                        for bit in bits:
                            w = width * (len(bit) / total)
                            if bit.strip():
                                words.append((x, x + w, bit.strip()))
                            x += w
                    if not kept_spans or not words:
                        continue
                    text = "".join(s["text"] for s in kept_spans).strip()
                    if not text:
                        continue
                    if HEADER_RE.match(text) or PAGE_RE.match(text) or GUIDE_NUM_RE.match(text):
                        continue
                    size = max(s["size"] for s in kept_spans)
                    flags = 0
                    for s in kept_spans:
                        flags |= s["flags"]
                    bold = bool(flags & 16) or "Bold" in kept_spans[0]["font"]
                    italic = bool(flags & 2) or "It" in kept_spans[0]["font"]
                    raw.append(
                        Line(y0, x0, fix_text(text), size, bold, italic, words, pno + 1, guide)
                    )
            raw.sort(key=lambda L: (L.y, L.x))
            merged: list[Line] = []
            for ln in raw:
                if (
                    merged
                    and ln.page == merged[-1].page
                    and abs(ln.y - merged[-1].y) < 2.8
                ):
                    prev = merged[-1]
                    prev.words = sorted(prev.words + ln.words, key=lambda w: w[0])
                    prev.text = fix_text(" ".join(w[2] for w in prev.words))
                    prev.size = max(prev.size, ln.size)
                    prev.bold = prev.bold or ln.bold
                    prev.italic = prev.italic or ln.italic
                    prev.x = min(prev.x, ln.x)
                else:
                    merged.append(ln)
            lines.extend(merged)
    return lines


def heading_kind(line: Line) -> str | None:
    t = line.text
    if t.lower().startswith("recommended process"):
        return None
    if line.size >= 12.4 and line.bold and is_all_caps_title(t):
        return "recipe"
    if line.size >= 12.4 and (line.bold or line.italic) and not t.endswith("."):
        if len(t) < 90 and not t.lower().startswith("table"):
            return "section"
    return None


def detect_canner(title: str) -> str:
    t = title.lower()
    if "boiling-water" in t or "boiling water" in t:
        return "boiling-water"
    if "dial-gauge" in t or "dial gauge" in t:
        return "dial-gauge"
    if "weighted-gauge" in t or "weighted gauge" in t:
        return "weighted-gauge"
    if "pressure" in t:
        return "pressure"
    return "unknown"


def parse_altitude_headers(header_text: str, canner: str) -> list[str]:
    t = header_text
    if canner == "boiling-water":
        if "3,001" in t or ("1,001" in t and "3,000" in t and "6,000" in t and t.count("ft") >= 3):
            return ["0–1,000 ft", "1,001–3,000 ft", "3,001–6,000 ft", "Above 6,000 ft"]
        if "1,001" in t and "Above" in t:
            return ["0–1,000 ft", "1,001–6,000 ft", "Above 6,000 ft"]
        return ["0–1,000 ft", "1,001–6,000 ft", "Above 6,000 ft"]
    if canner == "weighted-gauge":
        return ["0–1,000 ft", "Above 1,000 ft"]
    return ["0–2,000 ft", "2,001–4,000 ft", "4,001–6,000 ft", "6,001–8,000 ft"]


def split_table_values(text: str) -> list[str]:
    if not text:
        return []
    parts = re.findall(r"Not recommended|\d[\d,/]*\s*(?:min|lb)?", text, flags=re.I)
    if not parts:
        return [text] if text else []
    out = []
    for p in parts:
        p = p.strip()
        out.append("Not recommended" if p.lower() == "not recommended" else p)
    return out


def pad(vals: list[str], n: int) -> list[str]:
    vals = list(vals)
    while len(vals) < n:
        vals.append("")
    return vals[:n]


def coalesce_hot_raw(rows: list) -> list:
    """USDA tables stack 'Hot' over 'and Raw' so pints/quarts look like Hot then Raw."""
    out = []
    i = 0
    while i < len(rows):
        a = rows[i]
        b = rows[i + 1] if i + 1 < len(rows) else None
        if (
            isinstance(a, list)
            and isinstance(b, list)
            and a[0] == "Hot"
            and b[0] in {"Raw", "Hot and Raw"}
            and re.search(r"Pint", a[1] or "", re.I)
            and re.search(r"Quart", b[1] or "", re.I)
        ):
            a = ["Hot and Raw", *a[1:]]
            b = ["Hot and Raw", *b[1:]]
            out.extend([a, b])
            i += 2
            continue
        out.append(a)
        i += 1
    return out


def parse_table(block_lines: list[Line]) -> dict | None:
    if not block_lines:
        return None
    title_parts = []
    i = 0
    while i < len(block_lines) and (
        block_lines[i].text.lower().startswith("recommended")
        or (
            title_parts
            and i < 3
            and "canner" in block_lines[i].text.lower()
        )
    ):
        title_parts.append(block_lines[i].text)
        i += 1
    title = fix_text(" ".join(title_parts))
    rest = block_lines[i:]
    canner = detect_canner(title)
    body = []
    for ln in rest:
        low = ln.text.lower()
        if "altitudes of" in low or low.startswith("canner pressure"):
            continue
        body.append(ln)
    if not body:
        return None

    header_idxs = [
        idx for idx, ln in enumerate(body[:5]) if re.search(r"Style|Jar|of Pack|Size|Process", ln.text)
    ]
    cut = (max(header_idxs) + 1) if header_idxs else 2
    header_lines = body[:cut]
    data_lines = body[cut:]
    header_text = " ".join(ln.text for ln in header_lines)
    altitude_cols = parse_altitude_headers(header_text, canner)
    xs = [w[0] for ln in header_lines for w in ln.words]
    cols = cluster_columns(xs, gap=30)
    if len(cols) < 3:
        cols = cluster_columns([w[0] for ln in body for w in ln.words], gap=30)

    parsed_rows = []
    carry_style = ""
    carry_jar = ""
    pending = []
    jar_pat = re.compile(
        r"^(Half-pints?|Pints?|Quarts?|Half-gallons?|or)$",
        re.I,
    )

    for ln in data_lines:
        text = ln.text
        if ln.size >= 11 and not re.search(
            r"\b(Hot|Raw|Pints?|Quarts?|Half-pints?|\d+\s*min|\d+\s*lb|Without Bones|With Bones)\b",
            text,
            re.I,
        ):
            if re.match(r"^(Quantity|Quality|Procedure|Caution|[A-Z][A-Z][A-Z])", text):
                break
            if not re.search(r"\d", text) and len(text) > 40:
                break
        if text.lower() in {"of pack", "size", "time", "style", "jar", "of p ack"}:
            continue
        if text.lower().startswith("processing directions"):
            break
        if re.search(r"Without Bones|With Bones", text, re.I) and not re.search(r"\d", text):
            parsed_rows.append({"kind": "group", "label": re.sub(r":\s*$", "", text)})
            continue
        tokens = text.split()
        style = carry_style
        if tokens and tokens[0].lower() in {"hot", "raw", "and"}:
            if tokens[0].lower() == "and":
                style = "Hot and Raw"
                carry_style = style
                tokens = tokens[1:]
                if tokens and tokens[0].lower() == "raw":
                    tokens = tokens[1:]
            else:
                style = tokens[0]
                carry_style = style
                tokens = tokens[1:]
                if tokens and tokens[0].lower() == "and":
                    style = "Hot and Raw"
                    carry_style = style
                    tokens = tokens[1:]
                    if tokens and tokens[0].lower() == "raw":
                        tokens = tokens[1:]

        jar_bits = []
        while tokens and (jar_pat.match(tokens[0]) or tokens[0].lower() in {"bones:", "bones"}):
            jar_bits.append(tokens.pop(0))
        jar = ""
        if jar_bits:
            jar = " ".join(jar_bits)
            if jar.lower() in {"or", "and"}:
                pending.append(jar)
                jar = ""
            else:
                if pending:
                    jar = " ".join(pending + [jar])
                    pending = []
                carry_jar = jar

        values_text = " ".join(tokens)
        if not values_text and not jar:
            if pending or text.lower().startswith("or "):
                carry_jar = (carry_jar + " " + text).strip()
                if parsed_rows:
                    parsed_rows[-1]["jar"] = carry_jar
            elif "Without Bones" in text or "With Bones" in text:
                parsed_rows.append({"kind": "group", "label": text.replace(":", "")})
            continue

        if not jar and values_text:
            jar = carry_jar

        parsed_rows.append(
            {
                "kind": "row",
                "style": style or carry_style,
                "jar": jar or carry_jar,
                "values": split_table_values(values_text),
            }
        )

    if canner == "boiling-water":
        columns = ["Style of pack", "Jar size", *altitude_cols]
    else:
        columns = ["Style of pack", "Jar size", "Process time", *altitude_cols]

    cleaned = []
    for r in parsed_rows:
        if r["kind"] == "group":
            cleaned.append({"group": r["label"]})
            continue
        vals = r["values"]
        if canner == "boiling-water":
            row = [r["style"], r["jar"], *pad(vals, len(altitude_cols))]
        else:
            time = vals[0] if vals else ""
            psi = vals[1:] if len(vals) > 1 else []
            row = [r["style"], r["jar"], time, *pad(psi, len(altitude_cols))]
        if any(str(c).strip() for c in row[2:]):
            cleaned.append(row)
    cleaned = coalesce_hot_raw(cleaned)
    if not cleaned:
        return None
    return {
        "title": re.sub(r"^Recommended process time for ", "", title, flags=re.I),
        "canner": canner,
        "columns": columns,
        "rows": cleaned,
    }


def split_paragraphs(lines: list[Line]) -> list[str]:
    if not lines:
        return []
    paras: list[list[str]] = []
    buf: list[str] = []
    prev_y = None
    prev_page = None
    for ln in lines:
        gap = 0 if prev_y is None or ln.page != prev_page else ln.y - prev_y
        if buf and (ln.page != prev_page or (prev_y is not None and gap > 16)):
            paras.append(buf)
            buf = []
        buf.append(ln.text)
        prev_y = ln.y
        prev_page = ln.page
    if buf:
        paras.append(buf)
    texts = []
    for p in paras:
        t = " ".join(p)
        t = re.sub(r"(\w)-\s+(\w)", r"\1\2", t)
        t = re.sub(r"\s+", " ", t).strip()
        if t:
            texts.append(t)
    return texts


def consume_tables(lines: list[Line]) -> tuple[list[dict], list[Line]]:
    tables = []
    body: list[Line] = []
    i = 0
    while i < len(lines):
        low = lines[i].text.lower()
        if low.startswith("recommended process") or low.startswith("table for example"):
            j = i + 1
            while j < len(lines):
                t = lines[j].text.lower()
                if t.startswith("recommended process"):
                    break
                if heading_kind(lines[j]):
                    break
                if re.match(r"^(Quantity|Quality|Procedure|Yield|Caution)\b", lines[j].text):
                    break
                if is_all_caps_title(lines[j].text) and lines[j].bold:
                    break
                j += 1
            table = parse_table(lines[i:j])
            if table:
                tables.append(table)
            i = j
            continue
        body.append(lines[i])
        i += 1
    return tables, body


def parse_recipe(title: str, lines: list[Line], guide: int) -> dict:
    tables, body = consume_tables(lines)
    quantity = quality = yield_ = None
    cautions: list[str] = []
    notes: list[str] = []
    ingredients: list[str] = []
    procedure_lines: list[Line] = []
    other: list[Line] = []
    buf_label = None
    buf: list[Line] = []

    def flush() -> None:
        nonlocal buf, buf_label, quantity, quality, yield_
        if not buf:
            return
        text = re.sub(r"(\w)-\s+(\w)", r"\1\2", " ".join(ln.text for ln in buf))
        text = re.sub(r"\s+", " ", text).strip()
        if buf_label == "quantity":
            quantity = text
        elif buf_label == "quality":
            quality = text
        elif buf_label == "yield":
            yield_ = text
        elif buf_label == "caution":
            cautions.append(text)
        elif buf_label == "note":
            notes.append(text)
        elif buf_label == "procedure":
            procedure_lines.extend(buf)
        else:
            other.extend(buf)
        buf = []
        buf_label = None

    for ln in body:
        t = ln.text
        m = re.match(
            r"^(Quantity|Quality|Procedure|Yield|Caution|Important|Note|Notes)\s*:\s*(.*)$",
            t,
            re.I,
        )
        if m:
            flush()
            label = m.group(1).lower()
            mapping = {
                "quantity": "quantity",
                "quality": "quality",
                "procedure": "procedure",
                "yield": "yield",
                "caution": "caution",
                "important": "caution",
                "note": "note",
                "notes": "note",
            }
            buf_label = mapping[label]
            rest = m.group(2).strip()
            buf = []
            if rest:
                buf = [Line(ln.y, ln.x, rest, ln.size, ln.bold, ln.italic, ln.words, ln.page, ln.guide)]
            continue
        if buf_label is None:
            if (
                INGREDIENT_RE.match(t)
                or (
                    len(t) < 90
                    and not t.endswith(".")
                    and re.search(r"\d", t)
                    and not t.lower().startswith("see ")
                )
            ):
                ingredients.append(t)
                continue
            other.append(ln)
            continue
        buf.append(ln)
    flush()

    procedure = split_paragraphs(procedure_lines) if procedure_lines else []
    intro = split_paragraphs(other)
    if not procedure and intro:
        procedure = intro
        intro = []

    methods = []
    for tb in tables:
        if tb["canner"] == "boiling-water" and "boiling-water" not in methods:
            methods.append("boiling-water")
        if tb["canner"] in {"dial-gauge", "weighted-gauge", "pressure"} and "pressure" not in methods:
            methods.append("pressure")
    if not methods:
        default = next((g.get("defaultMethod") for g in GUIDES if g["id"] == guide), None)
        if default == "both":
            methods = ["boiling-water", "pressure"]
        elif default:
            methods = [default]

    pretty = title_case(title)
    return {
        "kind": "recipe",
        "guide": guide,
        "title": pretty,
        "sourceTitle": title,
        "methods": methods,
        "quantity": quantity,
        "quality": quality,
        "yield": yield_,
        "ingredients": ingredients,
        "intro": intro,
        "procedure": procedure,
        "cautions": cautions,
        "notes": notes,
        "tables": tables,
    }


def parse_article(title: str, lines: list[Line], guide: int) -> dict:
    tables, body = consume_tables(lines)
    paragraphs = split_paragraphs(body)
    blocks = []
    for p in paragraphs:
        if p.lower().startswith("caution"):
            blocks.append({"type": "caution", "text": re.sub(r"^Caution:\s*", "", p, flags=re.I)})
        elif p.startswith("•") or p.startswith("–") or (p.startswith("-") and not p.startswith("-inch")):
            blocks.append({"type": "list", "text": p.lstrip("•–- ").strip()})
        elif re.match(r"^\d+\.\s", p):
            blocks.append({"type": "step", "text": p})
        else:
            blocks.append({"type": "p", "text": p})
    pretty = title if not is_all_caps_title(title) else title_case(title)
    return {
        "kind": "article",
        "guide": guide,
        "title": pretty,
        "blocks": blocks,
        "tables": tables,
        "methods": [],
    }


def build_items(lines: list[Line]) -> list[dict]:
    chunks: list[tuple[str, str, int, list[Line]]] = []
    current_title = "Introduction"
    current_kind = "section"
    current_guide = 0
    buf: list[Line] = []
    for ln in lines:
        kind = heading_kind(ln)
        if kind:
            if buf:
                chunks.append((current_title, current_kind, current_guide, buf))
            current_title = ln.text
            current_kind = kind
            current_guide = ln.guide
            buf = []
        else:
            buf.append(ln)
    if buf:
        chunks.append((current_title, current_kind, current_guide, buf))

    items = []
    for title, kind, guide, body in chunks:
        if not title or "table of contents" in title.lower():
            continue
        if not body:
            continue
        if kind == "recipe":
            items.append(parse_recipe(title, body, guide))
        else:
            items.append(parse_article(title, body, guide))
    return items


def add_ids(items: list[dict]) -> None:
    seen: dict[str, int] = defaultdict(int)
    for it in items:
        base = slugify(it["title"]) or "item"
        seen[base] += 1
        it["id"] = base if seen[base] == 1 else f"{base}-{seen[base]}"
        bits = [it["title"], it.get("quantity") or "", it.get("quality") or "", it.get("yield") or ""]
        bits += it.get("ingredients") or []
        bits += it.get("procedure") or []
        bits += it.get("intro") or []
        bits += it.get("cautions") or []
        bits += it.get("notes") or []
        for b in it.get("blocks") or []:
            bits.append(b.get("text") or "")
        it["search"] = re.sub(r"\s+", " ", " ".join(bits)).strip()


def main() -> None:
    doc = pymupdf.open(PDF)
    lines = extract_lines(doc)
    items = build_items(lines)
    add_ids(items)
    recipes = [i for i in items if i["kind"] == "recipe"]
    articles = [i for i in items if i["kind"] == "article"]
    with_tables = [i for i in recipes if i.get("tables")]
    data = {
        "source": {
            "title": "Complete Guide to Home Canning",
            "publisher": "United States Department of Agriculture",
            "series": "Agriculture Information Bulletin No. 539",
            "revision": "2015",
            "note": "U.S. government work in the public domain. This app restates the 2015 USDA guide for personal kitchen use. Always match process time and pressure to your altitude, jar size, and pack style.",
        },
        "guides": GUIDES,
        "items": items,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2).replace("\\ufffd", "—").replace("\ufffd", "—")
    OUT_JSON.write_text(payload + "\n", encoding="utf-8")
    OUT_JS.write_text("window.CANNING_DATA = " + payload + ";\n", encoding="utf-8")
    print(f"lines={len(lines)} items={len(items)} recipes={len(recipes)} articles={len(articles)}")
    print(f"recipes with tables={len(with_tables)}")
    print("sample recipes:")
    for r in recipes[:15]:
        print(" -", r["title"], "| tables", len(r["tables"]), "| ings", len(r["ingredients"]), "|", r["methods"])
    print("wrote", OUT_JSON, OUT_JSON.stat().st_size, "bytes")


if __name__ == "__main__":
    main()

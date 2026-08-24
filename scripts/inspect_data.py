import json
from pathlib import Path

d = json.loads(Path("app/data.json").read_text(encoding="utf-8"))
print("items", len(d["items"]))
for it in d["items"]:
    t = it["title"]
    if any(x in t for x in ("Ii", "Iii", "Sake", "Salsa", "Chile", "—s", "s ")):
        if "Ii" in t or "Sake" in t or "Salsa" in t or "Chile" in t or "Safety" in t:
            print("TITLE", t)

print("\n--- odd titles ---")
for it in d["items"]:
    t = it["title"]
    if "Ii" in t or "—" in t or t.endswith(" Ii") or " s " in t.lower():
        print(repr(t))

print("\n--- glossary-ish ---")
for it in d["items"]:
    if it["kind"] == "article":
        tl = it["title"].lower()
        if any(w in tl for w in ("gloss", "term", "defin", "headspace", "acid")):
            print(it["title"], "blocks", len(it.get("blocks") or []))

print("\n--- procedures ---")
shown = 0
for it in d["items"]:
    if it["kind"] != "recipe":
        continue
    proc = it.get("procedure") or []
    if not proc:
        continue
    print("\n##", it["title"], "nparas", len(proc))
    print(proc[0][:500])
    shown += 1
    if shown >= 8:
        break

print("\narticle titles:")
for it in d["items"]:
    if it["kind"] == "article":
        print("-", it["guide"], it["title"])

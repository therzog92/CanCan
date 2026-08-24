import json
from pathlib import Path

d = json.loads(Path("app/data.json").read_text(encoding="utf-8"))
g = next(i for i in d["items"] if i["title"] == "Glossary of Terms")
print("keys", g.keys())
print("blocks", len(g.get("blocks") or []))
for b in (g.get("blocks") or [])[:15]:
    print("---", b.get("type"))
    print(b.get("text", "")[:300])
print("\nCHILE")
for it in d["items"]:
    if "Chile Salsa" in it["title"]:
        print(it["title"], it["kind"], "proc", it.get("procedure"), "ings", it.get("ingredients")[:8] if it.get("ingredients") else None)

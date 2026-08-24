"""Inspect word-level layout on a few USDA pages."""
from pathlib import Path
import pymupdf

PDF = Path("USDA-Complete-Guide-to-Home-Canning-2015.pdf")
doc = pymupdf.open(PDF)

def lines_for(page, y_tol=3.5):
    words = page.get_text("words")  # x0,y0,x1,y1,word,block,line,word_no
    words = sorted(words, key=lambda w: (round(w[1] / y_tol), w[0]))
    lines = []
    current_y = None
    current = []
    for w in words:
        y = round(w[1] / y_tol)
        if current_y is None or y == current_y:
            current.append(w)
            current_y = y
        else:
            current.sort(key=lambda x: x[0])
            text = " ".join(x[4] for x in current)
            lines.append((current[0][1], current[0][0], text, current))
            current = [w]
            current_y = y
    if current:
        current.sort(key=lambda x: x[0])
        text = " ".join(x[4] for x in current)
        lines.append((current[0][1], current[0][0], text, current))
    return lines

for pno in [56, 57, 113, 134]:  # 2-6 apple butter, 2-7, veg, meat
    page = doc[pno]
    print(f"\n===== PDF PAGE {pno+1} =====")
    for y, x, text, words in lines_for(page):
        print(f"{y:6.1f} {x:6.1f} | {text}")

"""Preserve financial column positions when OCR omits or corrupts blank cells."""
import re
from collections import OrderedDict


def financial_ocr_text(data: dict) -> str:
    lines = OrderedDict()
    for i, text in enumerate(data["text"]):
        if not text.strip():
            continue
        key = tuple(data[field][i] for field in ("block_num", "par_num", "line_num"))
        lines.setdefault(key, []).append({
            "text": text.strip(), "left": data["left"][i],
            "right": data["left"][i] + data["width"][i],
        })

    anchors = []
    output = []
    for words in lines.values():
        words.sort(key=lambda word: word["left"])
        raw = " ".join(word["text"] for word in words)
        years = [word for word in words if re.fullmatch(r'(?:FY)?20\d{2}', word["text"], re.I)]
        header_tokens = r'(?:NOTES?|FY20\d{2}|20\d{2}|\d{1,2}|JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC|%|[|:])'
        if len(years) >= 2 and all(re.fullmatch(header_tokens, word["text"], re.I) for word in words):
            anchors = [word["right"] for word in words if word in years or word["text"] == '%']
            output.append(raw)
            continue
        if len(anchors) < 2:
            output.append(raw)
            continue

        gaps = [b - a for a, b in zip(anchors, anchors[1:])]
        if min(gaps) <= 0:
            output.append(raw)
            continue
        first_boundary = anchors[0] - gaps[0] * 0.55
        amounts = [word for word in words if word["right"] >= first_boundary]
        numeric = r'(?:\(?-?\d[\d,.]*\)?%?|[-\u2013\u2014=])'
        if not any(re.fullmatch(numeric, word["text"]) for word in amounts):
            output.append(raw)
            continue
        # Prose stretching across a page is not a table row.
        if any(re.search(r'[A-Za-z]{3}', word["text"]) and not word["text"].endswith('%') for word in amounts):
            output.append(raw)
            continue
        cells = [[] for _ in anchors]
        for word in amounts:
            column = min(range(len(anchors)), key=lambda i: abs(anchors[i] - word["right"]))
            token = word["text"]
            if token == '=':
                token = '-'
            if token != '|':
                cells[column].append(token)
        prefix = " ".join(word["text"] for word in words if word["right"] < first_boundary)
        # An empty/unreadable cell stays unavailable; it never moves a later
        # amount into that year and is never converted to an invented zero.
        values = [" ".join(cell) if cell else '-' for cell in cells]
        output.append(" ".join([prefix, *values]).strip())
    return "\n".join(output)

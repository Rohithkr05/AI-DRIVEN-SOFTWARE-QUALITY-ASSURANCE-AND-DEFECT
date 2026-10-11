# ============================================================
# HTML & CSS SOFTWARE METRIC EXTRACTOR
# ============================================================
# This module extracts software quality metrics from HTML (.html, .htm)
# and CSS (.css) source files and maps them to KC1-compatible
# feature vectors for CodeGuard AI analysis.
# ============================================================

import math
import re
from pathlib import Path


def extract_html_metrics(file_path):
    """
    Extract structural metrics from an HTML document.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        source_code = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            source_code = file_path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            source_code = file_path.read_text(encoding="latin-1")

    lines = source_code.splitlines()
    loc = len(lines)
    blank_lines = sum(1 for line in lines if not line.strip())

    # HTML Comments <!-- ... -->
    comments = len(re.findall(r"<!--[\s\S]*?-->", source_code))
    code_lines = max(0, loc - blank_lines - comments)

    # Clean comments
    clean_code = re.sub(r"<!--[\s\S]*?-->", " ", source_code)

    # Interactive and branch elements (forms, inputs, anchors, buttons, selects, dialogs)
    interactive_tags = re.findall(
        r"<\s*(?:form|input|select|button|a|details|dialog|textarea|option)\b",
        clean_code,
        flags=re.IGNORECASE,
    )
    branch_count = len(interactive_tags)
    total_complexity = max(1, 1 + branch_count)

    # Tags and attributes for Halstead estimation
    tags = re.findall(r"<\s*([a-zA-Z0-9\-]+)", clean_code)
    attributes = re.findall(r"\b([a-zA-Z0-9\-]+)\s*=", clean_code)

    n1 = len(set(tags)) or 1
    n2 = len(set(attributes)) or 1
    N1 = len(tags) or 1
    N2 = len(attributes) or 1

    vocabulary = n1 + n2
    length = N1 + N2
    volume = length * math.log2(vocabulary) if vocabulary > 0 else 0
    difficulty = (n1 / 2.0) * (N2 / float(n2)) if n2 > 0 else 0
    effort = difficulty * volume
    time = effort / 18.0
    bugs = volume / 3000.0 if volume > 0 else 0

    return {
        "loc": loc,
        "v(g)": total_complexity,
        "ev(g)": total_complexity,
        "iv(g)": max(1, total_complexity // 2),
        "n": length,
        "v": round(volume, 2),
        "l": round(1.0 / difficulty, 4) if difficulty > 0 else 0,
        "d": round(difficulty, 2),
        "i": round(volume / difficulty, 2) if difficulty > 0 else 0,
        "e": round(effort, 2),
        "b": round(bugs, 4),
        "t": round(time, 2),
        "lOCode": code_lines,
        "lOComment": comments,
        "lOBlank": blank_lines,
        "locCodeAndComment": code_lines + comments,
        "uniq_Op": n1,
        "uniq_Opnd": n2,
        "total_Op": N1,
        "total_Opnd": N2,
        "branchCount": branch_count,
    }


def extract_css_metrics(file_path):
    """
    Extract structural metrics from a CSS stylesheet.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        source_code = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            source_code = file_path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            source_code = file_path.read_text(encoding="latin-1")

    lines = source_code.splitlines()
    loc = len(lines)
    blank_lines = sum(1 for line in lines if not line.strip())

    # CSS Comments /* ... */
    comments = len(re.findall(r"/\*[\s\S]*?\*/", source_code))
    code_lines = max(0, loc - blank_lines - comments)

    clean_code = re.sub(r"/\*[\s\S]*?\*/", " ", source_code)

    # Branches in CSS: media queries (@media, @supports, @container), pseudo-classes (:hover, :active, :nth-child)
    media_queries = len(re.findall(r"@(?:media|supports|container)\b", clean_code, flags=re.IGNORECASE))
    pseudo_classes = len(re.findall(r"::(?:before|after)|:(?:hover|focus|active|visited|nth-child|not|is|where)\b", clean_code))
    branch_count = media_queries + pseudo_classes
    total_complexity = max(1, 1 + branch_count)

    # Selectors and declarations for Halstead estimation
    selectors = re.findall(r"([^{}]+)\{", clean_code)
    properties = re.findall(r"\b([a-zA-Z\-]+)\s*:", clean_code)

    n1 = len(set(properties)) or 1
    n2 = len(set(s.strip() for s in selectors if s.strip())) or 1
    N1 = len(properties) or 1
    N2 = len(selectors) or 1

    vocabulary = n1 + n2
    length = N1 + N2
    volume = length * math.log2(vocabulary) if vocabulary > 0 else 0
    difficulty = (n1 / 2.0) * (N2 / float(n2)) if n2 > 0 else 0
    effort = difficulty * volume
    time = effort / 18.0
    bugs = volume / 3000.0 if volume > 0 else 0

    return {
        "loc": loc,
        "v(g)": total_complexity,
        "ev(g)": total_complexity,
        "iv(g)": max(1, total_complexity // 2),
        "n": length,
        "v": round(volume, 2),
        "l": round(1.0 / difficulty, 4) if difficulty > 0 else 0,
        "d": round(difficulty, 2),
        "i": round(volume / difficulty, 2) if difficulty > 0 else 0,
        "e": round(effort, 2),
        "b": round(bugs, 4),
        "t": round(time, 2),
        "lOCode": code_lines,
        "lOComment": comments,
        "lOBlank": blank_lines,
        "locCodeAndComment": code_lines + comments,
        "uniq_Op": n1,
        "uniq_Opnd": n2,
        "total_Op": N1,
        "total_Opnd": N2,
        "branchCount": branch_count,
    }

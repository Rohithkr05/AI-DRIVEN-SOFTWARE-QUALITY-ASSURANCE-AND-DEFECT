# ============================================================
# JAVASCRIPT & TYPESCRIPT SOFTWARE METRIC EXTRACTOR
# ============================================================
# This module extracts software quality metrics from JavaScript
# source files (.js, .jsx, .mjs, .cjs) and produces the KC1-compatible
# feature vector required by the CodeGuard AI defect model.
# ============================================================

import math
import re
from pathlib import Path
from collections import Counter


JS_KEYWORDS = {
    "async", "await", "break", "case", "catch", "class", "const",
    "continue", "debugger", "default", "delete", "do", "else",
    "export", "extends", "finally", "for", "function", "if",
    "import", "in", "instanceof", "let", "new", "return", "super",
    "switch", "this", "throw", "try", "typeof", "var", "void",
    "while", "with", "yield", "null", "undefined", "true", "false",
}

JS_OPERATORS = {
    "+", "-", "*", "/", "%", "**",
    "=", "+=", "-=", "*=", "/=", "%=", "**=",
    "&=", "|=", "^=", "<<=", ">>=", ">>>=",
    "==", "!=", "===", "!==", ">", "<", ">=", "<=",
    "&&", "||", "??", "!", "?", ":",
    "&", "|", "^", "~", "<<", ">>", ">>>",
    "++", "--", ".", "=>",
}


def extract_js_metrics(file_path):
    """
    Extract software quality metrics from a JavaScript / JSX source file.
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

    # Count comments
    multi_comment_lines = len(re.findall(r"/\*[\s\S]*?\*/", source_code))
    single_comment_lines = sum(1 for line in lines if line.strip().startswith("//"))
    comment_lines = single_comment_lines + multi_comment_lines
    code_lines = max(0, loc - blank_lines - comment_lines)

    # Clean code for lexical and complexity analysis
    clean_code = re.sub(r"/\*[\s\S]*?\*/", " ", source_code)
    clean_code = re.sub(r"//.*", " ", clean_code)
    clean_code = re.sub(r'"(?:\\.|[^"\\])*"', '""', clean_code)
    clean_code = re.sub(r"'(?:\\.|[^'\\])*'", "''", clean_code)
    clean_code = re.sub(r"`(?:\\.|[^`\\])*`", "``", clean_code)

    # Cyclomatic Complexity calculation
    # Base = 1
    # Count decision points
    branch_patterns = [
        r"\bif\s*\(",
        r"\belse\s+if\s*\(",
        r"\bfor\s*\(",
        r"\bwhile\s*\(",
        r"\bcatch\s*\(",
        r"\bcase\s+[^:]+:",
        r"\&\&",
        r"\|\|",
        r"\?\?",
        r"\?[^:]+:",  # ternary
    ]

    branch_count = 0
    for pat in branch_patterns:
        branch_count += len(re.findall(pat, clean_code))

    total_complexity = max(1, 1 + branch_count)

    # Halstead Metrics estimation
    # Extract identifiers (operands) and operators
    words = re.findall(r"\b[A-Za-z_$][A-Za-z0-9_$]*\b", clean_code)
    operators_found = []
    operands_found = []

    for word in words:
        if word in JS_KEYWORDS:
            operators_found.append(word)
        else:
            operands_found.append(word)

    # Match symbolic operators
    for op in sorted(JS_OPERATORS, key=len, reverse=True):
        count = clean_code.count(op)
        if count > 0:
            operators_found.extend([op] * count)

    n1 = len(set(operators_found)) or 1
    n2 = len(set(operands_found)) or 1
    N1 = len(operators_found) or 1
    N2 = len(operands_found) or 1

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
        "lOComment": comment_lines,
        "lOBlank": blank_lines,
        "locCodeAndComment": code_lines + comment_lines,
        "uniq_Op": n1,
        "uniq_Opnd": n2,
        "total_Op": N1,
        "total_Opnd": N2,
        "branchCount": branch_count,
    }

# ============================================================
# JAVA SOFTWARE METRIC EXTRACTOR
# ============================================================

import re
import sys
from pathlib import Path


# ============================================================
# JAVA KEYWORDS
# ============================================================

JAVA_KEYWORDS = {
    "abstract", "assert", "boolean", "break", "byte",
    "case", "catch", "char", "class", "const", "continue",
    "default", "do", "double", "else", "enum", "extends",
    "final", "finally", "float", "for", "goto", "if",
    "implements", "import", "instanceof", "int", "interface",
    "long", "native", "new", "package", "private",
    "protected", "public", "return", "short", "static",
    "strictfp", "super", "switch", "synchronized", "this",
    "throw", "throws", "transient", "try", "void", "volatile",
    "while", "true", "false", "null"
}


# ============================================================
# JAVA OPERATORS
# ============================================================

JAVA_OPERATORS = {
    "+", "-", "*", "/", "%",

    "=", "+=", "-=", "*=", "/=", "%=",

    "==", "!=", ">", "<", ">=", "<=",

    "&&", "||", "!",

    "++", "--",

    "&", "|", "^", "~",

    "<<", ">>", ">>>",

    "<<=", ">>=", ">>>=",

    "&=", "|=", "^=",

    "?", ":",

    "new",
    "return",
    "throw",
    "instanceof"
}


# ============================================================
# REMOVE COMMENTS
# ============================================================

def remove_comments(source_code):
    """
    Remove Java single-line and multi-line comments.
    """

    source_code = re.sub(
        r"/\*.*?\*/",
        "",
        source_code,
        flags=re.DOTALL
    )

    source_code = re.sub(
        r"//.*",
        "",
        source_code
    )

    return source_code


# ============================================================
# CALCULATE HALSTEAD METRICS
# ============================================================

def calculate_halstead(
    operators,
    operands
):

    unique_operators = len(set(operators))
    unique_operands = len(set(operands))

    total_operators = len(operators)
    total_operands = len(operands)

    vocabulary = (
        unique_operators +
        unique_operands
    )

    length = (
        total_operators +
        total_operands
    )

    if vocabulary > 0:
        volume = (
            length *
            (
                0
                if vocabulary == 0
                else
                __import__("math").log2(vocabulary)
            )
        )
    else:
        volume = 0

    if unique_operands > 0:
        difficulty = (
            (unique_operators / 2)
            *
            (total_operands / unique_operands)
        )
    else:
        difficulty = 0

    effort = volume * difficulty

    time = effort / 18 if effort else 0

    bugs = volume / 3000 if volume else 0

    return {
        "uniq_Op": unique_operators,
        "uniq_Opnd": unique_operands,
        "total_Op": total_operators,
        "total_Opnd": total_operands,
        "n": length,
        "v": volume,
        "d": difficulty,
        "e": effort,
        "t": time,
        "b": bugs
    }


# ============================================================
# EXTRACT JAVA TOKENS
# ============================================================

def extract_tokens(source_code):

    token_pattern = r"""
        "(?:\\.|[^"\\])*"
        |
        '(?:\\.|[^'\\])*'
        |
        [A-Za-z_$][A-Za-z0-9_$]*
        |
        \d+(?:\.\d+)?
        |
        >>>=
        |
        >>=
        |
        <<=
        |
        ==
        |
        !=
        |
        >=
        |
        <=
        |
        &&
        |
        \|\|
        |
        \+\+
        |
        --
        |
        \+=
        |
        -=
        |
        \*=
        |
        /=
        |
        %=
        |
        &=
        |
        \|=
        |
        \^=
        |
        >>>
        |
        >>
        |
        <<
        |
        [+\-*/%=&|^~!<>?:]
    """

    return re.findall(
        token_pattern,
        source_code,
        flags=re.VERBOSE
    )


# ============================================================
# COUNT BRANCHES
# ============================================================

def calculate_branch_count(source_code):

    branch_patterns = [

        r"\bif\s*\(",

        r"\bfor\s*\(",

        r"\bwhile\s*\(",

        r"\bswitch\s*\(",

        r"\bcase\s+",

        r"\bcatch\s*\(",

        r"\belse\s+if\s*\(",

        r"\?\s*"
    ]

    count = 0

    for pattern in branch_patterns:

        count += len(
            re.findall(
                pattern,
                source_code
            )
        )

    # Count additional logical decisions.
    count += len(
        re.findall(
            r"&&|\|\|",
            source_code
        )
    )

    return count


# ============================================================
# CALCULATE CYCLOMATIC COMPLEXITY
# ============================================================

def calculate_complexity(source_code):

    complexity = 1

    complexity_patterns = [

        r"\bif\s*\(",

        r"\belse\s+if\s*\(",

        r"\bfor\s*\(",

        r"\bwhile\s*\(",

        r"\bcase\s+",

        r"\bcatch\s*\(",

        r"\?\s*",

        r"&&",

        r"\|\|"
    ]

    for pattern in complexity_patterns:

        complexity += len(
            re.findall(
                pattern,
                source_code
            )
        )

    return complexity


# ============================================================
# COUNT CODE LINES
# ============================================================

def count_lines(source_code):

    lines = source_code.splitlines()

    loc = 0
    blank = 0
    comments = 0
    code_lines = 0

    inside_comment = False

    for line in lines:

        stripped = line.strip()

        if not stripped:

            blank += 1

            continue

        if stripped.startswith("/*"):

            comments += 1

            if "*/" not in stripped[2:]:

                inside_comment = True

            continue

        if inside_comment:

            comments += 1

            if "*/" in stripped:

                inside_comment = False

            continue

        if stripped.startswith("//"):

            comments += 1

            continue

        code_lines += 1

    loc = len(lines)

    return {
        "loc": loc,
        "lOCode": code_lines,
        "lOComment": comments,
        "lOBlank": blank,
        "locCodeAndComment": code_lines + comments
    }


# ============================================================
# JAVA METRIC EXTRACTION
# ============================================================

def extract_java_metrics(file_path):

    """
    Extract Java source-code metrics and convert them
    into the KC1-compatible feature format used by
    the existing XGBoost model.
    """

    file_path = Path(file_path)

    if not file_path.exists():

        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    if file_path.suffix.lower() != ".java":

        raise ValueError(
            "Java metric extractor requires a .java file."
        )

    try:
        source_code = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            source_code = file_path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            source_code = file_path.read_text(encoding="latin-1")

    if not source_code.strip():

        raise ValueError(
            "The Java source file is empty."
        )

    # --------------------------------------------------------
    # SOURCE WITHOUT COMMENTS
    # --------------------------------------------------------

    clean_source = remove_comments(
        source_code
    )

    # --------------------------------------------------------
    # TOKEN EXTRACTION
    # --------------------------------------------------------

    tokens = extract_tokens(
        clean_source
    )

    operators = []
    operands = []

    for token in tokens:

        if token in JAVA_OPERATORS:

            operators.append(token)

        elif token in JAVA_KEYWORDS:

            # Selected Java keywords act as operators
            # in the Halstead representation.

            if token in {
                "new",
                "return",
                "throw",
                "instanceof"
            }:

                operators.append(token)

        elif (
            token.startswith('"')
            or token.startswith("'")
            or re.match(
                r"^\d",
                token
            )
            or re.match(
                r"^[A-Za-z_$]",
                token
            )
        ):

            if token not in JAVA_KEYWORDS:

                operands.append(token)

    # --------------------------------------------------------
    # HALSTEAD
    # --------------------------------------------------------

    halstead = calculate_halstead(
        operators,
        operands
    )

    # --------------------------------------------------------
    # LINE METRICS
    # --------------------------------------------------------

    line_metrics = count_lines(
        source_code
    )

    loc = line_metrics["loc"]

    # --------------------------------------------------------
    # COMPLEXITY
    # --------------------------------------------------------

    complexity = calculate_complexity(
        clean_source
    )

    # --------------------------------------------------------
    # BRANCH COUNT
    # --------------------------------------------------------

    branch_count = calculate_branch_count(
        clean_source
    )

    # --------------------------------------------------------
    # ADDITIONAL KC1 VALUES
    # --------------------------------------------------------

    unique_operators = halstead["uniq_Op"]

    unique_operands = halstead["uniq_Opnd"]

    total_operators = halstead["total_Op"]

    total_operands = halstead["total_Opnd"]

    volume = halstead["v"]

    difficulty = halstead["d"]

    effort = halstead["e"]

    time = halstead["t"]

    bugs = halstead["b"]

    # --------------------------------------------------------
    # KC1-COMPATIBLE METRICS
    # --------------------------------------------------------

    metrics = {

        "loc": loc,

        "v(g)": complexity,

        "ev(g)": complexity,

        "iv(g)": complexity,

        "n": halstead["n"],

        "v": volume,

        "l": (
            volume / halstead["n"]
            if halstead["n"] > 0
            else 0
        ),

        "d": difficulty,

        "i": (
            volume / loc
            if loc > 0
            else 0
        ),

        "e": effort,

        "b": bugs,

        "t": time,

        "lOCode": line_metrics["lOCode"],

        "lOComment": line_metrics["lOComment"],

        "lOBlank": line_metrics["lOBlank"],

        "locCodeAndComment":
            line_metrics["locCodeAndComment"],

        "uniq_Op": unique_operators,

        "uniq_Opnd": unique_operands,

        "total_Op": total_operators,

        "total_Opnd": total_operands,

        "branchCount": branch_count
    }

    return metrics


# ============================================================
# TEST MODE
# ============================================================

if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "Usage: python java_metric_extractor.py "
            "<java_file>"
        )

        sys.exit(1)

    file_path = sys.argv[1]

    try:

        metrics = extract_java_metrics(
            file_path
        )

        print()
        print("=" * 60)
        print("JAVA SOFTWARE METRIC ANALYSIS")
        print("=" * 60)

        print(
            f"\nFile: {file_path}\n"
        )

        for name, value in metrics.items():

            print(
                f"{name:<25}: {value}"
            )

        print()
        print("=" * 60)

    except Exception as error:

        print(
            f"\nERROR: {error}"
        )

        sys.exit(1)
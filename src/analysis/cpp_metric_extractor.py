# ============================================================
# C & C++ SOFTWARE METRIC EXTRACTOR
# ============================================================
# This module extracts software quality metrics from C and C++
# source files (.c, .cpp, .cc, .cxx, .h, .hpp) and converts
# them into the KC1-compatible feature vector format required
# by the CodeGuard AI XGBoost defect prediction model.
# ============================================================

import math
import re
import sys
from pathlib import Path


# ============================================================
# C & C++ KEYWORDS
# ============================================================

CPP_KEYWORDS = {
    # C89 / C99 / C11 keywords
    "auto", "break", "case", "char", "const", "continue",
    "default", "do", "double", "else", "enum", "extern",
    "float", "for", "goto", "if", "inline", "int", "long",
    "register", "restrict", "return", "short", "signed",
    "sizeof", "static", "struct", "switch", "typedef",
    "union", "unsigned", "void", "volatile", "while",
    "_Bool", "_Complex", "_Imaginary", "_Generic", "_Static_assert",

    # C++98 / C++11 / C++17 / C++20 keywords
    "alignas", "alignof", "asm", "bool", "catch", "class",
    "concept", "consteval", "constexpr", "constinit", "co_await",
    "co_return", "co_yield", "decltype", "delete", "dynamic_cast",
    "explicit", "export", "false", "friend", "mutable",
    "namespace", "new", "noexcept", "nullptr", "operator",
    "private", "protected", "public", "reinterpret_cast",
    "requires", "static_assert", "static_cast", "template",
    "this", "thread_local", "throw", "true", "try",
    "typeid", "typename", "using", "virtual",

    # C++ alternative operator representations
    "and", "and_eq", "bitand", "bitor", "compl", "not",
    "not_eq", "or", "or_eq", "xor", "xor_eq"
}


# ============================================================
# C & C++ OPERATORS
# ============================================================

CPP_OPERATORS = {
    # Arithmetic
    "+", "-", "*", "/", "%",

    # Assignment
    "=", "+=", "-=", "*=", "/=", "%=",
    "&=", "|=", "^=", "<<=", ">>=",

    # Relational & Equality
    "==", "!=", ">", "<", ">=", "<=",

    # Logical
    "&&", "||", "!",

    # Increment / Decrement
    "++", "--",

    # Bitwise
    "&", "|", "^", "~", "<<", ">>",

    # Member selection & Pointer
    "->", ".", "::", ".*", "->*",

    # Conditional / Scope
    "?", ":",

    # Keywords that act as operators in Halstead representation
    "new", "delete", "return", "throw", "sizeof", "typeid", "alignof"
}

# Supported file extensions for C and C++
SUPPORTED_EXTENSIONS = {".c", ".cpp", ".cc", ".cxx", ".h", ".hpp", ".hxx"}


# ============================================================
# REMOVE COMMENTS SAFELY (Preserving string literals)
# ============================================================

def remove_comments(source_code: str) -> str:
    """
    Remove C/C++ single-line (//) and multi-line (/* ... */) comments
    without accidentally stripping comment-like tokens inside string or
    character literals.
    """
    def replacer(match):
        token = match.group(0)
        if token.startswith('/'):
            # Replace comment with space so adjacent tokens don't merge
            return ' '
        # Preserve string and character literals
        return token

    pattern = re.compile(
        r'//[^\r\n]*'                       # Single-line comment
        r'|/\*[\s\S]*?\*/'                 # Multi-line comment
        r'|"(?:\\.|[^"\\])*"'              # String literal
        r'|\'(?:\\.|[^\'\\])*\'',           # Character literal
        re.MULTILINE
    )
    return pattern.sub(replacer, source_code)


# ============================================================
# LINE METRICS CALCULATION
# ============================================================

def count_lines(source_code: str) -> dict:
    """
    Count total physical lines (LOC), executable code lines (lOCode),
    comment lines (lOComment), blank lines (lOBlank), and combined
    code + comment lines.
    """
    lines = source_code.splitlines()

    total_loc = len(lines)
    blank_lines = 0
    comment_lines = 0
    code_lines = 0
    inside_block_comment = False

    for line in lines:
        stripped = line.strip()

        if not stripped:
            blank_lines += 1
            continue

        # Check if inside multi-line comment
        if inside_block_comment:
            comment_lines += 1
            if "*/" in stripped:
                inside_block_comment = False
                # If there is code after closing */, count as code too
                after_comment = stripped.split("*/", 1)[1].strip()
                if after_comment and not after_comment.startswith("//"):
                    code_lines += 1
            continue

        # Block comment starts on this line
        if stripped.startswith("/*"):
            comment_lines += 1
            if "*/" not in stripped[2:]:
                inside_block_comment = True
            else:
                after_comment = stripped.split("*/", 1)[1].strip()
                if after_comment and not after_comment.startswith("//"):
                    code_lines += 1
            continue

        # Single-line comment only
        if stripped.startswith("//"):
            comment_lines += 1
            continue

        # Line contains code, check for trailing inline comment
        code_lines += 1
        if "//" in stripped or "/*" in stripped:
            comment_lines += 1
            if "/*" in stripped and "*/" not in stripped:
                inside_block_comment = True

    return {
        "loc": total_loc,
        "lOCode": code_lines,
        "lOComment": comment_lines,
        "lOBlank": blank_lines,
        "locCodeAndComment": code_lines + comment_lines
    }


# ============================================================
# TOKEN EXTRACTION
# ============================================================

def extract_tokens(clean_source: str) -> list:
    """
    Extract lexical tokens from clean C/C++ source code
    (comments already stripped).
    """
    token_pattern = r"""
        "(?:\\.|[^"\\])*"                   # String literals
        |
        '(?:\\.|[^'\\])*'                   # Character literals
        |
        \#[A-Za-z_][A-Za-z0-9_]*            # Preprocessor directives (#include, #define)
        |
        0[xX][0-9a-fA-F]+[uUlL]*            # Hexadecimal numbers
        |
        \d+(?:\.\d+)?(?:[eE][+-]?\d+)?[fFlLuU]* # Numbers (decimals, floats)
        |
        [A-Za-z_$][A-Za-z0-9_$]*            # Identifiers and keywords
        |
        ->\*                                # Pointer-to-member operator ->*
        |
        \.\*                                # Pointer-to-member operator .*
        |
        ->                                  # Arrow operator ->
        |
        ::                                  # Scope resolution ::
        |
        <<=                                 # Bitwise left-shift assign <<=
        |
        >>=                                 # Bitwise right-shift assign >>=
        |
        ==                                  # Equality ==
        |
        !=                                  # Inequality !=
        |
        >=                                  # Greater than or equal >=
        |
        <=                                  # Less than or equal <=
        |
        &&                                  # Logical AND &&
        |
        \|\|                                # Logical OR ||
        |
        \+\+                                # Increment ++
        |
        --                                  # Decrement --
        |
        \+=                                 # Add assign +=
        |
        -=                                  # Sub assign -=
        |
        \*=                                 # Mul assign *=
        |
        /=                                  # Div assign /=
        |
        %=                                  # Mod assign %=
        |
        &=                                  # Bitwise AND assign &=
        |
        \|=                                 # Bitwise OR assign |=
        |
        \^=                                 # Bitwise XOR assign ^=
        |
        <<                                  # Left shift <<
        |
        >>                                  # Right shift >>
        |
        [+\-*/%=&|^~!<>?:]                  # Single-character operators
    """

    return re.findall(token_pattern, clean_source, flags=re.VERBOSE)


# ============================================================
# HALSTEAD METRIC CALCULATION
# ============================================================

def calculate_halstead(operators: list, operands: list) -> dict:
    """
    Calculate standard Halstead metrics from lists of operators and operands.
    """
    unique_operators = len(set(operators))
    unique_operands = len(set(operands))

    total_operators = len(operators)
    total_operands = len(operands)

    vocabulary = unique_operators + unique_operands
    length = total_operators + total_operands

    if vocabulary > 0:
        volume = length * math.log2(vocabulary)
    else:
        volume = 0.0

    if unique_operands > 0:
        difficulty = (unique_operators / 2.0) * (total_operands / float(unique_operands))
    else:
        difficulty = 0.0

    effort = volume * difficulty
    time = effort / 18.0 if effort > 0 else 0.0
    bugs = volume / 3000.0 if volume > 0 else 0.0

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
# CYCLOMATIC COMPLEXITY (McCabe)
# ============================================================

def calculate_complexity(clean_source: str) -> int:
    """
    Calculate McCabe Cyclomatic Complexity for C/C++ code.
    Complexity starts at base 1, plus 1 for each decision point:
    - if (including else if)
    - for
    - while (including do-while)
    - case
    - catch
    - ternary operator ?
    - logical AND (&&)
    - logical OR (||)
    """
    complexity = 1

    decision_patterns = [
        r"\bif\s*\(",         # if (...) - matches standalone if and else if once
        r"\bfor\s*\(",        # for (...)
        r"\bwhile\s*\(",      # while (...) - covers while and do-while loops
        r"\bcase\s+",         # case <val>:
        r"\bcatch\s*\(",      # catch (...)
        r"\?\s*",             # Ternary operator ?
        r"&&",                # Logical AND
        r"\|\|"               # Logical OR
    ]

    for pattern in decision_patterns:
        matches = re.findall(pattern, clean_source)
        complexity += len(matches)

    return complexity


# ============================================================
# BRANCH COUNT
# ============================================================

def calculate_branch_count(clean_source: str) -> int:
    """
    Calculate branch count consistently with the KC1 / project conventions.
    Counts branches created by conditional and iterative statements.
    """
    branch_patterns = [
        r"\bif\s*\(",
        r"\bfor\s*\(",
        r"\bwhile\s*\(",
        r"\bswitch\s*\(",
        r"\bcase\s+",
        r"\bcatch\s*\(",
        r"\?\s*"
    ]

    count = 0
    for pattern in branch_patterns:
        count += len(re.findall(pattern, clean_source))

    # Add logical compound branches (&&, ||)
    count += len(re.findall(r"&&|\|\|", clean_source))

    return count


# ============================================================
# CORE C/C++ METRIC EXTRACTION
# ============================================================

def extract_cpp_metrics(file_path) -> dict:
    """
    Extract software metrics from a C or C++ source file (.c, .cpp, .cc, .cxx)
    and format them into the standard 21-feature KC1 dictionary compatible
    with the CodeGuard AI XGBoost defect prediction model.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file extension '{suffix}'. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    # Multi-encoding read fallback (UTF-8 -> UTF-8-sig -> Latin-1)
    try:
        source_code = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            source_code = file_path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            source_code = file_path.read_text(encoding="latin-1")

    # If the file is completely empty or whitespace only, return clean 0 metrics
    if not source_code.strip():
        return {
            "loc": 0,
            "v(g)": 1,
            "ev(g)": 1,
            "iv(g)": 1,
            "n": 0,
            "v": 0.0,
            "l": 0.0,
            "d": 0.0,
            "i": 0.0,
            "e": 0.0,
            "b": 0.0,
            "t": 0.0,
            "lOCode": 0,
            "lOComment": 0,
            "lOBlank": 0,
            "locCodeAndComment": 0,
            "uniq_Op": 0,
            "uniq_Opnd": 0,
            "total_Op": 0,
            "total_Opnd": 0,
            "branchCount": 0
        }

    # 1. Line metrics from original source
    line_metrics = count_lines(source_code)
    loc = line_metrics["loc"]

    # 2. Clean source (strip comments safely)
    clean_source = remove_comments(source_code)

    # 3. Cyclomatic complexity & branch count
    complexity = calculate_complexity(clean_source)
    branch_count = calculate_branch_count(clean_source)

    # 4. Tokenization & Halstead operands / operators
    tokens = extract_tokens(clean_source)
    operators = []
    operands = []

    for token in tokens:
        # Preprocessor directives (#include, #define) act as operators in C/C++
        if token.startswith("#"):
            operators.append(token)
        elif token in CPP_OPERATORS:
            operators.append(token)
        elif token in CPP_KEYWORDS:
            # Selected keywords that represent actions or operations
            if token in {"new", "delete", "return", "throw", "sizeof", "typeid", "alignof"}:
                operators.append(token)
        elif (
            token.startswith('"')
            or token.startswith("'")
            or re.match(r"^\d", token)
            or re.match(r"^[A-Za-z_$]", token)
        ):
            if token not in CPP_KEYWORDS:
                operands.append(token)

    halstead = calculate_halstead(operators, operands)

    unique_operators = halstead["uniq_Op"]
    unique_operands = halstead["uniq_Opnd"]
    total_operators = halstead["total_Op"]
    total_operands = halstead["total_Opnd"]
    volume = halstead["v"]
    difficulty = halstead["d"]
    effort = halstead["e"]
    time = halstead["t"]
    bugs = halstead["b"]
    total_length = halstead["n"]

    # Program level approximation (l = volume / n or 1 / difficulty)
    program_level = volume / total_length if total_length > 0 else 0.0

    # Information content / intelligence approximation (i = volume / loc)
    intelligence = volume / loc if loc > 0 else 0.0

    # --------------------------------------------------------
    # 21 KC1-COMPATIBLE FEATURE VECTOR
    # --------------------------------------------------------
    metrics = {
        "loc": loc,
        "v(g)": complexity,
        "ev(g)": complexity,
        "iv(g)": complexity,
        "n": total_length,
        "v": volume,
        "l": program_level,
        "d": difficulty,
        "i": intelligence,
        "e": effort,
        "b": bugs,
        "t": time,
        "lOCode": line_metrics["lOCode"],
        "lOComment": line_metrics["lOComment"],
        "lOBlank": line_metrics["lOBlank"],
        "locCodeAndComment": line_metrics["locCodeAndComment"],
        "uniq_Op": unique_operators,
        "uniq_Opnd": unique_operands,
        "total_Op": total_operators,
        "total_Opnd": total_operands,
        "branchCount": branch_count
    }

    return metrics


def extract_c_metrics(file_path) -> dict:
    """
    Alias for extract_cpp_metrics to explicitly support C source files (.c, .h).
    """
    return extract_cpp_metrics(file_path)


# ============================================================
# CLI TEST MODE
# ============================================================

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python cpp_metric_extractor.py <c_or_cpp_file>")
        sys.exit(1)

    input_path = sys.argv[1]

    try:
        results = extract_cpp_metrics(input_path)

        print("\n" + "=" * 60)
        print("C / C++ SOFTWARE METRIC ANALYSIS")
        print("=" * 60)
        print(f"\nFile: {input_path}\n")

        for key, val in results.items():
            if isinstance(val, float):
                print(f"{key:<25}: {val:.4f}")
            else:
                print(f"{key:<25}: {val}")

        print("\n" + "=" * 60)

    except Exception as err:
        print(f"\nERROR: {err}")
        sys.exit(1)

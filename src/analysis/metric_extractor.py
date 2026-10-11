import ast
import sys
from pathlib import Path

from radon.complexity import cc_visit
from radon.metrics import h_visit
from radon.raw import analyze


def extract_metrics(file_path):
    """
    Extract software metrics from a Python source file.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if file_path.suffix.lower() != ".py":
        raise ValueError("Currently only Python (.py) files are supported.")

    try:
        source_code = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            source_code = file_path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            source_code = file_path.read_text(encoding="latin-1")

    # ---------------------------------------------------------
    # RAW SOURCE CODE METRICS
    # ---------------------------------------------------------

    raw = analyze(source_code)

    loc = raw.loc
    lloc = raw.lloc
    sloc = raw.sloc
    comments = raw.comments
    multi = raw.multi
    blank = raw.blank

    # ---------------------------------------------------------
    # CYCLOMATIC COMPLEXITY
    # ---------------------------------------------------------

    complexity_blocks = cc_visit(source_code)

    if complexity_blocks:
        total_complexity = sum(
            block.complexity
            for block in complexity_blocks
        )
    else:
        total_complexity = 1

    # ---------------------------------------------------------
    # HALSTEAD METRICS
    # ---------------------------------------------------------

    halstead = h_visit(source_code)

    total_operators = 0
    total_operands = 0
    unique_operators = 0
    unique_operands = 0
    volume = 0
    difficulty = 0
    effort = 0
    time = 0
    bugs = 0

    if halstead.total:
        total = halstead.total
        
        unique_operators = total.h1
        unique_operands = total.h2
        total_operators = total.N1
        total_operands = total.N2

        volume = total.volume
        difficulty = total.difficulty
        effort = total.effort
        time = total.time
        bugs = total.bugs

    # ---------------------------------------------------------
    # BRANCH COUNT
    # ---------------------------------------------------------

    try:
        tree = ast.parse(source_code)
    except SyntaxError as error:
        raise ValueError(
            f"Invalid Python source code: {error}"
        )

    branch_count = 0

    for node in ast.walk(tree):

        if isinstance(
            node,
            (
                ast.If,
                ast.For,
                ast.While,
                ast.Try,
                ast.IfExp
            )
        ):
            branch_count += 1

        elif isinstance(node, ast.BoolOp):
            branch_count += len(node.values) - 1

    # ---------------------------------------------------------
    # KC1-STYLE FEATURE VECTOR
    # ---------------------------------------------------------

    metrics = {
        "loc": loc,
        "v(g)": total_complexity,
        "ev(g)": total_complexity,
        "iv(g)": total_complexity,
        "n": total_operators + total_operands,
        "v": volume,
        "l": 0,
        "d": difficulty,
        "i": 0,
        "e": effort,
        "b": bugs,
        "t": time,
        "lOCode": lloc,
        "lOComment": comments,
        "lOBlank": blank,
        "locCodeAndComment": lloc + comments,
        "uniq_Op": unique_operators,
        "uniq_Opnd": unique_operands,
        "total_Op": total_operators,
        "total_Opnd": total_operands,
        "branchCount": branch_count
    }

    return metrics


# =============================================================
# TEST MODE
# =============================================================

if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "Usage: python metric_extractor.py <python_file>"
        )

        sys.exit(1)

    file_path = sys.argv[1]

    try:

        metrics = extract_metrics(file_path)

        print("\n" + "=" * 60)
        print("SOFTWARE METRIC ANALYSIS")
        print("=" * 60)

        print(f"\nFile: {file_path}\n")

        for name, value in metrics.items():

            print(
                f"{name:<25}: {value}"
            )

        print("\n" + "=" * 60)

    except Exception as error:

        print(f"\nERROR: {error}")

        sys.exit(1)
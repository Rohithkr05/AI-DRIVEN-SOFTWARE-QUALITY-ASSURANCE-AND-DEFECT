"""
============================================================
UNIVERSAL, LANGUAGE-AWARE RECOMMENDATIONS TEST SUITE
============================================================
Verifies that CodeGuard AI provides accurate, beginner-friendly,
language-specific recommendations for ANY supported source code
(Python, Java, C, C++, JavaScript, HTML, CSS, Clean Code,
Unsupported Languages, and Incomplete/Missing Metrics).
============================================================
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path
from typing import Any, Dict
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

_TEST_DB_DIR = tempfile.mkdtemp(prefix="codeguard_test_universal_")


@pytest.fixture(autouse=True, scope="module")
def test_database():
    import backend.database as db_module
    orig_db_dir = db_module.DB_DIR
    orig_db_path = db_module.DB_PATH
    orig_reports_dir = db_module.REPORTS_DIR

    test_dir = Path(_TEST_DB_DIR)
    test_db = test_dir / "test_codeguard_universal.db"
    test_reports = test_dir / "reports"
    test_reports.mkdir(exist_ok=True)

    db_module.DB_DIR = test_dir
    db_module.DB_PATH = test_db
    db_module.REPORTS_DIR = test_reports
    db_module.init_db()

    yield db_module

    db_module.DB_DIR = orig_db_dir
    db_module.DB_PATH = orig_db_path
    db_module.REPORTS_DIR = orig_reports_dir
    shutil.rmtree(_TEST_DB_DIR, ignore_errors=True)


from backend.main import app
from src.recommendations.recommendation_engine import (
    RecommendationEngine,
    generate_recommendations,
)
from src.recommendations.language_analyzers import (
    get_language_analyzer,
    PythonAnalyzer,
    JavaAnalyzer,
    CAnalyzer,
    CppAnalyzer,
    JavaScriptAnalyzer,
    HtmlAnalyzer,
    CssAnalyzer,
    GenericMetricAnalyzer,
)


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


# ============================================================
# 1. PYTHON ANALYZER TESTS (Simple, Complex, Clean)
# ============================================================

class TestPythonRecommendations:

    def test_clean_python_code_no_issues(self):
        """Clean, well-documented Python function should produce zero recommendations."""
        source = (
            "def calculate_total(price: float, tax_rate: float) -> float:\n"
            "    '''Compute the total price including tax.'''\n"
            "    if price < 0 or tax_rate < 0:\n"
            "        raise ValueError('Values must be positive')\n"
            "    return price * (1.0 + tax_rate)\n"
        )
        payload = {
            "source_code": source,
            "language": "python",
            "filename": "tax_calculator.py",
            "metrics": {
                "loc": 6,
                "cyclomatic_complexity": 2,
                "branch_count": 2,
                "comments": 2,
                "halstead_volume": 45,
            },
            "ai_analysis": {"defect_probability": 0.05},
            "hybrid_analysis": {"hybrid_score": 0.08},
        }
        recs = generate_recommendations(payload)
        assert len(recs) == 0, f"Expected 0 recommendations for clean Python, got: {[r['title'] for r in recs]}"

    def test_complex_python_code_triggers_ast_issues(self):
        """Python with bare except, swallowed exceptions, and deep nesting must be detected."""
        source = (
            "def process_transactions(records):\n"
            "    for batch in records:\n"
            "        for item in batch:\n"
            "            if item.is_valid():\n"
            "                for sub in item.children:\n"
            "                    if sub.active:\n"
            "                        try:\n"
            "                            sub.execute()\n"
            "                        except:\n"
            "                            pass\n"
        )
        payload = {
            "source_code": source,
            "language": "python",
            "filename": "transaction_processor.py",
            "metrics": {
                "loc": 11,
                "cyclomatic_complexity": 5,
                "branch_count": 5,
                "comments": 0,
            },
        }
        recs = generate_recommendations(payload)
        assert len(recs) >= 2
        titles = [r["title"] for r in recs]
        assert any("Bare Except" in t or "Catch specific errors" in t for t in titles)
        assert any("Deeply Nested" in t or "nested decisions" in t.lower() for t in titles)

        # Verify beginner-friendly 5-part structure
        bare_rec = next(r for r in recs if "Bare Except" in r["title"] or "Catch specific errors" in r["title"])
        assert "What is the problem?" in bare_rec["description"] or bare_rec.get("problem")
        assert bare_rec["problem"] != ""
        assert bare_rec["why_it_matters"] != ""
        assert bare_rec["what_to_do"] != ""
        assert bare_rec["expected_benefit"] != ""
        assert bare_rec["verification_method"] != ""

        # Verify technical details
        tech = bare_rec["evidence"]["technical_details"]
        assert tech["language"] == "Python"
        assert "except" in tech["static_analysis"].lower() or "excepthandler" in tech["static_analysis"].lower()
        assert "Bare Except" in tech["rule"]


# ============================================================
# 2. JAVA ANALYZER TESTS
# ============================================================

class TestJavaRecommendations:

    def test_java_code_with_relevant_issues(self):
        """Java code with empty catch, unclosed streams, and public mutable arrays."""
        java_code = (
            "public class DataExporter {\n"
            "    public int[] cachedScores;\n\n"
            "    public void exportData(String path) {\n"
            "        try {\n"
            "            FileInputStream fis = new FileInputStream(path);\n"
            "            byte[] buffer = new byte[1024];\n"
            "            fis.read(buffer);\n"
            "        } catch (Exception e) {\n"
            "        }\n"
            "    }\n"
            "}\n"
        )
        payload = {
            "source_code": java_code,
            "language": "java",
            "filename": "DataExporter.java",
            "metrics": {"loc": 13, "cyclomatic_complexity": 2, "branch_count": 1},
        }
        recs = generate_recommendations(payload)
        titles = [r["title"] for r in recs]

        # Must flag Java empty catch and unclosed stream
        assert any("Empty Catch" in t or "empty catch block" in t.lower() for t in titles)
        assert any("Resource Management" in t or "Stream" in t or "stream" in t.lower() for t in titles)
        assert any("Public Mutable Field" in t or "Make shared lists and arrays private" in t or "public mutable" in t.lower() for t in titles)

        # Must NOT flag Python, C, or Web rules
        assert not any("malloc" in t.lower() for t in titles)
        assert not any("bare except" in t.lower() for t in titles)
        assert not any("pointer" in t.lower() for t in titles)
        assert not any("accessibility" in t.lower() for t in titles)

        # Check technical details
        catch_rec = next(r for r in recs if "Empty Catch" in r["title"] or "empty catch block" in r["title"].lower())
        assert catch_rec["evidence"]["technical_details"]["language"] == "Java"
        assert "line" in catch_rec["evidence"]["technical_details"]["location"].lower()


# ============================================================
# 3. C ANALYZER TESTS
# ============================================================

class TestCRecommendations:

    def test_c_code_with_relevant_issues(self):
        """C code with gets(), strcpy(), and unchecked malloc()."""
        c_code = (
            "#include <stdio.h>\n"
            "#include <stdlib.h>\n"
            "#include <string.h>\n\n"
            "void process_name() {\n"
            "    char buffer[64];\n"
            "    gets(buffer);\n"
            "    char *copy = (char*)malloc(64);\n"
            "    strcpy(copy, buffer);\n"
            "}\n"
        )
        payload = {
            "source_code": c_code,
            "language": "c",
            "filename": "user_input.c",
            "metrics": {"loc": 10, "cyclomatic_complexity": 1, "branch_count": 1},
        }
        recs = generate_recommendations(payload)
        titles = [r["title"] for r in recs]

        # Must detect unsafe functions gets/strcpy and unchecked malloc
        assert any("Unsafe" in t or "safer alternative" in t.lower() or "gets" in t for t in titles)
        assert any("Unchecked Memory Allocation" in t or "memory was actually provided" in t.lower() or "malloc" in t for t in titles)

        # Check structure
        c_rec = next(r for r in recs if "gets" in r["title"] or "Unsafe" in r["title"] or "safer alternative" in r["title"].lower())
        assert c_rec["priority"] == "CRITICAL"
        assert c_rec["evidence"]["technical_details"]["language"] == "C"

        # Must NOT recommend Java class design or Python docstring rules
        assert not any("Java" in t for t in titles)
        assert not any("virtual destructor" in t.lower() for t in titles)


# ============================================================
# 4. C++ ANALYZER TESTS
# ============================================================

class TestCppRecommendations:

    def test_cpp_code_with_relevant_issues(self):
        """C++ code with raw new, catch by value, and non-virtual destructor."""
        cpp_code = (
            "#include <iostream>\n"
            "#include <exception>\n\n"
            "class BaseProcessor {\n"
            "public:\n"
            "    virtual void process() {}\n"
            "    ~BaseProcessor() {}\n"  # Non-virtual destructor in polymorphic base
            "};\n\n"
            "void execute() {\n"
            "    BaseProcessor* p = new BaseProcessor();\n"
            "    try {\n"
            "        p->process();\n"
            "    } catch (std::exception e) {\n"  # Catch by value slicing
            "        std::cerr << e.what() << std::endl;\n"
            "    }\n"
            "}\n"
        )
        payload = {
            "source_code": cpp_code,
            "language": "cpp",
            "filename": "processor.cpp",
            "metrics": {"loc": 18, "cyclomatic_complexity": 2, "branch_count": 1},
        }
        recs = generate_recommendations(payload)
        titles = [r["title"] for r in recs]

        assert any("Modern C++ Memory Management" in t or "Smart Pointer" in t or "automatic memory tools" in t.lower() or "new" in t.lower() for t in titles)
        assert any("Catch Exception by Value" in t or "Catch errors by reference" in t or "Slicing" in t for t in titles)
        assert any("Non-Virtual Destructor" in t or "virtual cleanup method" in t.lower() for t in titles)

        slice_rec = next(r for r in recs if "Catch Exception" in r["title"] or "Catch errors by reference" in r["title"] or "Slicing" in r["title"])
        assert slice_rec["evidence"]["technical_details"]["language"] == "C++"
        assert "const std::exception&" in slice_rec["what_to_do"]


# ============================================================
# 5. JAVASCRIPT ANALYZER TESTS
# ============================================================

class TestJavaScriptRecommendations:

    def test_js_code_with_relevant_issues(self):
        """JS code with loose equality, unhandled async function, and nested ternaries."""
        js_code = (
            "async function fetchUserData(userId) {\n"
            "    if (userId == null) return null;\n"
            "    const response = await fetch('/api/user/' + userId);\n"
            "    const data = await response.json();\n"
            "    const status = data.active ? data.premium ? 'gold' : 'silver' : 'bronze';\n"
            "    return status;\n"
            "}\n"
        )
        payload = {
            "source_code": js_code,
            "language": "javascript",
            "filename": "api_client.js",
            "metrics": {"loc": 8, "cyclomatic_complexity": 3, "branch_count": 2},
        }
        recs = generate_recommendations(payload)
        titles = [r["title"] for r in recs]

        assert any("Loose Equality" in t or "===" in t for t in titles)
        assert any("Unhandled Async Function" in t or "Async" in t or "try/catch" in t for t in titles)
        assert any("Nested Ternary" in t or "question-mark conditions" in t.lower() for t in titles)

        async_rec = next(r for r in recs if "Async" in r["title"])
        assert async_rec["evidence"]["technical_details"]["language"] == "JavaScript"
        assert "fetchUserData" in async_rec["evidence"]["technical_details"]["location"]


# ============================================================
# 6. HTML & CSS ANALYZER TESTS
# ============================================================

class TestWebRecommendations:

    def test_html_code_with_a11y_and_security_issues(self):
        """HTML with missing img alt, target=_blank without rel, and missing lang."""
        html_code = (
            "<!DOCTYPE html>\n"
            "<html>\n"
            "<head><title>Profile</title></head>\n"
            "<body>\n"
            "    <a href='https://external.com' target='_blank'>External Partner</a>\n"
            "    <img src='avatar.png'>\n"
            "</body>\n"
            "</html>\n"
        )
        payload = {
            "source_code": html_code,
            "language": "html",
            "filename": "profile.html",
            "metrics": {"loc": 9, "cyclomatic_complexity": 1, "branch_count": 1},
        }
        recs = generate_recommendations(payload)
        titles = [r["title"] for r in recs]

        assert any("Image Accessibility" in t or "alt" in t.lower() or "images" in t.lower() for t in titles)
        assert any("External Link Security" in t or "noopener" in t.lower() or "external links" in t.lower() for t in titles)
        assert any("Document Language" in t or "lang" in t.lower() or "language" in t.lower() for t in titles)

    def test_css_code_with_maintainability_issues(self):
        """CSS with !important overuse and rigid fixed pixel layout."""
        css_code = (
            ".main-content {\n"
            "    width: 1200px;\n"
            "    padding: 20px !important;\n"
            "    color: #333 !important;\n"
            "    font-size: 16px !important;\n"
            "}\n"
        )
        payload = {
            "source_code": css_code,
            "language": "css",
            "filename": "layout.css",
            "metrics": {"loc": 7, "cyclomatic_complexity": 1, "branch_count": 1},
        }
        recs = generate_recommendations(payload)
        titles = [r["title"] for r in recs]

        assert any("!important" in t for t in titles)
        assert any("Rigid Fixed-Pixel Layout" in t or "Responsive" in t or "adapt to" in t.lower() for t in titles)


# ============================================================
# 7. CLEAN CODE & NO ACTIONABLE ISSUES
# ============================================================

class TestCleanCodeAcrossLanguages:

    def test_clean_c_returns_no_actionable_recommendations(self):
        c_code = (
            "#include <stdio.h>\n"
            "int add(int a, int b) {\n"
            "    return a + b;\n"
            "}\n"
        )
        payload = {
            "source_code": c_code,
            "language": "c",
            "filename": "math_util.c",
            "metrics": {"loc": 4, "cyclomatic_complexity": 1, "branch_count": 1},
        }
        recs = generate_recommendations(payload)
        assert len(recs) == 0

    def test_clean_javascript_returns_no_actionable_recommendations(self):
        js_code = (
            "function isEven(num) {\n"
            "    if (typeof num !== 'number') {\n"
            "        throw new TypeError('Expected number');\n"
            "    }\n"
            "    return num % 2 === 0;\n"
            "}\n"
        )
        payload = {
            "source_code": js_code,
            "language": "javascript",
            "filename": "math.js",
            "metrics": {"loc": 6, "cyclomatic_complexity": 2, "branch_count": 1},
        }
        recs = generate_recommendations(payload)
        assert len(recs) == 0


# ============================================================
# 8. UNSUPPORTED LANGUAGES & INCOMPLETE METRICS
# ============================================================

class TestUnsupportedAndIncompletePayloads:

    def test_unsupported_language_falls_back_to_generic_analyzer(self):
        """Unsupported language should evaluate generic software metrics without crashing."""
        analyzer = get_language_analyzer("rust", "main.rs")
        assert isinstance(analyzer, GenericMetricAnalyzer)

        payload = {
            "source_code": "fn main() { println!(\"Hello\"); }",
            "language": "rust",
            "filename": "main.rs",
            "metrics": {
                "loc": 150,  # triggers moderate LOC check
                "cyclomatic_complexity": 3,
            },
        }
        recs = generate_recommendations(payload)
        assert len(recs) >= 1
        assert any("Growing Module Size" in r["title"] or "starting to get crowded" in r["title"].lower() for r in recs)
        # Should not crash and should record General language
        assert recs[0]["evidence"]["technical_details"]["language"] in ("General", "rust")

    def test_missing_metrics_does_not_crash(self):
        """Incomplete metrics dictionary should not cause exception."""
        payload = {
            "source_code": "def foo(): pass",
            "language": "python",
            "filename": "foo.py",
            "metrics": {},  # No metrics provided
        }
        recs = generate_recommendations(payload)
        assert isinstance(recs, list)

    def test_none_source_code_handled_gracefully(self):
        """Payload with missing source code should use metric fallback."""
        payload = {
            "metrics": {"loc": 85, "cyclomatic_complexity": 11, "branch_count": 4}
        }
        recs = generate_recommendations(payload)
        assert len(recs) >= 1
        assert any("too complicated" in r["title"].lower() or "High Cyclomatic Complexity" in r["title"] for r in recs)


# ============================================================
# 9. END-TO-END ANALYZE TO RECOMMENDATION API FLOW
# ============================================================

class TestEndToEndUploadAndRecommendations:

    def test_analyze_and_generate_js_file(self, client):
        """Test complete workflow: uploading a JS file to /analyze, then sending to /recommendations/generate."""
        sample_js = (
            "async function getData(id) {\n"
            "    if (id == null) return;\n"
            "    const res = await fetch('/data/' + id);\n"
            "    return await res.json();\n"
            "}\n"
        )
        files = {"file": ("fetcher.js", sample_js.encode("utf-8"), "application/javascript")}
        analyze_res = client.post("/analyze", files=files)
        assert analyze_res.status_code == 200
        analysis_data = analyze_res.json()

        assert "metrics" in analysis_data
        assert analysis_data["metrics"]["loc"] >= 4

        # Now pass to recommendations generator
        gen_res = client.post(
            "/recommendations/generate",
            json={"analysis_data": analysis_data, "save_to_db": False},
        )
        assert gen_res.status_code == 200
        data = gen_res.json()
        assert "recommendations" in data
        assert "optimization_plan" in data

        recs = data["recommendations"]
        assert any("===" in r["title"] or "Async" in r["title"] for r in recs)

    def test_analyze_and_generate_html_file(self, client):
        """Test complete workflow: uploading an HTML file to /analyze, then generating recommendations."""
        sample_html = (
            "<html>\n"
            "<body>\n"
            "    <img src='logo.png'>\n"
            "    <a href='https://google.com' target='_blank'>Search</a>\n"
            "</body>\n"
            "</html>\n"
        )
        files = {"file": ("index.html", sample_html.encode("utf-8"), "text/html")}
        analyze_res = client.post("/analyze", files=files)
        assert analyze_res.status_code == 200
        analysis_data = analyze_res.json()

        gen_res = client.post(
            "/recommendations/generate",
            json={"analysis_data": analysis_data, "save_to_db": False},
        )
        assert gen_res.status_code == 200
        recs = gen_res.json()["recommendations"]
        assert any("Image Accessibility" in r["title"] or "alt" in r["title"].lower() or "images" in r["title"].lower() for r in recs)

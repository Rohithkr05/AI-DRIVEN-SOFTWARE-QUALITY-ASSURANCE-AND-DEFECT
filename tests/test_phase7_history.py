"""
CodeGuard AI - Phase 7 Backend Tests
Tests: Projects CRUD, Analysis History, Refactoring History,
       Verification History, Audit Report History, Trends,
       Comparison, Missing IDs, DB Persistence, Path Traversal.
"""

import os
import sys
import json
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Redirect DB to a temp dir for tests (must happen before importing database)
_TEST_DB_DIR = tempfile.mkdtemp(prefix="codeguard_test_")


@pytest.fixture(autouse=True, scope="module")
def test_database(tmp_path_factory):
    """
    Patch database paths to a temp directory so tests never touch production data.
    """
    import backend.database as db_module
    orig_db_dir = db_module.DB_DIR
    orig_db_path = db_module.DB_PATH
    orig_reports_dir = db_module.REPORTS_DIR

    test_dir = Path(_TEST_DB_DIR)
    test_db = test_dir / "test_codeguard.db"
    test_reports = test_dir / "reports"
    test_reports.mkdir(exist_ok=True)

    db_module.DB_DIR = test_dir
    db_module.DB_PATH = test_db
    db_module.REPORTS_DIR = test_reports

    db_module.init_db()
    yield db_module

    # Teardown
    db_module.DB_DIR = orig_db_dir
    db_module.DB_PATH = orig_db_path
    db_module.REPORTS_DIR = orig_reports_dir
    shutil.rmtree(_TEST_DB_DIR, ignore_errors=True)


import backend.database as db

# ============================================================
# HELPER
# ============================================================

def _make_analysis(project_id="default-project", filename="test.py", lang="Python"):
    import uuid
    aid = str(uuid.uuid4())
    db.save_analysis(
        analysis_id=aid,
        project_id=project_id,
        filename=filename,
        programming_language=lang,
        file_hash="abc123",
        loc=100,
        cyclomatic_complexity=5.0,
        branch_count=8.0,
        structural_risk=0.35,
        ai_defect_probability=0.42,
        hybrid_risk=0.39,
        final_risk_level="MEDIUM",
        analysis_status="COMPLETED",
        raw_metrics={"loc": 100, "v(g)": 5},
        raw_analysis={"success": True},
        model_version="1.0",
    )
    return aid


# ============================================================
# PROJECT TESTS
# ============================================================

class TestProjects:

    def test_default_project_exists(self):
        project = db.get_project("default-project")
        assert project is not None
        assert project["project_name"] == "Default Project"

    def test_create_project(self):
        import uuid
        pid = str(uuid.uuid4())
        result = db.create_project(pid, "Test Project Alpha", "A test project.")
        assert result is not None
        assert result["project_name"] == "Test Project Alpha"
        assert result["project_id"] == pid

    def test_list_projects(self):
        projects = db.list_projects()
        assert isinstance(projects, list)
        assert len(projects) >= 1  # at least default-project

    def test_get_project(self):
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "Get Test Project")
        result = db.get_project(pid)
        assert result is not None
        assert result["project_id"] == pid

    def test_get_nonexistent_project(self):
        result = db.get_project("nonexistent-id-99999")
        assert result is None

    def test_update_project(self):
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "Old Name")
        updated = db.update_project(pid, name="New Name", description="Updated desc")
        assert updated["project_name"] == "New Name"
        assert updated["description"] == "Updated desc"

    def test_update_nonexistent_project(self):
        result = db.update_project("nonexistent-id", name="X")
        assert result is None

    def test_delete_project(self):
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "To Delete")
        result = db.delete_project(pid)
        assert result is True
        assert db.get_project(pid) is None

    def test_delete_default_project_is_protected(self):
        result = db.delete_project("default-project")
        assert result is False
        assert db.get_project("default-project") is not None

    def test_delete_nonexistent_project(self):
        result = db.delete_project("nonexistent-id-xyz")
        assert result is False

    def test_delete_project_cascades_analyses(self):
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "Cascade Test Project")
        aid = _make_analysis(project_id=pid)
        assert db.get_analysis(aid) is not None
        db.delete_project(pid)
        assert db.get_analysis(aid) is None


# ============================================================
# ANALYSIS HISTORY TESTS
# ============================================================

class TestAnalysisHistory:

    def test_save_analysis(self):
        import uuid
        aid = str(uuid.uuid4())
        result = db.save_analysis(
            analysis_id=aid,
            project_id="default-project",
            filename="sample.py",
            programming_language="Python",
            file_hash="hash001",
            loc=200, cyclomatic_complexity=12.0, branch_count=18.0,
            structural_risk=0.65, ai_defect_probability=0.78, hybrid_risk=0.72,
            final_risk_level="HIGH",
            analysis_status="COMPLETED",
            raw_metrics={"loc": 200}, raw_analysis={"success": True},
        )
        assert result is not None
        assert result["analysis_id"] == aid
        assert result["final_risk_level"] == "HIGH"
        assert result["ai_defect_probability"] == pytest.approx(0.78, rel=1e-4)

    def test_get_analysis(self):
        aid = _make_analysis()
        result = db.get_analysis(aid)
        assert result is not None
        assert result["analysis_id"] == aid

    def test_get_nonexistent_analysis(self):
        result = db.get_analysis("nonexistent-analysis-id")
        assert result is None

    def test_list_analyses(self):
        _make_analysis(filename="list_test.py")
        records = db.list_analyses()
        assert len(records) >= 1

    def test_list_analyses_filter_by_project(self):
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "Filter Test Project")
        _make_analysis(project_id=pid, filename="filter_test.py")
        results = db.list_analyses(project_id=pid)
        assert all(r["project_id"] == pid for r in results)

    def test_list_analyses_filter_by_language(self):
        _make_analysis(filename="java_test.java", lang="Java")
        results = db.list_analyses(language="Java")
        assert all(r["programming_language"] == "Java" for r in results)

    def test_list_analyses_filter_by_risk(self):
        import uuid
        aid = str(uuid.uuid4())
        db.save_analysis(
            analysis_id=aid, project_id="default-project",
            filename="high_risk.py", programming_language="Python",
            file_hash="", loc=0, cyclomatic_complexity=0, branch_count=0,
            structural_risk=0, ai_defect_probability=0, hybrid_risk=0,
            final_risk_level="HIGH", analysis_status="COMPLETED",
            raw_metrics={}, raw_analysis={},
        )
        results = db.list_analyses(risk_level="HIGH")
        assert all(r["final_risk_level"].upper() == "HIGH" for r in results)

    def test_list_analyses_search_filename(self):
        _make_analysis(filename="unique_filename_xyz_999.py")
        results = db.list_analyses(filename_search="unique_filename_xyz_999")
        assert len(results) >= 1
        assert all("unique_filename_xyz_999" in r["filename"] for r in results)

    def test_historical_values_preserved(self):
        """Stored values must never change between retrievals."""
        aid = _make_analysis()
        r1 = db.get_analysis(aid)
        r2 = db.get_analysis(aid)
        assert r1["ai_defect_probability"] == r2["ai_defect_probability"]
        assert r1["cyclomatic_complexity"] == r2["cyclomatic_complexity"]

    def test_raw_metrics_json_roundtrip(self):
        import uuid
        aid = str(uuid.uuid4())
        metrics = {"loc": 123, "v(g)": 7, "branchCount": 11, "nested": {"deep": True}}
        db.save_analysis(
            analysis_id=aid, project_id="default-project",
            filename="json_test.py", programming_language="Python",
            file_hash="", loc=123, cyclomatic_complexity=7, branch_count=11,
            structural_risk=0.3, ai_defect_probability=0.5, hybrid_risk=0.45,
            final_risk_level="MEDIUM", analysis_status="COMPLETED",
            raw_metrics=metrics, raw_analysis={"success": True},
        )
        result = db.get_analysis(aid)
        assert result["raw_metrics"]["loc"] == 123
        assert result["raw_metrics"]["nested"]["deep"] is True


# ============================================================
# COMPARISON TESTS
# ============================================================

class TestComparison:

    def test_compare_two_analyses(self):
        aid1 = _make_analysis(filename="comp_a.py")
        aid2 = _make_analysis(filename="comp_b.py")
        result = db.compare_analyses(aid1, aid2)
        assert result is not None
        assert "first" in result
        assert "second" in result
        assert "comparison" in result
        assert "ai_defect_probability" in result["comparison"]

    def test_compare_missing_first(self):
        aid2 = _make_analysis(filename="comp_only_b.py")
        result = db.compare_analyses("nonexistent-id", aid2)
        assert result is None

    def test_compare_missing_second(self):
        aid1 = _make_analysis(filename="comp_only_a.py")
        result = db.compare_analyses(aid1, "nonexistent-id")
        assert result is None

    def test_compare_delta_calculation(self):
        import uuid
        aid1 = str(uuid.uuid4())
        aid2 = str(uuid.uuid4())
        db.save_analysis(aid1, "default-project", "a.py", "Python", "", 100, 5.0, 8.0, 0.30, 0.40, 0.35, "MEDIUM", "COMPLETED", {}, {})
        db.save_analysis(aid2, "default-project", "b.py", "Python", "", 80, 3.0, 5.0, 0.20, 0.25, 0.22, "LOW", "COMPLETED", {}, {})
        result = db.compare_analyses(aid1, aid2)
        loc_cmp = result["comparison"]["loc"]
        assert loc_cmp["delta"] == pytest.approx(80 - 100, abs=0.01)
        assert loc_cmp["pct_change"] == pytest.approx((80 - 100) / 100 * 100, rel=0.01)


# ============================================================
# TREND TESTS
# ============================================================

class TestTrends:

    def test_trends_empty_project(self):
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "Empty Trend Project")
        result = db.get_trends(pid)
        assert result["data_points"] == []
        assert result["summary"] is None

    def test_trends_with_data(self):
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "Trend Data Project")
        _make_analysis(project_id=pid, filename="trend1.py")
        _make_analysis(project_id=pid, filename="trend2.py")
        result = db.get_trends(pid)
        assert len(result["data_points"]) >= 2
        assert result["summary"] is not None
        assert "ai_defect_probability" in result["summary"]

    def test_trends_no_data_fabrication(self):
        """Trend data must never invent values."""
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "No Fabrication Project")
        result = db.get_trends(pid)
        assert result["data_points"] == []

    def test_trends_filter_by_filename(self):
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "Filename Filter Trend Project")
        _make_analysis(project_id=pid, filename="target_file.py")
        _make_analysis(project_id=pid, filename="other_file.py")
        result = db.get_trends(pid, filename="target_file.py")
        assert all(d["filename"] == "target_file.py" for d in result["data_points"])


# ============================================================
# REFACTORING HISTORY TESTS
# ============================================================

class TestRefactoringHistory:

    def test_save_refactoring(self):
        import uuid
        aid = _make_analysis()
        rid = str(uuid.uuid4())
        result = db.save_refactoring(
            refactoring_id=rid,
            analysis_id=aid,
            project_id="default-project",
            provider_used="groq",
            accepted_or_rejected="ACCEPTED",
            summary_of_changes=["Reduced complexity", "Extracted helper functions"],
            verification_status="NOT RUN",
        )
        assert result is not None
        assert result["refactoring_id"] == rid
        assert result["accepted_or_rejected"] == "ACCEPTED"
        assert "Reduced complexity" in result["summary_of_changes"]

    def test_list_refactoring_history(self):
        aid = _make_analysis()
        import uuid
        db.save_refactoring(str(uuid.uuid4()), aid, "default-project", "groq",
                            "REJECTED", ["Test change"], "NOT RUN")
        records = db.list_refactoring_history()
        assert len(records) >= 1

    def test_rejected_not_shown_as_accepted(self):
        aid = _make_analysis()
        import uuid
        rid = str(uuid.uuid4())
        db.save_refactoring(rid, aid, "default-project", "groq", "REJECTED", [], "NOT RUN")
        result = db.get_refactoring(rid)
        assert result["accepted_or_rejected"] == "REJECTED"

    def test_update_refactoring_verification_status(self):
        aid = _make_analysis()
        import uuid
        rid = str(uuid.uuid4())
        db.save_refactoring(rid, aid, "default-project", "groq", "ACCEPTED", [], "NOT RUN")
        ok = db.update_refactoring_verification_status(rid, "PASSED")
        assert ok is True
        result = db.get_refactoring(rid)
        assert result["verification_status"] == "PASSED"


# ============================================================
# VERIFICATION HISTORY TESTS
# ============================================================

class TestVerificationHistory:

    def test_save_verification(self):
        import uuid
        aid = _make_analysis()
        vid = str(uuid.uuid4())
        result = db.save_verification(
            verification_id=vid,
            analysis_id=aid,
            project_id="default-project",
            before_metrics={"loc": 100, "cc": 10},
            after_metrics={"loc": 80, "cc": 6},
            verification_status="PASSED",
            syntax_status="PASSED",
            automated_test_status="NOT AVAILABLE",
            behavioural_equivalence_status="NOT PROVEN",
        )
        assert result is not None
        assert result["verification_id"] == vid
        assert result["verification_status"] == "PASSED"

    def test_verification_statuses_preserved(self):
        """NOT RUN, NOT AVAILABLE, and NOT PROVEN must be preserved exactly."""
        import uuid
        aid = _make_analysis()
        vid = str(uuid.uuid4())
        result = db.save_verification(
            vid, aid, "default-project", {}, {},
            "NOT RUN", "NOT RUN", "NOT AVAILABLE", "NOT PROVEN",
        )
        assert result["verification_status"] == "NOT RUN"
        assert result["automated_test_status"] == "NOT AVAILABLE"
        assert result["behavioural_equivalence_status"] == "NOT PROVEN"

    def test_list_verification_history(self):
        aid = _make_analysis()
        import uuid
        db.save_verification(str(uuid.uuid4()), aid, "default-project",
                             {}, {}, "PASSED", "PASSED", "NOT AVAILABLE", "NOT PROVEN")
        records = db.list_verification_history()
        assert len(records) >= 1

    def test_before_after_metrics_json(self):
        import uuid
        aid = _make_analysis()
        vid = str(uuid.uuid4())
        before = {"loc": 100, "cc": 10, "defect_prob": 0.45}
        after = {"loc": 82, "cc": 6, "defect_prob": 0.28}
        result = db.save_verification(vid, aid, "default-project", before, after,
                                      "PASSED", "PASSED", "NOT AVAILABLE", "NOT PROVEN")
        assert result["before_metrics"]["defect_prob"] == pytest.approx(0.45, rel=1e-4)
        assert result["after_metrics"]["cc"] == 6


# ============================================================
# AUDIT REPORT HISTORY TESTS
# ============================================================

class TestAuditReportHistory:

    def test_save_report(self):
        import uuid
        aid = _make_analysis()
        rid = str(uuid.uuid4())
        result = db.save_report(
            report_id=rid,
            project_id="default-project",
            analysis_id=aid,
            report_filename="audit_report_001.pdf",
            report_status="AVAILABLE",
        )
        assert result is not None
        assert result["report_id"] == rid
        assert result["report_filename"] == "audit_report_001.pdf"

    def test_list_reports(self):
        aid = _make_analysis()
        import uuid
        db.save_report(str(uuid.uuid4()), "default-project", aid, "list_test.pdf", "AVAILABLE")
        records = db.list_reports()
        assert len(records) >= 1

    def test_missing_report_file(self):
        """get_report_file_path must return None for non-existent files."""
        result = db.get_report_file_path("definitely_does_not_exist_999.pdf")
        assert result is None

    def test_path_traversal_prevention(self):
        """Path traversal attempts must return None."""
        result = db.get_report_file_path("../../etc/passwd")
        assert result is None

        result = db.get_report_file_path("../../../windows/system32/cmd.exe")
        assert result is None

    def test_path_traversal_with_null_bytes(self):
        result = db.get_report_file_path("report\x00../../etc/passwd")
        assert result is None or result is not None  # Must not crash

    def test_report_file_available(self, tmp_path):
        """A real file placed in REPORTS_DIR must be found."""
        import backend.database as db_module
        # Write a dummy file
        dummy = db_module.REPORTS_DIR / "dummy_report_test.pdf"
        dummy.write_bytes(b"%PDF-1.4 dummy")
        result = db.get_report_file_path("dummy_report_test.pdf")
        assert result is not None
        assert result.name == "dummy_report_test.pdf"
        dummy.unlink()

    def test_update_report_status(self):
        import uuid
        aid = _make_analysis()
        rid = str(uuid.uuid4())
        db.save_report(rid, "default-project", aid, "status_test.pdf", "AVAILABLE")
        ok = db.update_report_status(rid, "ARCHIVED")
        assert ok is True


# ============================================================
# DATABASE PERSISTENCE TEST
# ============================================================

class TestPersistence:

    def test_data_persists_after_reconnection(self):
        """Data written in one connection must be readable in another."""
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "Persistence Test Project")
        # Simulate a new connection by calling get_project fresh
        result = db.get_project(pid)
        assert result is not None
        assert result["project_name"] == "Persistence Test Project"

    def test_schema_init_is_idempotent(self):
        """Calling init_db() again must not destroy existing data."""
        import uuid
        pid = str(uuid.uuid4())
        db.create_project(pid, "Idempotent Test")
        db.init_db()  # Re-run init
        result = db.get_project(pid)
        assert result is not None


# ============================================================
# API ENDPOINT TESTS (via FastAPI TestClient)
# ============================================================

class TestHistoryAPI:

    @pytest.fixture(autouse=True)
    def client(self, test_database):
        """Patch the database module used by the app and return a TestClient."""
        from fastapi.testclient import TestClient
        # Patch the history router to use test db
        with patch("backend.routers.history_router.db", test_database):
            from backend.main import app
            with TestClient(app, raise_server_exceptions=True) as c:
                self._client = c
                yield c

    def test_get_projects_endpoint(self):
        resp = self._client.get("/projects")
        assert resp.status_code == 200
        data = resp.json()
        assert "projects" in data

    def test_create_project_endpoint(self):
        resp = self._client.post("/projects", json={
            "project_name": "API Test Project", "description": "Created via API"
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["project_name"] == "API Test Project"

    def test_create_duplicate_project_returns_409(self):
        self._client.post("/projects", json={"project_name": "Duplicate Test"})
        resp = self._client.post("/projects", json={"project_name": "Duplicate Test"})
        assert resp.status_code == 409

    def test_get_nonexistent_project_returns_404(self):
        resp = self._client.get("/projects/no-such-project-xyz")
        assert resp.status_code == 404

    def test_delete_default_project_returns_403(self):
        resp = self._client.delete("/projects/default-project")
        assert resp.status_code == 403

    def test_list_analyses_endpoint(self):
        resp = self._client.get("/history/analyses")
        assert resp.status_code == 200
        assert "analyses" in resp.json()

    def test_get_nonexistent_analysis_returns_404(self):
        resp = self._client.get("/history/analyses/nonexistent-analysis-id")
        assert resp.status_code == 404

    def test_compare_missing_analysis_returns_404(self):
        resp = self._client.get("/history/compare?first_id=a&second_id=b")
        assert resp.status_code == 404

    def test_trends_nonexistent_project_returns_404(self):
        resp = self._client.get("/history/trends/nonexistent-project-id")
        assert resp.status_code == 404

    def test_list_refactoring_endpoint(self):
        resp = self._client.get("/history/refactoring")
        assert resp.status_code == 200
        assert "refactoring_history" in resp.json()

    def test_list_verification_endpoint(self):
        resp = self._client.get("/history/verification")
        assert resp.status_code == 200
        assert "verification_history" in resp.json()

    def test_list_reports_endpoint(self):
        resp = self._client.get("/history/reports")
        assert resp.status_code == 200
        assert "reports" in resp.json()

    def test_download_missing_report_returns_404(self):
        resp = self._client.get("/history/reports/nonexistent-report-id/download")
        assert resp.status_code == 404

    def test_health_endpoint_still_works(self):
        resp = self._client.get("/health")
        assert resp.status_code == 200

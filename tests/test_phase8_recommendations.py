"""
CodeGuard AI - Phase 8 Tests
Tests for:
- Recommendation Engine (Rule-based, ML-signal, Historical-pattern)
- Priority Rules & Thresholds
- Evidence Accuracy & Refactoring Hint Previews
- Graceful Handling of Partial / Missing Metrics
- Phased Optimization Plan Generation
- REST API: /recommendations/generate, /recommendations, /recommendations/{id}
- REST API: /recommendations/{id}/status, /recommendations/project/{project_id}
- Status Validation (PENDING, IN_PROGRESS, COMPLETED, DISMISSED)
- Database Persistence & Non-existent Project 404 Handling
- Offline Operation (No Groq LLM dependency)
"""

import os
import sys
import json
import pytest
import tempfile
import shutil
from pathlib import Path

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

_TEST_DB_DIR = tempfile.mkdtemp(prefix="codeguard_test_phase8_")


@pytest.fixture(autouse=True, scope="module")
def test_database():
    """
    Patch database paths to a temp directory so tests never touch production data.
    """
    import backend.database as db_module
    orig_db_dir = db_module.DB_DIR
    orig_db_path = db_module.DB_PATH
    orig_reports_dir = db_module.REPORTS_DIR

    test_dir = Path(_TEST_DB_DIR)
    test_db = test_dir / "test_codeguard_phase8.db"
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


from fastapi.testclient import TestClient
from backend.main import app
import backend.database as db
from src.recommendations.recommendation_engine import (
    RecommendationEngine,
    generate_recommendations,
    generate_optimization_plan,
)


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


# ============================================================
# 1. RECOMMENDATION ENGINE CORE TESTS
# ============================================================

class TestRecommendationEngineCore:

    def test_engine_empty_input_returns_empty(self):
        engine = RecommendationEngine()
        assert engine.generate_recommendations({}) == []
        assert engine.generate_recommendations(None) == []
        assert engine.generate_recommendations([]) == []

    def test_severe_structural_complexity_triggers_critical(self):
        payload = {
            "metrics": {
                "loc": 120,
                "cyclomatic_complexity": 14,
                "branch_count": 10,
                "halstead_volume": 400,
            },
            "ai_analysis": {"defect_probability": 0.20},
            "hybrid_analysis": {"hybrid_score": 0.45, "severe_complexity": True},
        }
        recs = generate_recommendations(payload)
        critical_recs = [r for r in recs if r["priority"] == "CRITICAL"]
        assert len(critical_recs) >= 1
        top = critical_recs[0]
        assert "Some parts of your code are too complicated" in top["title"] or "Critical Structural Complexity" in top["title"]
        assert top["severity"] == "CRITICAL"
        assert top["evidence"]["cyclomatic_complexity"] == 14
        assert top["evidence"]["branch_count"] == 10
        assert "refactoring_hint" in top["evidence"]
        assert top["source_of_recommendation"] == "RULE_BASED"

    def test_high_complexity_alone_triggers_high_priority(self):
        payload = {
            "metrics": {
                "loc": 80,
                "cyclomatic_complexity": 12,
                "branch_count": 4,  # Not severe since branch < 8
            },
            "ai_analysis": {"defect_probability": 0.10},
        }
        recs = generate_recommendations(payload)
        high_recs = [r for r in recs if r["priority"] == "HIGH"]
        assert any("too complicated" in r["title"].lower() or "High Cyclomatic Complexity" in r["title"] for r in high_recs)
        rec = next(r for r in high_recs if "too complicated" in r["title"].lower() or "High Cyclomatic Complexity" in r["title"])
        assert rec["evidence"]["cyclomatic_complexity"] == 12

    def test_moderate_complexity_triggers_medium_priority(self):
        payload = {
            "metrics": {
                "loc": 50,
                "cyclomatic_complexity": 8,
                "branch_count": 3,
            }
        }
        recs = generate_recommendations(payload)
        med_recs = [r for r in recs if r["priority"] == "MEDIUM"]
        assert any("easier to understand" in r["title"].lower() or "Moderate Cyclomatic Complexity" in r["title"] for r in med_recs)

    def test_monolithic_module_loc_thresholds(self):
        # LOC >= 200 -> HIGH
        recs_large = generate_recommendations({"metrics": {"loc": 250}})
        assert any(r["priority"] == "HIGH" and ("grown too large" in r["title"].lower() or "Monolithic Module" in r["title"]) for r in recs_large)

        # 100 <= LOC < 200 -> MEDIUM
        recs_growing = generate_recommendations({"metrics": {"loc": 150}})
        assert any(r["priority"] == "MEDIUM" and ("starting to get crowded" in r["title"].lower() or "Growing Module Size" in r["title"]) for r in recs_growing)

    def test_halstead_volume_thresholds(self):
        # Halstead >= 1000 -> HIGH
        recs_heavy = generate_recommendations({"metrics": {"halstead_volume": 1200}})
        assert any(r["priority"] == "HIGH" and ("complex operations" in r["title"].lower() or "Excessive Halstead" in r["title"]) for r in recs_heavy)

        # 500 <= Halstead < 1000 -> MEDIUM
        recs_mod = generate_recommendations({"metrics": {"halstead_volume": 650}})
        assert any(r["priority"] == "MEDIUM" and ("many calculations" in r["title"].lower() or "Moderate Halstead" in r["title"]) for r in recs_mod)

    def test_ml_defect_probability_triggers(self):
        # Prob >= 0.70 with high hybrid score -> CRITICAL
        payload_crit = {
            "metrics": {"loc": 60},
            "ai_analysis": {"defect_probability": 0.78},
            "hybrid_analysis": {"hybrid_score": 0.74},
        }
        recs_crit = generate_recommendations(payload_crit)
        ml_recs = [r for r in recs_crit if r["source_of_recommendation"] == "ML_SIGNAL"]
        assert len(ml_recs) >= 1
        assert any("patterns that often cause bugs" in r["title"].lower() or "AI Defect Likelihood" in r["title"] for r in ml_recs)
        rec = next(r for r in ml_recs if "patterns that often cause bugs" in r["title"].lower() or "AI Defect Likelihood" in r["title"])
        assert rec["priority"] in ("CRITICAL", "HIGH")
        assert rec["evidence"]["ai_defect_probability"] == 0.78
        assert "not a guaranteed software defect" in rec["description"] or "predicted risk" in rec["description"].lower() or "pattern" in rec["description"].lower()

        # 0.50 <= Prob < 0.70 -> HIGH
        payload_high = {
            "metrics": {"loc": 40},
            "ai_analysis": {"defect_probability": 0.58},
        }
        recs_high = generate_recommendations(payload_high)
        assert any(r["priority"] == "HIGH" and ("review this code carefully" in r["title"].lower() or "Moderate AI Defect Signal" in r["title"]) for r in recs_high)

    def test_documentation_hygiene_triggers_low_priority(self):
        payload = {
            "metrics": {
                "loc": 90,
                "comments": 0,
            }
        }
        recs = generate_recommendations(payload)
        low_recs = [r for r in recs if r["priority"] == "LOW"]
        assert any("helpful explanations" in r["title"].lower() or "Missing Module Documentation" in r["title"] for r in low_recs)

    def test_flattened_metrics_payload_compatibility(self):
        """Engine should support flattened dictionaries where metrics are at top-level."""
        payload = {
            "loc": 85,
            "v(g)": 11,
            "branchCount": 6,
            "ai_defect_probability": 0.35,
        }
        recs = generate_recommendations(payload)
        assert len(recs) > 0
        assert any(r["evidence"].get("cyclomatic_complexity") == 11 for r in recs)

    def test_recommendation_sorting_order(self):
        """Recommendations must always be sorted CRITICAL -> HIGH -> MEDIUM -> LOW."""
        payload = {
            "metrics": {
                "loc": 250,  # HIGH
                "cyclomatic_complexity": 12,  # CRITICAL if branch >= 8
                "branch_count": 9,
                "comments": 0,  # LOW
                "halstead_volume": 600,  # MEDIUM
            },
            "hybrid_analysis": {"hybrid_score": 0.75, "severe_complexity": True},
            "ai_analysis": {"defect_probability": 0.75},
        }
        recs = generate_recommendations(payload)
        priorities = [r["priority"] for r in recs]
        priority_map = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        numerical = [priority_map[p] for p in priorities]
        assert numerical == sorted(numerical), f"Priorities not in order: {priorities}"


# ============================================================
# 2. OPTIMIZATION PLAN TESTS
# ============================================================

class TestOptimizationPlan:

    def test_generate_optimization_plan_structure(self):
        payload = {
            "metrics": {
                "loc": 250,
                "cyclomatic_complexity": 14,
                "branch_count": 10,
                "comments": 0,
            },
            "hybrid_analysis": {"severe_complexity": True, "hybrid_score": 0.75},
        }
        recs = generate_recommendations(payload)
        plan = generate_optimization_plan(recs)

        assert "total_recommendations" in plan
        assert "phases" in plan
        assert plan["total_recommendations"] == len(recs)
        assert plan["critical_count"] > 0
        assert plan["high_count"] > 0

        phase_numbers = [p["phase_number"] for p in plan["phases"]]
        assert phase_numbers == sorted(phase_numbers)


def _create_test_project(name: str = "Test Project", desc: str = ""):
    import uuid
    pid = str(uuid.uuid4())
    pname = f"{name} {uuid.uuid4().hex[:6]}"
    return db.create_project(pid, pname, desc)


# ============================================================
# 3. DATABASE AND HISTORICAL INTEGRATION TESTS
# ============================================================

class TestDatabaseAndHistory:

    def test_save_and_get_recommendation(self):
        proj = _create_test_project("Rec Project 1", "Testing Recs")
        proj_id = proj["project_id"]

        saved = db.save_recommendation(
            recommendation_id="rec-test-1",
            project_id=proj_id,
            analysis_id=None,
            title="Refactor God Method",
            description="Decompose complex logic into helpers.",
            detected_issue="CC is 15.",
            evidence={"cyclomatic_complexity": 15},
            severity="HIGH",
            priority="HIGH",
            suggested_action="Extract method",
            expected_benefit="Lower CC",
            verification_method="Run metrics",
            source_of_recommendation="RULE_BASED",
            status="PENDING",
        )
        assert saved["recommendation_id"] == "rec-test-1"
        assert saved["evidence"] == {"cyclomatic_complexity": 15}

        fetched = db.get_recommendation("rec-test-1")
        assert fetched is not None
        assert fetched["title"] == "Refactor God Method"

    def test_update_recommendation_status_lifecycle(self):
        proj = _create_test_project("Status Lifecycle Proj", "Desc")
        proj_id = proj["project_id"]

        db.save_recommendation(
            recommendation_id="rec-lifecycle-1",
            project_id=proj_id,
            analysis_id=None,
            title="Lifecycle Test",
            description="",
            detected_issue="",
            evidence={},
            severity="MEDIUM",
            priority="MEDIUM",
            suggested_action="",
            expected_benefit="",
            verification_method="",
        )

        for status_val in ["IN_PROGRESS", "COMPLETED", "DISMISSED"]:
            success = db.update_recommendation_status("rec-lifecycle-1", status_val)
            assert success is True
            rec = db.get_recommendation("rec-lifecycle-1")
            assert rec["status"] == status_val

    def test_invalid_status_raises_error(self):
        with pytest.raises(ValueError):
            db.update_recommendation_status("rec-lifecycle-1", "INVALID_STATUS")

    def test_historical_insights_aggregation(self):
        proj = _create_test_project("Insights Proj", "Desc")
        proj_id = proj["project_id"]

        # Insert 3 recommendations with same title to trigger recurring issue
        for i in range(3):
            db.save_recommendation(
                recommendation_id=f"rec-recurring-{i}",
                project_id=proj_id,
                analysis_id=None,
                title="Chronic Cyclomatic Sprawl",
                description="Repeated CC issue",
                detected_issue="CC >= 12",
                evidence={},
                severity="HIGH",
                priority="HIGH",
                suggested_action="",
                expected_benefit="",
                verification_method="",
                status="COMPLETED" if i == 0 else "PENDING",
            )

        insights = db.get_historical_insights(proj_id)
        assert insights["total_recommendations"] == 3
        assert insights["completed"] == 1
        assert insights["pending"] == 2
        assert len(insights["recurring_issues"]) >= 1
        assert insights["recurring_issues"][0]["title"] == "Chronic Cyclomatic Sprawl"
        assert insights["recurring_issues"][0]["occurrences"] == 3
        assert "does not guarantee a metric improvement" in insights["note"]


# ============================================================
# 4. REST API ENDPOINT TESTS
# ============================================================

class TestRecommendationAPI:

    def test_generate_endpoint_with_valid_project(self, client):
        proj = _create_test_project("API Rec Project", "Testing API")
        proj_id = proj["project_id"]

        req_payload = {
            "project_id": proj_id,
            "analysis_id": "an-12345",
            "save_to_db": True,
            "analysis_data": {
                "metrics": {
                    "loc": 110,
                    "cyclomatic_complexity": 11,
                    "branch_count": 9,
                },
                "hybrid_analysis": {"severe_complexity": True, "hybrid_score": 0.65},
            },
        }
        res = client.post("/recommendations/generate", json=req_payload)
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert data["count"] > 0
        assert "recommendations" in data
        assert "optimization_plan" in data

        # Verify saved in DB
        db_recs = db.list_recommendations(project_id=proj_id)
        assert len(db_recs) == data["count"]

    def test_generate_endpoint_nonexistent_project_returns_404(self, client):
        req_payload = {
            "project_id": "nonexistent-project-9999",
            "analysis_data": {"metrics": {"loc": 50}},
        }
        res = client.post("/recommendations/generate", json=req_payload)
        assert res.status_code == 404
        assert "not found" in res.json()["detail"].lower()

    def test_list_recommendations_endpoint_with_filters(self, client):
        proj = _create_test_project("Filter Rec Project", "Testing filters")
        proj_id = proj["project_id"]

        # Insert mixed items
        db.save_recommendation(
            recommendation_id="filter-rec-1",
            project_id=proj_id,
            analysis_id=None,
            title="Crit Item",
            description="",
            detected_issue="",
            evidence={},
            severity="CRITICAL",
            priority="CRITICAL",
            suggested_action="",
            expected_benefit="",
            verification_method="",
            status="PENDING",
        )
        db.save_recommendation(
            recommendation_id="filter-rec-2",
            project_id=proj_id,
            analysis_id=None,
            title="Low Item",
            description="",
            detected_issue="",
            evidence={},
            severity="LOW",
            priority="LOW",
            suggested_action="",
            expected_benefit="",
            verification_method="",
            status="COMPLETED",
        )

        # Filter by priority
        res_crit = client.get(f"/recommendations?project_id={proj_id}&priority=CRITICAL")
        assert res_crit.status_code == 200
        assert res_crit.json()["count"] == 1
        assert res_crit.json()["recommendations"][0]["priority"] == "CRITICAL"

        # Filter by status
        res_comp = client.get(f"/recommendations?project_id={proj_id}&status=COMPLETED")
        assert res_comp.status_code == 200
        assert res_comp.json()["count"] == 1
        assert res_comp.json()["recommendations"][0]["status"] == "COMPLETED"

    def test_get_single_recommendation_endpoint(self, client):
        proj = _create_test_project("Single Rec Project", "Desc")
        proj_id = proj["project_id"]

        db.save_recommendation(
            recommendation_id="rec-single-target",
            project_id=proj_id,
            analysis_id=None,
            title="Single Target Item",
            description="",
            detected_issue="",
            evidence={"metric": 42},
            severity="HIGH",
            priority="HIGH",
            suggested_action="",
            expected_benefit="",
            verification_method="",
        )

        res = client.get("/recommendations/rec-single-target")
        assert res.status_code == 200
        assert res.json()["recommendation"]["title"] == "Single Target Item"
        assert res.json()["recommendation"]["evidence"] == {"metric": 42}

    def test_get_nonexistent_recommendation_returns_404(self, client):
        res = client.get("/recommendations/does-not-exist-xyz")
        assert res.status_code == 404

    def test_update_status_endpoint(self, client):
        proj = _create_test_project("Update Status Proj", "Desc")
        proj_id = proj["project_id"]

        db.save_recommendation(
            recommendation_id="rec-status-endpoint",
            project_id=proj_id,
            analysis_id=None,
            title="Status Endpoint Test",
            description="",
            detected_issue="",
            evidence={},
            severity="MEDIUM",
            priority="MEDIUM",
            suggested_action="",
            expected_benefit="",
            verification_method="",
            status="PENDING",
        )

        # Update to IN_PROGRESS
        res = client.put(
            "/recommendations/rec-status-endpoint/status",
            json={"status": "IN_PROGRESS"},
        )
        assert res.status_code == 200
        assert res.json()["recommendation"]["status"] == "IN_PROGRESS"

        # Reject invalid status
        res_bad = client.put(
            "/recommendations/rec-status-endpoint/status",
            json={"status": "NOT_A_VALID_STATUS"},
        )
        assert res_bad.status_code == 400

    def test_project_recommendations_and_insights_endpoint(self, client):
        proj = _create_test_project("Full Project Suite", "Desc")
        proj_id = proj["project_id"]

        db.save_recommendation(
            recommendation_id="rec-suite-1",
            project_id=proj_id,
            analysis_id=None,
            title="Suite Rec 1",
            description="",
            detected_issue="",
            evidence={},
            severity="HIGH",
            priority="HIGH",
            suggested_action="",
            expected_benefit="",
            verification_method="",
        )

        res = client.get(f"/recommendations/project/{proj_id}")
        assert res.status_code == 200
        data = res.json()
        assert data["project_id"] == proj_id
        assert data["count"] == 1
        assert "historical_insights" in data
        assert "optimization_plan" in data

    def test_project_recommendations_nonexistent_returns_404(self, client):
        res = client.get("/recommendations/project/unknown-project-id-999")
        assert res.status_code == 404

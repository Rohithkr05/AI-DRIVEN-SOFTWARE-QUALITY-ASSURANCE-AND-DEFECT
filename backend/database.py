"""
CodeGuard AI - Phase 7: Database Service
SQLite persistence using Python built-in sqlite3 module.
Stores: Projects, Analysis History, Refactoring History,
        Verification History, Audit Report History.
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

# ============================================================
# DATABASE LOCATION
# Store in data/codeguard_db, not inside frontend source code.
# ============================================================

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = _PROJECT_ROOT / "data" / "codeguard_db"
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "codeguard.db"

REPORTS_DIR = _PROJECT_ROOT / "data" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# CONNECTION MANAGEMENT
# ============================================================

def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    conn = _get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ============================================================
# SCHEMA INITIALISATION
# Safe migration: CREATE IF NOT EXISTS — never drops existing data.
# ============================================================

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS projects (
    project_id      TEXT PRIMARY KEY,
    project_name    TEXT NOT NULL UNIQUE,
    description     TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analysis_history (
    analysis_id             TEXT PRIMARY KEY,
    project_id              TEXT NOT NULL,
    filename                TEXT NOT NULL,
    programming_language    TEXT NOT NULL,
    file_hash               TEXT NOT NULL DEFAULT '',
    analysis_timestamp      TEXT NOT NULL,
    loc                     REAL NOT NULL DEFAULT 0,
    cyclomatic_complexity   REAL NOT NULL DEFAULT 0,
    branch_count            REAL NOT NULL DEFAULT 0,
    structural_risk         REAL NOT NULL DEFAULT 0,
    ai_defect_probability   REAL NOT NULL DEFAULT 0,
    hybrid_risk             REAL NOT NULL DEFAULT 0,
    final_risk_level        TEXT NOT NULL DEFAULT 'UNKNOWN',
    analysis_status         TEXT NOT NULL DEFAULT 'COMPLETED',
    raw_metrics             TEXT NOT NULL DEFAULT '{}',
    raw_analysis            TEXT NOT NULL DEFAULT '{}',
    model_version           TEXT NOT NULL DEFAULT '1.0',
    FOREIGN KEY (project_id) REFERENCES projects(project_id)
);

CREATE TABLE IF NOT EXISTS refactoring_history (
    refactoring_id          TEXT PRIMARY KEY,
    analysis_id             TEXT NOT NULL,
    project_id              TEXT NOT NULL,
    provider_used           TEXT NOT NULL DEFAULT '',
    accepted_or_rejected    TEXT NOT NULL DEFAULT 'PENDING',
    refactoring_timestamp   TEXT NOT NULL,
    summary_of_changes      TEXT NOT NULL DEFAULT '[]',
    verification_status     TEXT NOT NULL DEFAULT 'NOT RUN',
    FOREIGN KEY (analysis_id) REFERENCES analysis_history(analysis_id),
    FOREIGN KEY (project_id) REFERENCES projects(project_id)
);

CREATE TABLE IF NOT EXISTS verification_history (
    verification_id                 TEXT PRIMARY KEY,
    analysis_id                     TEXT NOT NULL,
    project_id                      TEXT NOT NULL,
    verification_timestamp          TEXT NOT NULL,
    before_metrics                  TEXT NOT NULL DEFAULT '{}',
    after_metrics                   TEXT NOT NULL DEFAULT '{}',
    verification_status             TEXT NOT NULL DEFAULT 'NOT RUN',
    syntax_status                   TEXT NOT NULL DEFAULT 'NOT RUN',
    automated_test_status           TEXT NOT NULL DEFAULT 'NOT AVAILABLE',
    behavioural_equivalence_status  TEXT NOT NULL DEFAULT 'NOT PROVEN',
    FOREIGN KEY (analysis_id) REFERENCES analysis_history(analysis_id),
    FOREIGN KEY (project_id) REFERENCES projects(project_id)
);

CREATE TABLE IF NOT EXISTS audit_report_history (
    report_id       TEXT PRIMARY KEY,
    project_id      TEXT NOT NULL,
    analysis_id     TEXT,
    report_filename TEXT NOT NULL,
    generated_at    TEXT NOT NULL,
    report_status   TEXT NOT NULL DEFAULT 'AVAILABLE',
    FOREIGN KEY (project_id) REFERENCES projects(project_id),
    FOREIGN KEY (analysis_id) REFERENCES analysis_history(analysis_id)
);

CREATE TABLE IF NOT EXISTS recommendations (
    recommendation_id       TEXT PRIMARY KEY,
    project_id              TEXT NOT NULL,
    analysis_id             TEXT,
    title                   TEXT NOT NULL,
    description             TEXT NOT NULL DEFAULT '',
    detected_issue          TEXT NOT NULL DEFAULT '',
    evidence                TEXT NOT NULL DEFAULT '{}',
    severity                TEXT NOT NULL DEFAULT 'MEDIUM',
    priority                TEXT NOT NULL DEFAULT 'MEDIUM',
    suggested_action        TEXT NOT NULL DEFAULT '',
    expected_benefit        TEXT NOT NULL DEFAULT '',
    verification_method     TEXT NOT NULL DEFAULT '',
    source_of_recommendation TEXT NOT NULL DEFAULT 'RULE_BASED',
    status                  TEXT NOT NULL DEFAULT 'PENDING',
    created_at              TEXT NOT NULL,
    updated_at              TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(project_id),
    FOREIGN KEY (analysis_id) REFERENCES analysis_history(analysis_id)
);

CREATE INDEX IF NOT EXISTS idx_analysis_project ON analysis_history(project_id);
CREATE INDEX IF NOT EXISTS idx_analysis_timestamp ON analysis_history(analysis_timestamp);
CREATE INDEX IF NOT EXISTS idx_refactoring_analysis ON refactoring_history(analysis_id);
CREATE INDEX IF NOT EXISTS idx_verification_analysis ON verification_history(analysis_id);
CREATE INDEX IF NOT EXISTS idx_reports_project ON audit_report_history(project_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_project ON recommendations(project_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_analysis ON recommendations(analysis_id);
"""


def init_db() -> None:
    """Initialise the database schema safely. Existing data is never deleted."""
    with get_db() as conn:
        conn.executescript(_SCHEMA_SQL)
        ts = _utc_now()
        conn.execute(
            """
            INSERT OR IGNORE INTO projects
                (project_id, project_name, description, created_at, updated_at)
            VALUES (
                'default-project',
                'Default Project',
                'Automatically created default project for analyses not assigned to a specific project.',
                ?, ?
            )
            """,
            (ts, ts),
        )
    print(f"[CodeGuard DB] Database ready at: {DB_PATH}")


# ============================================================
# UTILITY HELPERS
# ============================================================

def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    return dict(row)


def _rows_to_list(rows) -> List[Dict[str, Any]]:
    return [dict(r) for r in rows]


# ============================================================
# PROJECT CRUD
# ============================================================

def create_project(project_id: str, name: str, description: str = "") -> Dict[str, Any]:
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            "INSERT INTO projects (project_id, project_name, description, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (project_id, name, description, ts, ts),
        )
    return get_project(project_id)


def get_project(project_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    return _row_to_dict(row)


def list_projects() -> List[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    return _rows_to_list(rows)


def update_project(project_id: str, name: Optional[str] = None, description: Optional[str] = None) -> Optional[Dict[str, Any]]:
    project = get_project(project_id)
    if project is None:
        return None
    new_name = name if name is not None else project["project_name"]
    new_desc = description if description is not None else project["description"]
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            "UPDATE projects SET project_name = ?, description = ?, updated_at = ? WHERE project_id = ?",
            (new_name, new_desc, ts, project_id),
        )
    return get_project(project_id)


def delete_project(project_id: str) -> bool:
    """Delete a project and all associated history. Does NOT delete report files from disk."""
    if project_id == "default-project":
        return False
    if get_project(project_id) is None:
        return False
    with get_db() as conn:
        conn.execute("DELETE FROM audit_report_history WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM verification_history WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM refactoring_history WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM analysis_history WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM projects WHERE project_id = ?", (project_id,))
    return True


# ============================================================
# ANALYSIS HISTORY CRUD
# ============================================================

def save_analysis(
    analysis_id: str,
    project_id: str,
    filename: str,
    programming_language: str,
    file_hash: str,
    loc: float,
    cyclomatic_complexity: float,
    branch_count: float,
    structural_risk: float,
    ai_defect_probability: float,
    hybrid_risk: float,
    final_risk_level: str,
    analysis_status: str,
    raw_metrics: Dict[str, Any],
    raw_analysis: Dict[str, Any],
    model_version: str = "1.0",
) -> Dict[str, Any]:
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO analysis_history (
                analysis_id, project_id, filename, programming_language,
                file_hash, analysis_timestamp,
                loc, cyclomatic_complexity, branch_count,
                structural_risk, ai_defect_probability, hybrid_risk,
                final_risk_level, analysis_status,
                raw_metrics, raw_analysis, model_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                analysis_id, project_id, filename, programming_language,
                file_hash, ts,
                loc, cyclomatic_complexity, branch_count,
                structural_risk, ai_defect_probability, hybrid_risk,
                final_risk_level, analysis_status,
                json.dumps(raw_metrics), json.dumps(raw_analysis), model_version,
            ),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE project_id = ?", (ts, project_id))
    return get_analysis(analysis_id)


def get_analysis(analysis_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM analysis_history WHERE analysis_id = ?", (analysis_id,)).fetchone()
    if row is None:
        return None
    record = _row_to_dict(row)
    for key in ("raw_metrics", "raw_analysis"):
        try:
            record[key] = json.loads(record[key])
        except (json.JSONDecodeError, TypeError):
            record[key] = {}
    return record


def list_analyses(
    project_id: Optional[str] = None,
    language: Optional[str] = None,
    risk_level: Optional[str] = None,
    filename_search: Optional[str] = None,
    limit: int = 200,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT a.*, p.project_name
          FROM analysis_history a
          JOIN projects p ON a.project_id = p.project_id
         WHERE 1=1
    """
    params: List[Any] = []
    if project_id:
        sql += " AND a.project_id = ?"
        params.append(project_id)
    if language:
        sql += " AND LOWER(a.programming_language) = LOWER(?)"
        params.append(language)
    if risk_level:
        sql += " AND UPPER(a.final_risk_level) = UPPER(?)"
        params.append(risk_level)
    if filename_search:
        sql += " AND LOWER(a.filename) LIKE LOWER(?)"
        params.append(f"%{filename_search}%")
    sql += " ORDER BY a.analysis_timestamp DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return _rows_to_list(rows)


def compare_analyses(first_id: str, second_id: str) -> Optional[Dict[str, Any]]:
    first = get_analysis(first_id)
    second = get_analysis(second_id)
    if first is None or second is None:
        return None

    def _delta(a, b):
        try:
            return round(float(b) - float(a), 4)
        except (TypeError, ValueError):
            return None

    def _pct_change(a, b):
        try:
            a_f, b_f = float(a), float(b)
            if a_f == 0:
                return None
            return round((b_f - a_f) / abs(a_f) * 100, 2)
        except (TypeError, ValueError):
            return None

    metrics_keys = ["loc", "cyclomatic_complexity", "branch_count",
                    "structural_risk", "ai_defect_probability", "hybrid_risk"]
    comparison = {}
    for m in metrics_keys:
        comparison[m] = {
            "first": first.get(m),
            "second": second.get(m),
            "delta": _delta(first.get(m), second.get(m)),
            "pct_change": _pct_change(first.get(m), second.get(m)),
        }
    return {"first": first, "second": second, "comparison": comparison}


# ============================================================
# TREND QUERIES
# ============================================================

def get_trends(
    project_id: str,
    filename: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> Dict[str, Any]:
    sql = """
        SELECT analysis_timestamp, filename,
               ai_defect_probability, structural_risk, hybrid_risk,
               cyclomatic_complexity, branch_count, final_risk_level
          FROM analysis_history
         WHERE project_id = ?
    """
    params: List[Any] = [project_id]
    if filename:
        sql += " AND filename = ?"
        params.append(filename)
    if date_from:
        sql += " AND analysis_timestamp >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND analysis_timestamp <= ?"
        params.append(date_to)
    sql += " ORDER BY analysis_timestamp ASC"

    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    data_points = _rows_to_list(rows)

    if not data_points:
        return {"project_id": project_id, "data_points": [], "summary": None}

    numeric_keys = ["ai_defect_probability", "structural_risk", "hybrid_risk",
                    "cyclomatic_complexity", "branch_count"]
    summary: Dict[str, Any] = {}
    for key in numeric_keys:
        values = [p[key] for p in data_points if p.get(key) is not None]
        if values:
            first_val, last_val = values[0], values[-1]
            delta = round(last_val - first_val, 4)
            pct = round((last_val - first_val) / abs(first_val) * 100, 2) if first_val != 0 else None
            summary[key] = {"first": first_val, "latest": last_val, "delta": delta,
                            "pct_change": pct, "count": len(values)}
    return {"project_id": project_id, "data_points": data_points, "summary": summary}


# ============================================================
# REFACTORING HISTORY CRUD
# ============================================================

def save_refactoring(
    refactoring_id: str,
    analysis_id: str,
    project_id: str,
    provider_used: str,
    accepted_or_rejected: str,
    summary_of_changes: List[str],
    verification_status: str = "NOT RUN",
) -> Dict[str, Any]:
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO refactoring_history (
                refactoring_id, analysis_id, project_id,
                provider_used, accepted_or_rejected,
                refactoring_timestamp, summary_of_changes, verification_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (refactoring_id, analysis_id, project_id, provider_used,
             accepted_or_rejected, ts, json.dumps(summary_of_changes), verification_status),
        )
    return get_refactoring(refactoring_id)


def get_refactoring(refactoring_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT r.*, a.filename, a.programming_language, p.project_name
              FROM refactoring_history r
              JOIN analysis_history a ON r.analysis_id = a.analysis_id
              JOIN projects p ON r.project_id = p.project_id
             WHERE r.refactoring_id = ?
            """,
            (refactoring_id,),
        ).fetchone()
    if row is None:
        return None
    record = _row_to_dict(row)
    try:
        record["summary_of_changes"] = json.loads(record["summary_of_changes"])
    except (json.JSONDecodeError, TypeError):
        record["summary_of_changes"] = []
    return record


def list_refactoring_history(
    project_id: Optional[str] = None,
    limit: int = 200,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT r.*, a.filename, a.programming_language, p.project_name
          FROM refactoring_history r
          JOIN analysis_history a ON r.analysis_id = a.analysis_id
          JOIN projects p ON r.project_id = p.project_id
         WHERE 1=1
    """
    params: List[Any] = []
    if project_id:
        sql += " AND r.project_id = ?"
        params.append(project_id)
    sql += " ORDER BY r.refactoring_timestamp DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    records = _rows_to_list(rows)
    for r in records:
        try:
            r["summary_of_changes"] = json.loads(r["summary_of_changes"])
        except (json.JSONDecodeError, TypeError):
            r["summary_of_changes"] = []
    return records


def update_refactoring_verification_status(refactoring_id: str, verification_status: str) -> bool:
    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE refactoring_history SET verification_status = ? WHERE refactoring_id = ?",
            (verification_status, refactoring_id),
        )
    return cursor.rowcount > 0


# ============================================================
# VERIFICATION HISTORY CRUD
# ============================================================

def save_verification(
    verification_id: str,
    analysis_id: str,
    project_id: str,
    before_metrics: Dict[str, Any],
    after_metrics: Dict[str, Any],
    verification_status: str,
    syntax_status: str,
    automated_test_status: str,
    behavioural_equivalence_status: str,
) -> Dict[str, Any]:
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO verification_history (
                verification_id, analysis_id, project_id,
                verification_timestamp, before_metrics, after_metrics,
                verification_status, syntax_status,
                automated_test_status, behavioural_equivalence_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (verification_id, analysis_id, project_id, ts,
             json.dumps(before_metrics), json.dumps(after_metrics),
             verification_status, syntax_status,
             automated_test_status, behavioural_equivalence_status),
        )
    return get_verification(verification_id)


def get_verification(verification_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM verification_history WHERE verification_id = ?",
            (verification_id,),
        ).fetchone()
    if row is None:
        return None
    record = _row_to_dict(row)
    for key in ("before_metrics", "after_metrics"):
        try:
            record[key] = json.loads(record[key])
        except (json.JSONDecodeError, TypeError):
            record[key] = {}
    return record


def list_verification_history(
    project_id: Optional[str] = None,
    analysis_id: Optional[str] = None,
    limit: int = 200,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT v.*, a.filename, a.programming_language, p.project_name
          FROM verification_history v
          JOIN analysis_history a ON v.analysis_id = a.analysis_id
          JOIN projects p ON v.project_id = p.project_id
         WHERE 1=1
    """
    params: List[Any] = []
    if project_id:
        sql += " AND v.project_id = ?"
        params.append(project_id)
    if analysis_id:
        sql += " AND v.analysis_id = ?"
        params.append(analysis_id)
    sql += " ORDER BY v.verification_timestamp DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    records = _rows_to_list(rows)
    for r in records:
        for key in ("before_metrics", "after_metrics"):
            try:
                r[key] = json.loads(r[key])
            except (json.JSONDecodeError, TypeError):
                r[key] = {}
    return records


# ============================================================
# AUDIT REPORT HISTORY CRUD
# ============================================================

def save_report(
    report_id: str,
    project_id: str,
    analysis_id: Optional[str],
    report_filename: str,
    report_status: str = "AVAILABLE",
) -> Dict[str, Any]:
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO audit_report_history (
                report_id, project_id, analysis_id,
                report_filename, generated_at, report_status
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (report_id, project_id, analysis_id, report_filename, ts, report_status),
        )
    return get_report(report_id)


def get_report(report_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT r.*, p.project_name, a.filename as analysis_filename
              FROM audit_report_history r
              JOIN projects p ON r.project_id = p.project_id
              LEFT JOIN analysis_history a ON r.analysis_id = a.analysis_id
             WHERE r.report_id = ?
            """,
            (report_id,),
        ).fetchone()
    return _row_to_dict(row)


def list_reports(
    project_id: Optional[str] = None,
    limit: int = 200,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT r.*, p.project_name, a.filename as analysis_filename
          FROM audit_report_history r
          JOIN projects p ON r.project_id = p.project_id
          LEFT JOIN analysis_history a ON r.analysis_id = a.analysis_id
         WHERE 1=1
    """
    params: List[Any] = []
    if project_id:
        sql += " AND r.project_id = ?"
        params.append(project_id)
    sql += " ORDER BY r.generated_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return _rows_to_list(rows)


def update_report_status(report_id: str, status: str) -> bool:
    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE audit_report_history SET report_status = ? WHERE report_id = ?",
            (status, report_id),
        )
    return cursor.rowcount > 0


def get_report_file_path(report_filename: str) -> Optional[Path]:
    """
    Safely resolve a report filename to a path inside REPORTS_DIR.
    Prevents path traversal attacks. Returns None if unsafe or missing.
    """
    safe_name = Path(report_filename).name
    if not safe_name:
        return None
    candidate = (REPORTS_DIR / safe_name).resolve()
    try:
        candidate.relative_to(REPORTS_DIR.resolve())
    except ValueError:
        return None
    return candidate if candidate.exists() else None


# ============================================================
# RECOMMENDATIONS CRUD  (Phase 8)
# ============================================================

VALID_REC_STATUSES = {"PENDING", "IN_PROGRESS", "COMPLETED", "DISMISSED"}


def save_recommendation(
    recommendation_id: str,
    project_id: str,
    analysis_id: Optional[str],
    title: str,
    description: str,
    detected_issue: str,
    evidence: Dict[str, Any],
    severity: str,
    priority: str,
    suggested_action: str,
    expected_benefit: str,
    verification_method: str,
    source_of_recommendation: str = "RULE_BASED",
    status: str = "PENDING",
) -> Dict[str, Any]:
    ts = _utc_now()
    evidence_json = json.dumps(evidence)
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO recommendations (
                recommendation_id, project_id, analysis_id,
                title, description, detected_issue, evidence,
                severity, priority, suggested_action, expected_benefit,
                verification_method, source_of_recommendation, status,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                recommendation_id, project_id, analysis_id,
                title, description, detected_issue, evidence_json,
                severity, priority, suggested_action, expected_benefit,
                verification_method, source_of_recommendation, status,
                ts, ts,
            ),
        )
    return get_recommendation(recommendation_id)


def get_recommendation(recommendation_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM recommendations WHERE recommendation_id = ?",
            (recommendation_id,),
        ).fetchone()
    if row is None:
        return None
    rec = dict(row)
    rec["evidence"] = json.loads(rec.get("evidence") or "{}")
    return rec


def list_recommendations(
    project_id: Optional[str] = None,
    analysis_id: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    limit: int = 200,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    sql = "SELECT r.*, p.project_name FROM recommendations r LEFT JOIN projects p ON r.project_id = p.project_id WHERE 1=1"
    params: List[Any] = []
    if project_id:
        sql += " AND r.project_id = ?"
        params.append(project_id)
    if analysis_id:
        sql += " AND r.analysis_id = ?"
        params.append(analysis_id)
    if status:
        sql += " AND r.status = ?"
        params.append(status.upper())
    if priority:
        sql += " AND r.priority = ?"
        params.append(priority.upper())
    sql += " ORDER BY CASE r.priority WHEN 'CRITICAL' THEN 1 WHEN 'HIGH' THEN 2 WHEN 'MEDIUM' THEN 3 WHEN 'LOW' THEN 4 ELSE 5 END, r.created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    result = []
    for row in rows:
        rec = dict(row)
        rec["evidence"] = json.loads(rec.get("evidence") or "{}")
        result.append(rec)
    return result


def update_recommendation_status(recommendation_id: str, status: str) -> bool:
    status_upper = status.upper()
    if status_upper not in VALID_REC_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Must be one of: {VALID_REC_STATUSES}")
    ts = _utc_now()
    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE recommendations SET status = ?, updated_at = ? WHERE recommendation_id = ?",
            (status_upper, ts, recommendation_id),
        )
    return cursor.rowcount > 0


def get_historical_insights(project_id: str) -> Dict[str, Any]:
    """
    Analyse past recommendation records for a project to surface:
    - Recurring issues (same title seen multiple times)
    - Completion rate
    - Which issues have been actioned successfully
    Only uses stored data — never infers causation from correlation.
    """
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT title, priority, status, COUNT(*) as occurrences
            FROM recommendations
            WHERE project_id = ?
            GROUP BY title, priority, status
            ORDER BY occurrences DESC
            """,
            (project_id,),
        ).fetchall()
        total = conn.execute(
            "SELECT COUNT(*) as cnt FROM recommendations WHERE project_id = ?",
            (project_id,),
        ).fetchone()["cnt"]
        completed = conn.execute(
            "SELECT COUNT(*) as cnt FROM recommendations WHERE project_id = ? AND status = 'COMPLETED'",
            (project_id,),
        ).fetchone()["cnt"]
        dismissed = conn.execute(
            "SELECT COUNT(*) as cnt FROM recommendations WHERE project_id = ? AND status = 'DISMISSED'",
            (project_id,),
        ).fetchone()["cnt"]

    # Aggregate by title regardless of status (recurring problems)
    from collections import Counter
    title_counts: Counter = Counter()
    for r in rows:
        title_counts[r["title"]] += r["occurrences"]

    recurring = [
        {"title": title, "occurrences": count}
        for title, count in title_counts.most_common(10)
        if count > 1
    ]

    return {
        "total_recommendations": total,
        "completed": completed,
        "dismissed": dismissed,
        "pending": total - completed - dismissed,
        "completion_rate_pct": round(completed / total * 100, 1) if total > 0 else 0,
        "recurring_issues": recurring,
        "note": (
            "Completion of a recommendation does not guarantee a metric improvement. "
            "Use the Analysis History to verify actual metric changes."
        ),
    }

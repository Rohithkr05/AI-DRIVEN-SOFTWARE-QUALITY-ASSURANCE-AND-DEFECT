"""
CodeGuard AI - Phase 7: Database Service
SQLite persistence using Python built-in sqlite3 module.
Stores: Projects, Analysis History, Refactoring History,
        Verification History, Audit Report History.
"""

import os
import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Tuple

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
    conn = sqlite3.connect(str(DB_PATH), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=15000")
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
CREATE TABLE IF NOT EXISTS admin_bootstrap_marker (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    admin_user_id   TEXT NOT NULL,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    jti             TEXT PRIMARY KEY,
    revoked_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id              TEXT PRIMARY KEY,
    email           TEXT UNIQUE NOT NULL,
    password_hash   TEXT NOT NULL,
    full_name       TEXT NOT NULL DEFAULT '',
    role            TEXT NOT NULL DEFAULT 'USER',
    is_active       INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    project_id      TEXT PRIMARY KEY,
    project_name    TEXT NOT NULL UNIQUE,
    description     TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL,
    user_id         TEXT REFERENCES users(id)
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
    user_id                 TEXT REFERENCES users(id),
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
    user_id                 TEXT REFERENCES users(id),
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
    user_id                         TEXT REFERENCES users(id),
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
    user_id         TEXT REFERENCES users(id),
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
    user_id                 TEXT REFERENCES users(id),
    FOREIGN KEY (project_id) REFERENCES projects(project_id),
    FOREIGN KEY (analysis_id) REFERENCES analysis_history(analysis_id)
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_analysis_project ON analysis_history(project_id);
CREATE INDEX IF NOT EXISTS idx_analysis_timestamp ON analysis_history(analysis_timestamp);
CREATE INDEX IF NOT EXISTS idx_refactoring_analysis ON refactoring_history(analysis_id);
CREATE INDEX IF NOT EXISTS idx_verification_analysis ON verification_history(analysis_id);
CREATE INDEX IF NOT EXISTS idx_reports_project ON audit_report_history(project_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_project ON recommendations(project_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_analysis ON recommendations(analysis_id);
"""


def _migrate_schema(conn: sqlite3.Connection) -> None:
    """Safe, non-destructive migration: checks existing tables and adds user_id if missing."""
    tables = [
        "projects",
        "analysis_history",
        "refactoring_history",
        "verification_history",
        "audit_report_history",
        "recommendations"
    ]
    for table in tables:
        cursor = conn.execute(f"PRAGMA table_info({table})")
        existing_cols = [row[1] for row in cursor.fetchall()]
        if "user_id" not in existing_cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN user_id TEXT REFERENCES users(id)")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_user_id ON {table}(user_id)")

    # Ensure admin bootstrap marker exists
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS admin_bootstrap_marker (
            id              INTEGER PRIMARY KEY CHECK (id = 1),
            admin_user_id   TEXT NOT NULL,
            created_at      TEXT NOT NULL
        )
        """
    )
    # If admin already exists in legacy database, record in marker
    existing_admin = conn.execute("SELECT id FROM users WHERE role = 'ADMIN' LIMIT 1").fetchone()
    if existing_admin:
        ts = _utc_now()
        conn.execute(
            "INSERT OR IGNORE INTO admin_bootstrap_marker (id, admin_user_id, created_at) VALUES (1, ?, ?)",
            (existing_admin[0], ts)
        )


def init_db() -> None:
    """Initialise the database schema safely. Existing data is never deleted."""
    with get_db() as conn:
        conn.executescript(_SCHEMA_SQL)
        _migrate_schema(conn)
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
    _restrict_db_permissions()
    print(f"[CodeGuard DB] Database ready at: {DB_PATH}")


def _restrict_db_permissions() -> None:
    """Restrict SQLite database directory and file permissions to owner-only on POSIX systems."""
    try:
        if DB_DIR.exists():
            os.chmod(DB_DIR, 0o700)
        if DB_PATH.exists():
            os.chmod(DB_PATH, 0o600)
    except OSError:
        pass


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
# USER MANAGEMENT (PHASE 2)
# ============================================================

def create_user(
    email: str,
    password_hash: str,
    full_name: str = "",
    role: str = "USER",
    user_id: Optional[str] = None
) -> Dict[str, Any]:
    import uuid
    uid = user_id or f"usr_{uuid.uuid4().hex[:12]}"
    ts = _utc_now()
    normalized_email = email.strip().lower()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO users (id, email, password_hash, full_name, role, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (uid, normalized_email, password_hash, (full_name or "").strip(), role.upper(), ts, ts),
        )
    return get_user_by_id(uid)


def register_user_atomic(
    email: str,
    password_hash: str,
    full_name: str = "",
    admin_setup_token: Optional[str] = None,
    server_setup_token: Optional[str] = None,
    user_id: Optional[str] = None,
) -> Tuple[Dict[str, Any], bool]:
    """
    Database-atomic user registration with multi-process-safe first-admin bootstrap.
    Uses SQLite single-row constraint marker table (admin_bootstrap_marker) to guarantee that
    across all processes and connections:
    - Exactly ONE first user can ever be bootstrapped as ADMIN.
    - Subsequent public registrants are guaranteed to receive USER role.
    - Users with a verified server setup token receive ADMIN role.
    Returns: (user_dict, is_newly_bootstrapped_admin)
    """
    import secrets
    import uuid

    uid = user_id or f"usr_{uuid.uuid4().hex[:12]}"
    ts = _utc_now()
    normalized_email = email.strip().lower()
    clean_name = (full_name or "").strip()

    is_valid_setup_token = bool(
        server_setup_token
        and admin_setup_token
        and secrets.compare_digest(admin_setup_token.strip(), server_setup_token.strip())
    )

    with get_db() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (normalized_email,)).fetchone()
        if existing:
            raise ValueError("An account with this email address already exists.")

        role = "USER"
        is_first_admin = False

        if is_valid_setup_token:
            role = "ADMIN"
            conn.execute(
                "INSERT OR IGNORE INTO admin_bootstrap_marker (id, admin_user_id, created_at) VALUES (1, ?, ?)",
                (uid, ts),
            )
        else:
            # Atomic attempt to claim the one-and-only initial admin slot
            try:
                conn.execute(
                    "INSERT INTO admin_bootstrap_marker (id, admin_user_id, created_at) VALUES (1, ?, ?)",
                    (uid, ts),
                )
                role = "ADMIN"
                is_first_admin = True
            except sqlite3.IntegrityError:
                # Slot is already claimed by an earlier or concurrent transaction! Role remains USER.
                role = "USER"

        conn.execute(
            """
            INSERT INTO users (id, email, password_hash, full_name, role, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (uid, normalized_email, password_hash, clean_name, role, ts, ts),
        )

    user = get_user_by_id(uid)
    return user, is_first_admin


def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _row_to_dict(row)


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    normalized_email = email.strip().lower()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (normalized_email,)).fetchone()
    return _row_to_dict(row)


def list_users(limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, email, full_name, role, is_active, created_at, updated_at FROM users ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset)
        ).fetchall()
    return _rows_to_list(rows)


def update_user_status(user_id: str, is_active: bool) -> bool:
    ts = _utc_now()
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE users SET is_active = ?, updated_at = ? WHERE id = ?",
            (1 if is_active else 0, ts, user_id),
        )
    return cur.rowcount > 0


def count_users() -> int:
    with get_db() as conn:
        row = conn.execute("SELECT COUNT(*) as count FROM users").fetchone()
    return row["count"] if row else 0


def revoke_token_jti(jti: str) -> None:
    """Persist a revoked JWT ID (jti) so logged-out tokens cannot be replayed."""
    if not jti:
        return
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO revoked_tokens (jti, revoked_at) VALUES (?, ?)",
            (jti, ts),
        )


def is_token_revoked(jti: Optional[str]) -> bool:
    """Check whether a JWT ID (jti) has been revoked."""
    if not jti:
        return False
    with get_db() as conn:
        row = conn.execute("SELECT 1 FROM revoked_tokens WHERE jti = ?", (jti,)).fetchone()
    return row is not None


def assign_legacy_records(target_user_id: str) -> Dict[str, int]:
    """
    Administrative migration: safely assigns unowned (legacy user_id IS NULL) records
    to a verified administrator or target account.
    """
    counts = {}
    tables = [
        ("projects", "project_id"),
        ("analysis_history", "analysis_id"),
        ("refactoring_history", "refactoring_id"),
        ("verification_history", "verification_id"),
        ("audit_report_history", "report_id"),
        ("recommendations", "recommendation_id")
    ]
    with get_db() as conn:
        for table, pkey in tables:
            cur = conn.execute(
                f"UPDATE {table} SET user_id = ? WHERE user_id IS NULL",
                (target_user_id,)
            )
            counts[table] = cur.rowcount
    return counts


# ============================================================
# PROJECT CRUD
# ============================================================

def create_project(project_id: str, name: str, description: str = "", user_id: Optional[str] = None) -> Dict[str, Any]:
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            "INSERT INTO projects (project_id, project_name, description, created_at, updated_at, user_id) VALUES (?, ?, ?, ?, ?, ?)",
            (project_id, name, description, ts, ts, user_id),
        )
    return get_project(project_id, user_id=user_id)


def get_project(project_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        if user_id:
            row = conn.execute(
                "SELECT * FROM projects WHERE project_id = ? AND (user_id = ? OR (user_id IS NULL AND project_id = 'default-project'))",
                (project_id, user_id)
            ).fetchone()
        else:
            row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    return _row_to_dict(row)


def list_projects(user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db() as conn:
        if user_id:
            rows = conn.execute(
                "SELECT * FROM projects WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    return _rows_to_list(rows)


def update_project(
    project_id: str,
    name: Optional[str] = None,
    description: Optional[str] = None,
    user_id: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    project = get_project(project_id, user_id=user_id)
    if project is None:
        return None
    new_name = name if name is not None else project["project_name"]
    new_desc = description if description is not None else project["description"]
    ts = _utc_now()
    with get_db() as conn:
        if user_id:
            conn.execute(
                "UPDATE projects SET project_name = ?, description = ?, updated_at = ? WHERE project_id = ? AND user_id = ?",
                (new_name, new_desc, ts, project_id, user_id),
            )
        else:
            conn.execute(
                "UPDATE projects SET project_name = ?, description = ?, updated_at = ? WHERE project_id = ?",
                (new_name, new_desc, ts, project_id),
            )
    return get_project(project_id, user_id=user_id)


def delete_project(project_id: str, user_id: Optional[str] = None) -> bool:
    """Delete a project and all associated history for this user."""
    if project_id == "default-project":
        return False
    if get_project(project_id, user_id=user_id) is None:
        return False
    with get_db() as conn:
        conn.execute("DELETE FROM audit_report_history WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM verification_history WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM refactoring_history WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM analysis_history WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM recommendations WHERE project_id = ?", (project_id,))
        if user_id:
            conn.execute("DELETE FROM projects WHERE project_id = ? AND user_id = ?", (project_id, user_id))
        else:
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
    user_id: Optional[str] = None,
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
                raw_metrics, raw_analysis, model_version, user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                analysis_id, project_id, filename, programming_language,
                file_hash, ts,
                loc, cyclomatic_complexity, branch_count,
                structural_risk, ai_defect_probability, hybrid_risk,
                final_risk_level, analysis_status,
                json.dumps(raw_metrics), json.dumps(raw_analysis), model_version, user_id
            ),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE project_id = ?", (ts, project_id))
    return get_analysis(analysis_id, user_id=user_id)


def get_analysis(analysis_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        if user_id:
            row = conn.execute(
                "SELECT * FROM analysis_history WHERE analysis_id = ? AND user_id = ?",
                (analysis_id, user_id)
            ).fetchone()
        else:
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
    user_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT a.*, p.project_name
          FROM analysis_history a
          LEFT JOIN projects p ON a.project_id = p.project_id
         WHERE 1=1
    """
    params: List[Any] = []
    if user_id:
        sql += " AND a.user_id = ?"
        params.append(user_id)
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


def compare_analyses(first_id: str, second_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    first = get_analysis(first_id, user_id=user_id)
    second = get_analysis(second_id, user_id=user_id)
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
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    if user_id and get_project(project_id, user_id=user_id) is None:
        return {"project_id": project_id, "data_points": [], "summary": None}

    sql = """
        SELECT analysis_timestamp, filename,
               ai_defect_probability, structural_risk, hybrid_risk,
               cyclomatic_complexity, branch_count, final_risk_level
          FROM analysis_history
         WHERE project_id = ?
    """
    params: List[Any] = [project_id]
    if user_id:
        sql += " AND user_id = ?"
        params.append(user_id)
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
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO refactoring_history (
                refactoring_id, analysis_id, project_id,
                provider_used, accepted_or_rejected,
                refactoring_timestamp, summary_of_changes, verification_status,
                user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (refactoring_id, analysis_id, project_id, provider_used,
             accepted_or_rejected, ts, json.dumps(summary_of_changes), verification_status,
             user_id),
        )
    return get_refactoring(refactoring_id, user_id=user_id)


def get_refactoring(refactoring_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    sql = """
        SELECT r.*, a.filename, a.programming_language, p.project_name
          FROM refactoring_history r
          LEFT JOIN analysis_history a ON r.analysis_id = a.analysis_id
          LEFT JOIN projects p ON r.project_id = p.project_id
         WHERE r.refactoring_id = ?
    """
    params: List[Any] = [refactoring_id]
    if user_id:
        sql += " AND r.user_id = ?"
        params.append(user_id)
    with get_db() as conn:
        row = conn.execute(sql, params).fetchone()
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
    user_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT r.*, a.filename, a.programming_language, p.project_name
          FROM refactoring_history r
          LEFT JOIN analysis_history a ON r.analysis_id = a.analysis_id
          LEFT JOIN projects p ON r.project_id = p.project_id
         WHERE 1=1
    """
    params: List[Any] = []
    if user_id:
        sql += " AND r.user_id = ?"
        params.append(user_id)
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


def update_refactoring_verification_status(
    refactoring_id: str,
    verification_status: str,
    user_id: Optional[str] = None,
) -> bool:
    sql = "UPDATE refactoring_history SET verification_status = ? WHERE refactoring_id = ?"
    params: List[Any] = [verification_status, refactoring_id]
    if user_id:
        sql += " AND user_id = ?"
        params.append(user_id)
    with get_db() as conn:
        cursor = conn.execute(sql, params)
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
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO verification_history (
                verification_id, analysis_id, project_id,
                verification_timestamp, before_metrics, after_metrics,
                verification_status, syntax_status,
                automated_test_status, behavioural_equivalence_status,
                user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (verification_id, analysis_id, project_id, ts,
             json.dumps(before_metrics), json.dumps(after_metrics),
             verification_status, syntax_status,
             automated_test_status, behavioural_equivalence_status,
             user_id),
        )
    return get_verification(verification_id, user_id=user_id)


def get_verification(verification_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    sql = "SELECT * FROM verification_history WHERE verification_id = ?"
    params: List[Any] = [verification_id]
    if user_id:
        sql += " AND user_id = ?"
        params.append(user_id)
    with get_db() as conn:
        row = conn.execute(sql, params).fetchone()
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
    user_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT v.*, a.filename, a.programming_language, p.project_name
          FROM verification_history v
          JOIN analysis_history a ON v.analysis_id = a.analysis_id
          JOIN projects p ON v.project_id = p.project_id
         WHERE 1=1
    """
    params: List[Any] = []
    if user_id:
        sql += " AND v.user_id = ?"
        params.append(user_id)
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
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    ts = _utc_now()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO audit_report_history (
                report_id, project_id, analysis_id,
                report_filename, generated_at, report_status, user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (report_id, project_id, analysis_id, report_filename, ts, report_status, user_id),
        )
    return get_report(report_id, user_id=user_id)


def get_report(report_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    sql = """
        SELECT r.*, p.project_name, a.filename as analysis_filename
          FROM audit_report_history r
          JOIN projects p ON r.project_id = p.project_id
          LEFT JOIN analysis_history a ON r.analysis_id = a.analysis_id
         WHERE r.report_id = ?
    """
    params: List[Any] = [report_id]
    if user_id:
        sql += " AND r.user_id = ?"
        params.append(user_id)
    with get_db() as conn:
        row = conn.execute(sql, params).fetchone()
    return _row_to_dict(row)


def list_reports(
    project_id: Optional[str] = None,
    limit: int = 200,
    offset: int = 0,
    user_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    sql = """
        SELECT r.*, p.project_name, a.filename as analysis_filename
          FROM audit_report_history r
          JOIN projects p ON r.project_id = p.project_id
          LEFT JOIN analysis_history a ON r.analysis_id = a.analysis_id
         WHERE 1=1
    """
    params: List[Any] = []
    if user_id:
        sql += " AND r.user_id = ?"
        params.append(user_id)
    if project_id:
        sql += " AND r.project_id = ?"
        params.append(project_id)
    sql += " ORDER BY r.generated_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return _rows_to_list(rows)


def update_report_status(report_id: str, status: str, user_id: Optional[str] = None) -> bool:
    sql = "UPDATE audit_report_history SET report_status = ? WHERE report_id = ?"
    params: List[Any] = [status, report_id]
    if user_id:
        sql += " AND user_id = ?"
        params.append(user_id)
    with get_db() as conn:
        cursor = conn.execute(sql, params)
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
    user_id: Optional[str] = None,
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
                created_at, updated_at, user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                recommendation_id, project_id, analysis_id,
                title, description, detected_issue, evidence_json,
                severity, priority, suggested_action, expected_benefit,
                verification_method, source_of_recommendation, status,
                ts, ts, user_id
            ),
        )
    return get_recommendation(recommendation_id, user_id=user_id)


def get_recommendation(recommendation_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    sql = "SELECT * FROM recommendations WHERE recommendation_id = ?"
    params: List[Any] = [recommendation_id]
    if user_id:
        sql += " AND user_id = ?"
        params.append(user_id)
    with get_db() as conn:
        row = conn.execute(sql, params).fetchone()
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
    user_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    sql = "SELECT r.*, p.project_name FROM recommendations r LEFT JOIN projects p ON r.project_id = p.project_id WHERE 1=1"
    params: List[Any] = []
    if user_id:
        sql += " AND r.user_id = ?"
        params.append(user_id)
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


def update_recommendation_status(recommendation_id: str, status: str, user_id: Optional[str] = None) -> bool:
    status_upper = status.upper()
    if status_upper not in VALID_REC_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Must be one of: {VALID_REC_STATUSES}")
    ts = _utc_now()
    sql = "UPDATE recommendations SET status = ?, updated_at = ? WHERE recommendation_id = ?"
    params: List[Any] = [status_upper, ts, recommendation_id]
    if user_id:
        sql += " AND user_id = ?"
        params.append(user_id)
    with get_db() as conn:
        cursor = conn.execute(sql, params)
    return cursor.rowcount > 0


def get_historical_insights(project_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Analyse past recommendation records for a project to surface:
    - Recurring issues (same title seen multiple times)
    - Completion rate
    - Which issues have been actioned successfully
    Only uses stored data — never infers causation from correlation.
    """
    if user_id and get_project(project_id, user_id=user_id) is None:
        return {
            "total_recommendations": 0,
            "completed": 0,
            "dismissed": 0,
            "pending": 0,
            "completion_rate_pct": 0,
            "recurring_issues": [],
            "note": (
                "Completion of a recommendation does not guarantee a metric improvement. "
                "Use the Analysis History to verify actual metric changes."
            ),
        }

    where_clause = "WHERE project_id = ?"
    params: List[Any] = [project_id]
    if user_id:
        where_clause += " AND user_id = ?"
        params.append(user_id)

    with get_db() as conn:
        rows = conn.execute(
            f"""
            SELECT title, priority, status, COUNT(*) as occurrences
            FROM recommendations
            {where_clause}
            GROUP BY title, priority, status
            ORDER BY occurrences DESC
            """,
            params,
        ).fetchall()
        total = conn.execute(
            f"SELECT COUNT(*) as cnt FROM recommendations {where_clause}",
            params,
        ).fetchone()["cnt"]
        completed = conn.execute(
            f"SELECT COUNT(*) as cnt FROM recommendations {where_clause} AND status = 'COMPLETED'",
            params,
        ).fetchone()["cnt"]
        dismissed = conn.execute(
            f"SELECT COUNT(*) as cnt FROM recommendations {where_clause} AND status = 'DISMISSED'",
            params,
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

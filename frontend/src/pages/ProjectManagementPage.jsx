import React, { useState, useEffect, useCallback } from "react";
import { useNavigate } from "../router/Router";

const API = "http://127.0.0.1:8000";

function formatDate(isoStr) {
  if (!isoStr) return "—";
  try {
    return new Date(isoStr).toLocaleDateString(undefined, {
      year: "numeric", month: "short", day: "numeric",
      hour: "2-digit", minute: "2-digit",
    });
  } catch { return isoStr; }
}

export default function ProjectManagementPage() {
  const navigate = useNavigate();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [feedback, setFeedback] = useState(null);

  // Create form
  const [showCreate, setShowCreate] = useState(false);
  const [createName, setCreateName] = useState("");
  const [createDesc, setCreateDesc] = useState("");
  const [createLoading, setCreateLoading] = useState(false);

  // Rename form
  const [renameId, setRenameId] = useState(null);
  const [renameName, setRenameName] = useState("");
  const [renameDesc, setRenameDesc] = useState("");
  const [renameLoading, setRenameLoading] = useState(false);

  // Delete confirmation
  const [deleteId, setDeleteId] = useState(null);
  const [deleteLoading, setDeleteLoading] = useState(false);

  // Selected project detail
  const [selectedProject, setSelectedProject] = useState(null);
  const [projectDetail, setProjectDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const showFeedback = (type, message) => {
    setFeedback({ type, message });
    setTimeout(() => setFeedback(null), 4000);
  };

  const fetchProjects = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API}/projects`);
      if (!res.ok) throw new Error(`Server error ${res.status}`);
      const data = await res.json();
      setProjects(data.projects || []);
    } catch (err) {
      setError("Could not load projects. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchProjects(); }, [fetchProjects]);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!createName.trim()) return;
    setCreateLoading(true);
    try {
      const res = await fetch(`${API}/projects`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_name: createName.trim(), description: createDesc.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Create failed");
      showFeedback("success", `Project "${data.project_name}" created.`);
      setCreateName(""); setCreateDesc(""); setShowCreate(false);
      fetchProjects();
    } catch (err) {
      showFeedback("error", err.message);
    } finally {
      setCreateLoading(false);
    }
  };

  const startRename = (p) => {
    setRenameId(p.project_id);
    setRenameName(p.project_name);
    setRenameDesc(p.description || "");
  };

  const handleRename = async (e) => {
    e.preventDefault();
    if (!renameName.trim()) return;
    setRenameLoading(true);
    try {
      const res = await fetch(`${API}/projects/${renameId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_name: renameName.trim(), description: renameDesc.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Update failed");
      showFeedback("success", `Project renamed to "${data.project_name}".`);
      setRenameId(null);
      fetchProjects();
    } catch (err) {
      showFeedback("error", err.message);
    } finally {
      setRenameLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    setDeleteLoading(true);
    try {
      const res = await fetch(`${API}/projects/${deleteId}`, { method: "DELETE" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Delete failed");
      showFeedback("success", "Project and all associated history deleted.");
      setDeleteId(null);
      if (selectedProject === deleteId) { setSelectedProject(null); setProjectDetail(null); }
      fetchProjects();
    } catch (err) {
      showFeedback("error", err.message);
    } finally {
      setDeleteLoading(false);
    }
  };

  const loadProjectDetail = async (projectId) => {
    if (selectedProject === projectId) { setSelectedProject(null); setProjectDetail(null); return; }
    setSelectedProject(projectId);
    setDetailLoading(true);
    try {
      const [pRes, aRes] = await Promise.all([
        fetch(`${API}/projects/${projectId}`),
        fetch(`${API}/history/analyses?project_id=${projectId}&limit=10`),
      ]);
      const pData = await pRes.json();
      const aData = await aRes.json();
      setProjectDetail({ project: pData, recentAnalyses: aData.analyses || [] });
    } catch {
      setProjectDetail(null);
    } finally {
      setDetailLoading(false);
    }
  };

  const riskColor = (level) => {
    if (!level) return "neutral";
    const l = level.toUpperCase();
    return l === "HIGH" ? "high" : l === "MEDIUM" ? "medium" : "low";
  };

  return (
    <div className="page-container" id="project-management-page">
      <div className="page-header-box">
        <div className="header-left">
          <div className="page-eyebrow">PHASE 7: HISTORICAL ANALYSIS</div>
          <h2 className="page-main-title">Project Management</h2>
          <p className="page-subtext">
            Organise analyses into projects. Every analysis is linked to a project for
            historical tracking and quality trend reporting.
          </p>
        </div>
        <div className="header-right-actions">
          <button
            type="button"
            className="primary-cta-btn"
            onClick={() => setShowCreate(true)}
          >
            <span>+ New Project</span>
          </button>
        </div>
      </div>

      {feedback && (
        <div className={`scorecard-alert ${feedback.type === "error" ? "alert-critical" : "alert-success"}`} role="status">
          <span className="alert-icon">{feedback.type === "error" ? "⚠" : "✓"}</span>
          <div className="alert-body"><p>{feedback.message}</p></div>
        </div>
      )}

      {/* CREATE PROJECT MODAL */}
      {showCreate && (
        <div className="modal-backdrop" onClick={() => setShowCreate(false)}>
          <div className="modal-card" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Create New Project</h3>
              <button className="modal-close-btn" onClick={() => setShowCreate(false)}>×</button>
            </div>
            <form onSubmit={handleCreate}>
              <div className="form-group">
                <label className="field-label">Project Name *</label>
                <input
                  className="history-search-input"
                  value={createName}
                  onChange={e => setCreateName(e.target.value)}
                  placeholder="My Project"
                  maxLength={200}
                  required
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="field-label">Description (optional)</label>
                <textarea
                  className="history-search-input"
                  value={createDesc}
                  onChange={e => setCreateDesc(e.target.value)}
                  placeholder="Brief description of this project..."
                  rows={3}
                  maxLength={1000}
                  style={{ resize: "vertical" }}
                />
              </div>
              <div className="modal-actions">
                <button type="button" className="secondary-cta-btn" onClick={() => setShowCreate(false)}>Cancel</button>
                <button type="submit" className="primary-cta-btn" disabled={createLoading}>
                  {createLoading ? "Creating…" : "Create Project"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* RENAME MODAL */}
      {renameId && (
        <div className="modal-backdrop" onClick={() => setRenameId(null)}>
          <div className="modal-card" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Edit Project</h3>
              <button className="modal-close-btn" onClick={() => setRenameId(null)}>×</button>
            </div>
            <form onSubmit={handleRename}>
              <div className="form-group">
                <label className="field-label">Project Name *</label>
                <input
                  className="history-search-input"
                  value={renameName}
                  onChange={e => setRenameName(e.target.value)}
                  maxLength={200}
                  required
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="field-label">Description</label>
                <textarea
                  className="history-search-input"
                  value={renameDesc}
                  onChange={e => setRenameDesc(e.target.value)}
                  rows={3}
                  maxLength={1000}
                  style={{ resize: "vertical" }}
                />
              </div>
              <div className="modal-actions">
                <button type="button" className="secondary-cta-btn" onClick={() => setRenameId(null)}>Cancel</button>
                <button type="submit" className="primary-cta-btn" disabled={renameLoading}>
                  {renameLoading ? "Saving…" : "Save Changes"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* DELETE CONFIRMATION MODAL */}
      {deleteId && (
        <div className="modal-backdrop" onClick={() => setDeleteId(null)}>
          <div className="modal-card" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>⚠ Confirm Project Deletion</h3>
              <button className="modal-close-btn" onClick={() => setDeleteId(null)}>×</button>
            </div>
            <div style={{ padding: "1rem 0" }}>
              <p style={{ marginBottom: "0.75rem" }}>
                <strong>This action is permanent and cannot be undone.</strong>
              </p>
              <p style={{ marginBottom: "0.75rem" }}>
                Deleting this project will permanently remove:
              </p>
              <ul style={{ paddingLeft: "1.5rem", lineHeight: "1.8" }}>
                <li>All analysis history records</li>
                <li>All refactoring history records</li>
                <li>All verification history records</li>
                <li>All audit report database records</li>
              </ul>
              <p style={{ marginTop: "0.75rem", color: "var(--text-muted, #888)" }}>
                Note: PDF report files on disk are NOT automatically deleted.
              </p>
            </div>
            <div className="modal-actions">
              <button type="button" className="secondary-cta-btn" onClick={() => setDeleteId(null)}>Cancel</button>
              <button
                type="button"
                className="delete-btn"
                onClick={handleDelete}
                disabled={deleteLoading}
              >
                {deleteLoading ? "Deleting…" : "Delete Project Permanently"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* PROJECT LIST */}
      {loading ? (
        <div className="history-loading-state">
          <div className="spinner-ring" />
          <p>Loading projects…</p>
        </div>
      ) : error ? (
        <div className="scorecard-alert alert-critical" role="alert">
          <span className="alert-icon">⚠</span>
          <div className="alert-body"><p>{error}</p></div>
        </div>
      ) : projects.length === 0 ? (
        <div className="empty-state-large-panel">
          <div className="empty-state-icon-large">📁</div>
          <h2>No Projects Yet</h2>
          <p>Create a project to organise your analyses and track quality trends over time.</p>
          <button type="button" className="primary-cta-btn" onClick={() => setShowCreate(true)}>
            + Create First Project
          </button>
        </div>
      ) : (
        <div className="history-table-wrapper">
          <table className="history-table" aria-label="Projects list">
            <thead>
              <tr>
                <th>Project Name</th>
                <th>Description</th>
                <th>Created</th>
                <th>Last Updated</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {projects.map(p => (
                <React.Fragment key={p.project_id}>
                  <tr
                    className={`history-row ${selectedProject === p.project_id ? "row-selected" : ""}`}
                    onClick={() => loadProjectDetail(p.project_id)}
                    style={{ cursor: "pointer" }}
                  >
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                        <span style={{ fontSize: "1.1rem" }}>📁</span>
                        <strong>{p.project_name}</strong>
                        {p.project_id === "default-project" && (
                          <span className="app-sidebar-badge neutral" style={{ fontSize: "0.65rem" }}>DEFAULT</span>
                        )}
                      </div>
                    </td>
                    <td style={{ color: "var(--text-muted, #888)", maxWidth: "240px" }}>
                      <span title={p.description}>
                        {p.description
                          ? p.description.length > 60
                            ? p.description.slice(0, 60) + "…"
                            : p.description
                          : "—"}
                      </span>
                    </td>
                    <td>{formatDate(p.created_at)}</td>
                    <td>{formatDate(p.updated_at)}</td>
                    <td onClick={e => e.stopPropagation()}>
                      <div style={{ display: "flex", gap: "0.5rem" }}>
                        <button
                          className="secondary-cta-btn"
                          style={{ padding: "0.3rem 0.7rem", fontSize: "0.75rem" }}
                          onClick={() => startRename(p)}
                          title="Edit project"
                        >
                          ✏ Edit
                        </button>
                        {p.project_id !== "default-project" && (
                          <button
                            className="delete-btn"
                            style={{ padding: "0.3rem 0.7rem", fontSize: "0.75rem" }}
                            onClick={() => setDeleteId(p.project_id)}
                            title="Delete project"
                          >
                            🗑 Delete
                          </button>
                        )}
                        <button
                          className="secondary-cta-btn"
                          style={{ padding: "0.3rem 0.7rem", fontSize: "0.75rem" }}
                          onClick={() => navigate(`/history?project_id=${p.project_id}`)}
                          title="View analyses"
                        >
                          📊 Analyses
                        </button>
                      </div>
                    </td>
                  </tr>
                  {selectedProject === p.project_id && (
                    <tr>
                      <td colSpan={5} style={{ padding: 0 }}>
                        <div className="project-detail-panel">
                          {detailLoading ? (
                            <div style={{ padding: "1rem", textAlign: "center" }}>
                              <div className="spinner-ring" style={{ display: "inline-block" }} />
                            </div>
                          ) : projectDetail ? (
                            <div style={{ padding: "1rem 1.5rem" }}>
                              <div style={{ display: "flex", gap: "2rem", flexWrap: "wrap", marginBottom: "1rem" }}>
                                <div>
                                  <span className="field-label">Project ID</span>
                                  <code style={{ display: "block", fontSize: "0.75rem", marginTop: "0.25rem" }}>
                                    {projectDetail.project.project_id}
                                  </code>
                                </div>
                                <div>
                                  <span className="field-label">Total Analyses</span>
                                  <strong style={{ display: "block", marginTop: "0.25rem" }}>
                                    {projectDetail.project.analysis_count ?? 0}
                                  </strong>
                                </div>
                              </div>
                              {projectDetail.recentAnalyses.length > 0 ? (
                                <>
                                  <p className="field-label" style={{ marginBottom: "0.5rem" }}>
                                    Recent Analyses (last 10)
                                  </p>
                                  <div style={{ overflowX: "auto" }}>
                                    <table className="history-table" style={{ fontSize: "0.8rem" }}>
                                      <thead>
                                        <tr>
                                          <th>File</th>
                                          <th>Language</th>
                                          <th>Risk Level</th>
                                          <th>AI Prob</th>
                                          <th>Date</th>
                                        </tr>
                                      </thead>
                                      <tbody>
                                        {projectDetail.recentAnalyses.map(a => (
                                          <tr key={a.analysis_id} className="history-row">
                                            <td><code>{a.filename}</code></td>
                                            <td>{a.programming_language}</td>
                                            <td>
                                              <span className={`risk-badge risk-${riskColor(a.final_risk_level)}`}>
                                                {a.final_risk_level}
                                              </span>
                                            </td>
                                            <td>{(a.ai_defect_probability * 100).toFixed(1)}%</td>
                                            <td>{formatDate(a.analysis_timestamp)}</td>
                                          </tr>
                                        ))}
                                      </tbody>
                                    </table>
                                  </div>
                                </>
                              ) : (
                                <p style={{ color: "var(--text-muted, #888)" }}>
                                  No analyses yet for this project.
                                </p>
                              )}
                            </div>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

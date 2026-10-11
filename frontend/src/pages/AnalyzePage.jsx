import React, { useState, useRef, useEffect, useCallback } from "react";
import { useNavigate } from "../router/Router";
import { useApp, languageExtensionMap, allowedExtensions } from "../context/AppContext";

const API = "http://127.0.0.1:8000";

export default function AnalyzePage() {
  const navigate = useNavigate();
  const {
    language,
    file,
    fileName,
    fileSize,
    analysisLoading,
    analysisError,
    setAnalysisError,
    handleFile,
    handleLanguageChange,
    handleRemoveFile,
    runAnalysis,
    analysisData,
  } = useApp();

  const [dragActive, setDragActive] = useState(false);
  const dragCounterRef = useRef(0);
  const fileInputRef = useRef(null);

  // Phase 7: Project selection
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState("default-project");
  const [savingToHistory, setSavingToHistory] = useState(false);
  const [historySaved, setHistorySaved] = useState(false);

  const fetchProjects = useCallback(async () => {
    try {
      const res = await fetch(`${API}/projects`);
      const data = await res.json();
      setProjects(data.projects || []);
    } catch { /* backend may not be available */ }
  }, []);

  useEffect(() => { fetchProjects(); }, [fetchProjects]);

  const saveAnalysisToHistory = useCallback(async (data, projectId) => {
    if (!data) return;
    setSavingToHistory(true);
    try {
      const body = {
        project_id: projectId || "default-project",
        filename: data.file?.name || fileName || "unknown",
        programming_language: data.file?.language || language || "Python",
        file_hash: "",
        loc: data.metrics?.loc ?? 0,
        cyclomatic_complexity: data.metrics?.cyclomatic_complexity ?? 0,
        branch_count: data.metrics?.branch_count ?? 0,
        structural_risk: data.code_quality?.risk_score ?? 0,
        ai_defect_probability: data.ai_analysis?.defect_probability ?? 0,
        hybrid_risk: data.hybrid_analysis?.hybrid_score ?? 0,
        final_risk_level: data.hybrid_analysis?.final_risk_level ?? "UNKNOWN",
        analysis_status: "COMPLETED",
        raw_metrics: data.metrics || {},
        raw_analysis: data,
        model_version: "1.0",
      };
      await fetch(`${API}/history/analyses`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      setHistorySaved(true);
    } catch { /* silently fail — analysis still succeeded */ }
    finally { setSavingToHistory(false); }
  }, [fileName, language]);


  const handleDragEnter = (e) => {
    e.preventDefault();
    e.stopPropagation();
    dragCounterRef.current += 1;
    if (e.dataTransfer.items && e.dataTransfer.items.length > 0) {
      setDragActive(true);
    }
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    dragCounterRef.current -= 1;
    if (dragCounterRef.current <= 0) {
      dragCounterRef.current = 0;
      setDragActive(false);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    dragCounterRef.current = 0;
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleLoadSample = () => {
    const sampleCode = `def process_data(data):
    result = []

    for item in data:
        if item is None:
            continue

        if isinstance(item, int):
            if item > 100:
                if item % 2 == 0:
                    result.append(item * 2)
                else:
                    result.append(item * 3)
            elif item > 50:
                result.append(item + 10)
            else:
                result.append(item - 10)

        elif isinstance(item, str):
            if len(item) > 10:
                if item.startswith("A"):
                    result.append(item.upper())
                else:
                    result.append(item.lower())
            else:
                result.append(item)

        else:
            try:
                value = float(item)
                if value > 0:
                    result.append(value)
                else:
                    result.append(0)
            except:
                result.append(None)

    return result
`;
    const blob = new Blob([sampleCode], { type: "text/x-python" });
    const sampleFile = new File([blob], "high_risk_test.py", { type: "text/x-python" });
    handleLanguageChange("Python");
    handleFile(sampleFile);
  };

  const onAnalyzeClick = async () => {
    setHistorySaved(false);
    const success = await runAnalysis();
    if (success) {
      // Save to history immediately using the analysisData that runAnalysis set
      // We defer by one tick so React state has updated
      setTimeout(async () => {
        // analysisData may not be updated yet in closure; fetch from context via AppContext
        // instead we pass a callback approach — use the returned data from runAnalysis
        // Since runAnalysis sets state, we navigate and save will fire in useEffect
      }, 0);
      navigate("/analysis");
    }
  };

  // Save to history whenever analysisData changes and we have a project selected
  useEffect(() => {
    if (analysisData && selectedProjectId) {
      saveAnalysisToHistory(analysisData, selectedProjectId);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [analysisData]);

  return (
    <div className="page-container analyze-page-view" id="analyze-page">
      <div className="page-header-box">
        <div className="page-eyebrow">STAGE 1: SOURCE CODE INGESTION</div>
        <h2 className="page-main-title">Analyze Source Code</h2>
        <p className="page-subtext">
          Upload target software source code to extract structural complexity metrics,
          compute Halstead attributes, and run the KC1-trained XGBoost defect estimation engine.
        </p>
      </div>

      <div className="analyzer-card centered-card">
        <div className="card-heading">
          <div>
            <span className="small-label">SOURCE CODE ANALYZER</span>
            <h3>Select Language &amp; Upload</h3>
          </div>

          <div className={`status ${analysisLoading ? "status-loading" : file ? "status-ready" : "status-idle"}`}>
            <span aria-hidden="true" />
            {analysisLoading ? "Analysing Code..." : file ? "File Ready" : "Awaiting File"}
          </div>
        </div>

        {/* Language Selection */}
        <div className="form-group">
          <label htmlFor="languageSelect" className="field-label">
            Programming Language
          </label>
          <select
            id="languageSelect"
            value={language}
            onChange={(e) => handleLanguageChange(e.target.value)}
            className="language-select"
            disabled={analysisLoading}
          >
            <option value="Python">Python (.py)</option>
            <option value="Java">Java (.java)</option>
            <option value="C">C (.c)</option>
            <option value="C++">C++ (.cpp, .cc, .cxx)</option>
          </select>
          <span className="field-hint">
            Expected file type: {languageExtensionMap[language]?.description}
          </span>
        </div>

        {/* Phase 7: Project Selection */}
        <div className="form-group">
          <label htmlFor="projectSelect" className="field-label">
            Save to Project
          </label>
          <select
            id="projectSelect"
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
            className="language-select"
            disabled={analysisLoading}
          >
            {projects.length === 0 ? (
              <option value="default-project">Default Project</option>
            ) : (
              projects.map(p => (
                <option key={p.project_id} value={p.project_id}>{p.project_name}</option>
              ))
            )}
          </select>
          <span className="field-hint">
            Analysis result will be saved to this project for historical tracking.
            {savingToHistory && " Saving to history…"}
            {historySaved && " ✓ Saved to history."}
          </span>
        </div>

        {/* Drag and Drop Zone */}
        <div
          className={`upload-zone ${dragActive ? "drag-active" : ""} ${file ? "file-ready" : ""}`}
          onDragEnter={handleDragEnter}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          tabIndex={0}
          role="button"
          aria-label="Upload source code dropzone. Press Enter or Space to choose a file."
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              fileInputRef.current?.click();
            }
          }}
        >
          <input
            type="file"
            id="fileUpload"
            ref={fileInputRef}
            className="visually-hidden-input"
            accept={languageExtensionMap[language]?.extensions.join(",") || allowedExtensions.join(",")}
            onClick={(e) => { e.target.value = null; }}
            onChange={(e) => handleFile(e.target.files[0])}
            disabled={analysisLoading}
          />

          <label htmlFor="fileUpload">
            <div className={`upload-icon ${file ? "has-file" : ""}`} aria-hidden="true">
              {file ? "✓" : "↑"}
            </div>

            {file ? (
              <div className="file-info-container">
                <span className="file-lang-pill">{language}</span>
                <h4 className="file-name" title={fileName}>
                  {fileName}
                </h4>
                <p className="file-meta">
                  {(fileSize / 1024).toFixed(1)} KB ready for inspection
                </p>
                <div className="file-actions">
                  <span className="file-change-hint">Click or drop to replace</span>
                  <button
                    type="button"
                    className="file-remove-btn"
                    onClick={handleRemoveFile}
                    title="Remove file"
                    aria-label="Remove selected file"
                  >
                    Remove
                  </button>
                </div>
              </div>
            ) : (
              <div className="upload-placeholder">
                <h4>
                  {dragActive ? "Drop file to upload" : "Drop your source code here"}
                </h4>
                <p>or click to browse your computer</p>
                <small>
                  Target language: {language} ({languageExtensionMap[language]?.extensions.join(", ")})
                </small>
                <div style={{ marginTop: "0.85rem" }}>
                  <button
                    type="button"
                    className="secondary-cta-btn highlight"
                    style={{ fontSize: "0.82rem", padding: "0.45rem 0.95rem" }}
                    onClick={(e) => {
                      e.preventDefault();
                      e.stopPropagation();
                      handleLoadSample();
                    }}
                  >
                    ⚡ Load Benchmark Sample (high_risk_test.py)
                  </button>
                </div>
              </div>
            )}
          </label>
        </div>

        {/* Analyze Software Button */}
        {file && (
          <button
            type="button"
            className="analyze-button"
            onClick={onAnalyzeClick}
            disabled={analysisLoading}
          >
            <span className={analysisLoading ? "spinner" : "btn-icon"} aria-hidden="true">
              {analysisLoading ? "⟳" : "✦"}
            </span>
            <span>{analysisLoading ? "Analysing Code..." : "Analyze Software"}</span>
          </button>
        )}

        {/* Error Feedback */}
        {analysisError && (
          <div className="analyzer-alert analyzer-alert-error" role="alert">
            <span className="alert-icon" aria-hidden="true">⚠</span>
            <div className="alert-content">
              <div className="alert-message">{analysisError}</div>
            </div>
            <button
              type="button"
              className="alert-dismiss"
              onClick={() => setAnalysisError(null)}
              aria-label="Dismiss error"
            >
              ×
            </button>
          </div>
        )}

        {/* Information on currently active analysis */}
        {analysisData && (
          <div className="active-session-notice">
            <div className="notice-icon" aria-hidden="true">ℹ</div>
            <div className="notice-body">
              <strong>Active analysis already in memory</strong>
              <p>
                Current target: <code>{analysisData.file?.name}</code>. You can analyze a new file above or
                view existing results.
              </p>
              <button
                type="button"
                className="view-results-btn"
                onClick={() => navigate("/analysis")}
              >
                View Existing Analysis Results →
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

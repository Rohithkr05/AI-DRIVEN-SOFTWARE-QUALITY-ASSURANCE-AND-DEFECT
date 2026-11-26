import React, { useState, useRef, useEffect, useCallback } from "react";
import { useNavigate } from "../router/Router";
import { useApp, languageExtensionMap, allowedExtensions } from "../context/AppContext";
import { TextShimmerWave } from "../components/TextShimmerWave";

const API = "http://127.0.0.1:8000";

const SUPPORTED_LANGUAGES = [
  { id: "Python", ext: ".py", label: "Python (.py)" },
  { id: "Java", ext: ".java", label: "Java (.java)" },
  { id: "C", ext: ".c", label: "C (.c)" },
  { id: "C++", ext: ".cpp", label: "C++ (.cpp, .cc, .cxx)" },
];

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
    setAnalysisData,
    selectedProjectId: contextProjectId,
    setSelectedProjectId: setContextProjectId,
  } = useApp();

  const [dragActive, setDragActive] = useState(false);
  const dragCounterRef = useRef(0);
  const fileInputRef = useRef(null);

  // Phase 7: Project selection
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState(contextProjectId || "default-project");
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
      const res = await fetch(`${API}/history/analyses`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (res.ok) {
        const saved = await res.json();
        if (saved?.analysis_id) {
          data.analysis_id = saved.analysis_id;
          data.project_id = saved.project_id || projectId || "default-project";
          if (typeof setAnalysisData === "function") {
            setAnalysisData((prev) => (prev ? { ...prev, analysis_id: saved.analysis_id, project_id: saved.project_id || projectId || "default-project" } : prev));
          }
        }
      }
      setHistorySaved(true);
    } catch { /* silently fail — analysis still succeeded */ }
    finally { setSavingToHistory(false); }
  }, [fileName, language, setAnalysisData]);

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
        <div className="page-eyebrow">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
          <span>STAGE 1: SOURCE CODE INGESTION</span>
        </div>
        <h2 className="page-main-title">Analyze Source Code</h2>
        <p className="page-subtext">
          Upload target source code to extract AST complexity metrics,
          compute Halstead attributes, and run the KC1-trained XGBoost defect engine.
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
            <span>{analysisLoading ? "Analysing Code..." : file ? "File Ready" : "Awaiting File"}</span>
          </div>
        </div>

        {/* Language Selection */}
        <div className="form-group">
          <div className="field-label-row">
            <label htmlFor="languageSelect" className="field-label">
              Programming Language
            </label>
            <div className="lang-chips-row">
              {SUPPORTED_LANGUAGES.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`lang-chip-btn ${language === item.id ? "active" : ""}`}
                  onClick={() => handleLanguageChange(item.id)}
                  disabled={analysisLoading}
                  aria-pressed={language === item.id}
                >
                  {item.id}
                </button>
              ))}
            </div>
          </div>

          <div className="custom-select-wrapper">
            <select
              id="languageSelect"
              value={language}
              onChange={(e) => handleLanguageChange(e.target.value)}
              className="language-select"
              disabled={analysisLoading}
            >
              {SUPPORTED_LANGUAGES.map((item) => (
                <option key={item.id} value={item.id}>{item.label}</option>
              ))}
            </select>
            <div className="select-chevron" aria-hidden="true">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="m6 9 6 6 6-6" />
              </svg>
            </div>
          </div>

          <span className="field-hint">
            Expected file type: {languageExtensionMap[language]?.description} ({languageExtensionMap[language]?.extensions.join(", ")})
          </span>
        </div>

        {/* Phase 7: Project Selection */}
        <div className="form-group">
          <label htmlFor="projectSelect" className="field-label">
            Save to Project Workspace
          </label>
          <div className="custom-select-wrapper">
            <select
              id="projectSelect"
              value={selectedProjectId}
              onChange={(e) => {
                setSelectedProjectId(e.target.value);
                if (typeof setContextProjectId === "function") {
                  setContextProjectId(e.target.value);
                }
              }}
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
            <div className="select-chevron" aria-hidden="true">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="m6 9 6 6 6-6" />
              </svg>
            </div>
          </div>
          <span className="field-hint">
            Historical tracking workspace.
            {savingToHistory && <span className="saving-indicator"> Saving to history…</span>}
            {historySaved && <span className="saved-indicator"> ✓ Saved to history.</span>}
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
              {file ? (
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="m5 12 5 5L20 7" />
                </svg>
              ) : (
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                  <polyline points="17 8 12 3 7 8" />
                  <line x1="12" y1="3" x2="12" y2="15" />
                </svg>
              )}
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
                    onClick={(e) => {
                      e.preventDefault();
                      e.stopPropagation();
                      handleRemoveFile();
                    }}
                    title="Remove file"
                    aria-label="Remove selected file"
                  >
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <line x1="18" y1="6" x2="6" y2="18" />
                      <line x1="6" y1="6" x2="18" y2="18" />
                    </svg>
                    <span>Remove</span>
                  </button>
                </div>
              </div>
            ) : (
              <div className="upload-placeholder">
                <h4>
                  {dragActive ? "Drop file to upload" : "Drop your source code here"}
                </h4>
                <p>or click anywhere in this zone to browse your computer</p>
                <small>
                  Target language: <strong>{language}</strong> ({languageExtensionMap[language]?.extensions.join(", ")})
                </small>

                <div className="benchmark-sample-wrapper">
                  <button
                    type="button"
                    className="benchmark-sample-btn"
                    onClick={(e) => {
                      e.preventDefault();
                      e.stopPropagation();
                      handleLoadSample();
                    }}
                    aria-label="Load Benchmark Sample high_risk_test.py"
                  >
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z" />
                    </svg>
                    <span>Load Benchmark Sample (high_risk_test.py)</span>
                  </button>
                </div>
              </div>
            )}
          </label>
        </div>

        {/* Analyze Code Button */}
        {file && (
          <button
            type="button"
            className="analyze-button"
            onClick={onAnalyzeClick}
            disabled={analysisLoading}
            aria-label={analysisLoading ? "Analysing Code in progress" : "Analyze Code"}
          >
            {analysisLoading ? (
              <span className="spinner-icon-wrapper" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className="svg-spinner">
                  <circle cx="12" cy="12" r="10" strokeDasharray="32" strokeDashoffset="12" opacity="0.3" />
                  <path d="M12 2a10 10 0 0 1 10 10" />
                </svg>
              </span>
            ) : (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <polygon points="5 3 19 12 5 21 5 3" />
              </svg>
            )}
            {analysisLoading ? (
              <TextShimmerWave
                baseColor="#93c5fd"
                gradientColor="#ffffff"
                duration={1}
                spread={1}
                zDistance={1}
                scaleDistance={1.1}
                rotateYDistance={20}
              >
                Analysing Code...
              </TextShimmerWave>
            ) : (
              <span>Analyze Code</span>
            )}
          </button>
        )}

        {/* Error Feedback */}
        {analysisError && (
          <div className="analyzer-alert analyzer-alert-error" role="alert">
            <span className="alert-icon" aria-hidden="true">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
                <line x1="12" y1="9" x2="12" y2="13" />
                <line x1="12" y1="17" x2="12.01" y2="17" />
              </svg>
            </span>
            <div className="alert-content">
              <div className="alert-message">{analysisError}</div>
            </div>
            <button
              type="button"
              className="alert-dismiss"
              onClick={() => setAnalysisError(null)}
              aria-label="Dismiss error"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>
        )}

        {/* Information on currently active analysis */}
        {analysisData && (
          <div className="active-session-notice">
            <div className="notice-icon" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="16" x2="12" y2="12" />
                <line x1="12" y1="8" x2="12.01" y2="8" />
              </svg>
            </div>
            <div className="notice-body">
              <strong>Active analysis currently in memory</strong>
              <p>
                Target file: <code>{analysisData.file?.name}</code>. You can analyze a new file above or
                view existing quality results.
              </p>
              <button
                type="button"
                className="view-results-btn"
                onClick={() => navigate("/analysis")}
              >
                <span>View Existing Results</span>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M5 12h14" />
                  <path d="m12 5 7 7-7 7" />
                </svg>
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}


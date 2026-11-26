import { useState } from "react";
import CodeDiffViewer from "./CodeDiffViewer";
import VerificationPanel from "./VerificationPanel";
import QualityScorecard from "./QualityScorecard";

/**
 * CodeGuard AI - AI Refactoring Studio Component (Phases 3, 4 & 5)
 * Provides an interactive AI refactoring studio integrated into the CodeGuard dashboard.
 * Connects to POST /refactor, displays refactored code and changes,
 * provides side-by-side code diff viewer, explicit Accept and Reject workflows,
 * and integrates Phase 5 Re-analysis & Verification Engine (POST /verify).
 */
export default function RefactoringStudio({
  originalCode = "",
  filename = "source_file.py",
  language = "Python",
  detectedRisks = [],
  recommendedActions = [],
  analysisData = null,
  onAccept = null,
  onReject = null,
  acceptedCode = null,
  onVerificationComplete = null,
  onNavigateScorecard = null,
  showScorecardInline = false,
  externalVerificationData = null,
}) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [refactorData, setRefactorData] = useState(null);
  const [actionStatus, setActionStatus] = useState("idle"); // "idle" | "refactored" | "accepted" | "rejected"
  const [copyFeedback, setCopyFeedback] = useState(false);
  const [viewerTab, setViewerTab] = useState("diff"); // "diff" | "code"

  // Decision action states (Phase 4/7)
  const [rejectLoading, setRejectLoading] = useState(false);
  const [rejectError, setRejectError] = useState(null);
  const [acceptLoading, setAcceptLoading] = useState(false);
  const [acceptError, setAcceptError] = useState(null);

  // Phase 5: Verification state
  const [verifyLoading, setVerifyLoading] = useState(false);
  const [verifyError, setVerifyError] = useState(null);
  const [verificationData, setVerificationData] = useState(externalVerificationData || null);

  // Derive active filename and language from props or analysisData
  const activeFilename = filename || analysisData?.file?.name || "source_file.py";
  const activeLanguage = language || analysisData?.file?.language || "Python";
  const activeRisks = detectedRisks?.length ? detectedRisks : analysisData?.detected_risks || [];
  const activeActions = recommendedActions?.length ? recommendedActions : analysisData?.recommended_actions || [];

  /**
   * Send refactoring request to backend API
   */
  const handleAutoRefactor = async () => {
    if (!analysisData) {
      setError("Please perform an initial code analysis before triggering refactoring.");
      return;
    }

    if (!originalCode || !originalCode.trim()) {
      setError("Original source code is required for refactoring. Please ensure the file was loaded.");
      return;
    }

    setLoading(true);
    setError(null);
    setVerificationData(null);
    setVerifyError(null);
    setRejectError(null);
    setAcceptError(null);

    const payload = {
      code: originalCode,
      filename: activeFilename,
      language: activeLanguage,
      detected_risks: activeRisks,
      recommended_actions: activeActions,
    };

    try {
      const sendRequest = async (url) => {
        return fetch(url, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify(payload),
        });
      };

      let response;
      try {
        response = await sendRequest("http://127.0.0.1:8000/refactor");
      } catch {
        // Fallback to localhost if 127.0.0.1 is unreachable
        response = await sendRequest("http://localhost:8000/refactor");
      }

      if (!response.ok) {
        let errorDetail = `Refactoring request failed with HTTP ${response.status}`;
        try {
          const errJson = await response.json();
          if (errJson?.detail) {
            errorDetail = typeof errJson.detail === "string" ? errJson.detail : JSON.stringify(errJson.detail);
          }
        } catch {
          // fallback to status code message
        }
        throw new Error(errorDetail);
      }

      const data = await response.json();
      if (!data.success && !data.fallback_used) {
        throw new Error(data.message || "Refactoring service reported an unsuccessful operation.");
      }

      // Brief delay for visual transition
      await new Promise((resolve) => setTimeout(resolve, 350));
      setRefactorData(data);
      setActionStatus("refactored");
    } catch (err) {
      if (err.message === "Failed to fetch" || err.name === "TypeError") {
        setError("Cannot connect to backend server at http://127.0.0.1:8000. Please ensure the backend is running.");
      } else {
        setError(err.message || "An unexpected error occurred during refactoring.");
      }
    } finally {
      setLoading(false);
    }
  };

  /**
   * Handle user accepting the refactored version
   */
  const handleAcceptCode = async () => {
    if (!refactorData || acceptLoading || rejectLoading) return;
    setAcceptLoading(true);
    setAcceptError(null);
    setRejectError(null);

    try {
      if (typeof onAccept === "function") {
        await onAccept(refactorData);
      }
      setActionStatus("accepted");
    } catch (err) {
      setAcceptError(err.message || "Failed to record refactoring acceptance.");
    } finally {
      setAcceptLoading(false);
    }
  };

  /**
   * Handle user rejecting the candidate version
   */
  const handleRejectCode = async () => {
    if (rejectLoading || acceptLoading) return;
    setRejectLoading(true);
    setRejectError(null);
    setAcceptError(null);

    try {
      if (typeof onReject === "function") {
        await onReject(refactorData);
      }
      setActionStatus("rejected");
      setVerificationData(null);
      setVerifyError(null);
    } catch (err) {
      setRejectError(err.message || "Failed to record refactoring rejection.");
    } finally {
      setRejectLoading(false);
    }
  };

  /**
   * Send verification request to backend API (Phase 5)
   * Re-analyzes refactored code, checks syntax/compilation, and generates before/after comparison.
   */
  const handleVerifyCode = async () => {
    if (actionStatus !== "accepted" && !acceptedCode) {
      setVerifyError("Please accept the refactored code candidate before triggering verification.");
      return;
    }

    const targetRefactoredCode = refactorData?.refactored_code || acceptedCode?.refactored_code;
    if (!targetRefactoredCode || !targetRefactoredCode.trim()) {
      setVerifyError("No refactored code is available to verify.");
      return;
    }

    if (!originalCode || !originalCode.trim()) {
      setVerifyError("Original source code is required for before-and-after verification.");
      return;
    }

    setVerifyLoading(true);
    setVerifyError(null);

    const payload = {
      original_code: originalCode,
      refactored_code: targetRefactoredCode,
      filename: activeFilename,
      language: activeLanguage,
      original_analysis: analysisData,
      refactoring_accepted: true,
    };

    try {
      const sendRequest = async (url) => {
        return fetch(url, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify(payload),
        });
      };

      let response;
      try {
        response = await sendRequest("http://127.0.0.1:8000/verify");
      } catch {
        // Fallback to localhost if 127.0.0.1 is unreachable
        response = await sendRequest("http://localhost:8000/verify");
      }

      if (!response.ok) {
        let errorDetail = `Verification request failed with HTTP ${response.status}`;
        try {
          const errJson = await response.json();
          if (errJson?.detail) {
            errorDetail = typeof errJson.detail === "string" ? errJson.detail : JSON.stringify(errJson.detail);
          }
        } catch {
          // fallback
        }
        throw new Error(errorDetail);
      }

      const data = await response.json();
      await new Promise((resolve) => setTimeout(resolve, 350));
      setVerificationData(data);
      if (typeof onVerificationComplete === "function") {
        onVerificationComplete(data);
      }
    } catch (err) {
      if (err.message === "Failed to fetch" || err.name === "TypeError") {
        setVerifyError("Cannot connect to backend verification server at http://127.0.0.1:8000. Please ensure the backend is running.");
      } else {
        setVerifyError(err.message || "An unexpected error occurred during verification.");
      }
    } finally {
      setVerifyLoading(false);
    }
  };

  /**
   * Copy refactored code to clipboard with user feedback
   */
  const handleCopyCode = async () => {
    if (!refactorData?.refactored_code) return;
    try {
      await navigator.clipboard.writeText(refactorData.refactored_code);
      setCopyFeedback(true);
      setTimeout(() => setCopyFeedback(false), 2200);
    } catch {
      // Fallback copy using textarea
      const el = document.createElement("textarea");
      el.value = refactorData.refactored_code;
      document.body.appendChild(el);
      el.select();
      document.execCommand("copy");
      document.body.removeChild(el);
      setCopyFeedback(true);
      setTimeout(() => setCopyFeedback(false), 2200);
    }
  };

  const isFallback = Boolean(refactorData?.fallback_used);
  const codeLines = refactorData?.refactored_code ? refactorData.refactored_code.split("\n") : [];

  return (
    <section className="panel refactoring-studio-panel" id="refactoring-studio">
      {/* ================= STUDIO HEADER ================= */}
      <div className="panel-title studio-header">
        <div className="studio-title-group">
          <div className="studio-icon-badge" aria-hidden="true">
            ✦
          </div>
          <div>
            <h3>AI Refactoring Studio</h3>
            <span className="panel-subtitle">
              Automated Complexity Reduction &amp; Structural Defect Remediation
            </span>
          </div>
        </div>

        <div className="studio-header-meta">
          <span className="analysis-file-badge">{activeFilename}</span>
          <span className="file-lang-pill">{activeLanguage}</span>
          {actionStatus === "accepted" && (
            <span className="studio-status-pill accepted">✓ Accepted</span>
          )}
          {actionStatus === "rejected" && (
            <span className="studio-status-pill rejected">✕ Rejected</span>
          )}
          {actionStatus === "refactored" && !isFallback && (
            <span className="studio-status-pill groq">Groq AI Active</span>
          )}
          {actionStatus === "refactored" && isFallback && (
            <span className="studio-status-pill fallback">Local Fallback</span>
          )}
        </div>
      </div>

      {/* ================= STUDIO OVERVIEW & TRIGGER ================= */}
      <div className="studio-overview">
        <div className="studio-overview-text">
          <p>
            The Refactoring Studio applies automated restructuring rules informed by detected
            cyclomatic complexity, branching depth, and risk indicators to streamline logic without
            altering runtime behavior.
          </p>
          <div className="studio-metrics-inline">
            <span>
              <strong>{activeRisks.length}</strong> {activeRisks.length === 1 ? "Risk" : "Risks"} Targeted
            </span>
            <span>•</span>
            <span>
              <strong>{activeActions.length}</strong> {activeActions.length === 1 ? "Action" : "Actions"} Queued
            </span>
            <span>•</span>
            <span>
              <strong>Original:</strong> {codeLines.length > 0 ? `${originalCode.split("\n").length} lines` : "Loaded"}
            </span>
          </div>
        </div>

        <div className="studio-trigger-box">
          <button
            type="button"
            className="refactor-trigger-btn"
            onClick={handleAutoRefactor}
            disabled={loading || !analysisData}
            aria-label="AI Auto Refactor source code"
          >
            <span className={loading ? "spinner" : "btn-sparkle"} aria-hidden="true">
              {loading ? "⟳" : "✦"}
            </span>
            <span>{loading ? "Optimizing Code via AI..." : "AI Auto Refactor"}</span>
          </button>
        </div>
      </div>

      {/* ================= LOADING STATE INDICATOR ================= */}
      {loading && (
        <div className="studio-loading-state" role="status">
          <div className="studio-loading-spinner" aria-hidden="true"></div>
          <div className="studio-loading-info">
            <strong>Applying Quality Assurance &amp; Defect Intelligence Refactoring...</strong>
            <p>
              Extracting structural hotspots, evaluating guard clauses, and generating safe complexity
              reductions. Please wait.
            </p>
          </div>
        </div>
      )}

      {/* ================= ERROR ALERT ================= */}
      {error && (
        <div className="analyzer-alert analyzer-alert-error studio-alert" role="alert">
          <span className="alert-icon" aria-hidden="true">⚠</span>
          <div className="alert-content">
            <strong>Refactoring Request Failed</strong>
            <div className="alert-message">{error}</div>
          </div>
          <button
            type="button"
            className="alert-dismiss"
            onClick={() => setError(null)}
            aria-label="Dismiss error"
          >
            ×
          </button>
        </div>
      )}

      {/* ================= POST-ACTION STATUS BANNERS ================= */}
      {actionStatus === "accepted" && (
        <div className="studio-status-banner accepted" role="status">
          <div className="status-banner-icon" aria-hidden="true">✓</div>
          <div className="status-banner-content">
            <strong>Refactored Code Candidate Accepted</strong>
            <p>
              The refactored version is preserved and designated as the active candidate for
              Phase 4 comparison and Phase 5 verification. Original uploaded code remains untouched.
            </p>
            <small className="status-banner-note">
              Note: Formal semantic equivalence verification will be performed in Phase 5.
            </small>
          </div>
        </div>
      )}

      {actionStatus === "rejected" && (
        <div className="studio-status-banner rejected" role="status">
          <div className="status-banner-icon" aria-hidden="true">✕</div>
          <div className="status-banner-content">
            <strong>Refactored Code Candidate Discarded</strong>
            <p>
              The generated candidate has been discarded from active review. Original source code and
              metrics remain active. You may request a new refactoring by clicking "AI Auto Refactor" above.
            </p>
          </div>
        </div>
      )}

      {/* ================= REFACTORING RESULTS ================= */}
      {refactorData && (
        <div className="studio-results-container">
          {/* PROVIDER NOTICE */}
          {isFallback ? (
            <div className="studio-provider-card fallback" role="note">
              <div className="provider-header">
                <span className="provider-badge fallback">LOCAL FALLBACK ENGAGED</span>
                <span className="provider-subtext">No External AI Connection</span>
              </div>
              <p className="provider-message">
                {refactorData.message ||
                  "Groq API was unavailable or not configured. The local rule engine preserved the original code unchanged to guarantee zero behavioral regressions."}
              </p>
            </div>
          ) : (
            <div className="studio-provider-card groq" role="note">
              <div className="provider-header">
                <span className="provider-badge groq">GROQ AI ENGINE (LLAMA 3.3 70B)</span>
                <span className="provider-subtext">Automated Generative Refactoring</span>
              </div>
              <p className="provider-message">
                {refactorData.message || "Code refactoring completed successfully."}
              </p>
            </div>
          )}

          {/* SUMMARY OF CHANGES */}
          {refactorData.summary_of_changes && refactorData.summary_of_changes.length > 0 && (
            <div className="studio-changes-section">
              <div className="changes-header">
                <h4>Summary of Code Improvements</h4>
                <span className="changes-count-tag">
                  {refactorData.summary_of_changes.length} {refactorData.summary_of_changes.length === 1 ? "change" : "changes"}
                </span>
              </div>
              <ul className="changes-list">
                {refactorData.summary_of_changes.map((item, idx) => (
                  <li key={idx} className="change-item">
                    <span className="change-check" aria-hidden="true">✓</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* VIEWER VIEW TOGGLE TABS */}
          <div className="studio-viewer-tabs">
            <button
              type="button"
              className={`studio-tab-btn ${viewerTab === "diff" ? "active" : ""}`}
              onClick={() => setViewerTab("diff")}
            >
              Side-by-Side Diff Comparison
            </button>
            <button
              type="button"
              className={`studio-tab-btn ${viewerTab === "code" ? "active" : ""}`}
              onClick={() => setViewerTab("code")}
            >
              Refactored Code Only
            </button>
          </div>

          {/* SIDE-BY-SIDE DIFF VIEWER (DEFAULT) */}
          {viewerTab === "diff" && (
            <CodeDiffViewer
              originalCode={originalCode}
              refactoredCode={refactorData.refactored_code}
              filename={refactorData.filename || activeFilename}
              language={refactorData.language || activeLanguage}
              refactoringStatus={actionStatus}
            />
          )}

          {/* REFACTORED CODE ONLY VIEWER */}
          {viewerTab === "code" && (
            <div className="studio-code-viewer">
              <div className="code-viewer-header">
                <div className="code-viewer-meta">
                  <span className="code-viewer-file">{refactorData.filename || activeFilename}</span>
                  <span className="code-viewer-lang">{refactorData.language || activeLanguage}</span>
                  <span className="code-viewer-lines">{codeLines.length} lines</span>
                </div>
                <button
                  type="button"
                  className="code-copy-btn"
                  onClick={handleCopyCode}
                  title="Copy refactored code to clipboard"
                  aria-label="Copy refactored code"
                >
                  {copyFeedback ? "✓ Copied!" : "📋 Copy Code"}
                </button>
              </div>

              <div className="code-viewer-body">
                <pre className="code-pre-block">
                  <code>
                    {codeLines.map((line, index) => (
                      <div key={index} className="code-line">
                        <span className="code-line-number" aria-hidden="true">
                          {index + 1}
                        </span>
                        <span className="code-line-text">{line}</span>
                      </div>
                    ))}
                  </code>
                </pre>
              </div>
            </div>
          )}

          {/* ACCEPT / REJECT ACTION BUTTONS & VERIFICATION TRIGGER */}
          <div className="studio-actions-footer">
            <div className="actions-explanation">
              <strong>Workflow Decision &amp; Verification</strong>
              <p>
                Accepting designates this refactored candidate as active for Phase 4 comparison and
                unlocks Phase 5 independent verification. Original files are never overwritten.
              </p>
            </div>

            <div className="actions-buttons-row">
              <button
                type="button"
                className={`refactor-accept-btn ${actionStatus === "accepted" ? "active-accepted" : ""}`}
                onClick={handleAcceptCode}
                disabled={acceptLoading || rejectLoading}
                aria-label="Accept refactored code candidate"
              >
                <span aria-hidden="true">{acceptLoading ? "⟳" : "✓"}</span>
                <span>{acceptLoading ? "SAVING ACCEPTANCE..." : actionStatus === "accepted" ? "ACCEPTED (ACTIVE CANDIDATE)" : "ACCEPT REFACTORED CODE"}</span>
              </button>

              <button
                type="button"
                id="reject-refactored-code-btn"
                className={`refactor-reject-btn ${actionStatus === "rejected" ? "active-rejected" : ""}`}
                onClick={handleRejectCode}
                disabled={rejectLoading || acceptLoading}
                aria-label="Reject refactored code candidate"
              >
                <span aria-hidden="true">{rejectLoading ? "⟳" : "✕"}</span>
                <span>{rejectLoading ? "DISCARDING PROPOSAL..." : actionStatus === "rejected" ? "REJECTED (DISCARDED)" : "REJECT REFACTORED CODE"}</span>
              </button>
            </div>

            {/* ERROR BANNER FOR REJECTION OR ACCEPTANCE */}
            {rejectError && (
              <div className="studio-footer-feedback-banner error" role="alert" id="rejection-error-banner">
                <span className="feedback-icon" aria-hidden="true">⚠️</span>
                <div className="feedback-text">
                  <strong>Rejection Action Failed:</strong>
                  <p>{rejectError}</p>
                </div>
              </div>
            )}

            {acceptError && (
              <div className="studio-footer-feedback-banner error" role="alert" id="acceptance-error-banner">
                <span className="feedback-icon" aria-hidden="true">⚠️</span>
                <div className="feedback-text">
                  <strong>Acceptance Action Failed:</strong>
                  <p>{acceptError}</p>
                </div>
              </div>
            )}

            {/* IN-VIEWPORT STATUS BANNER WHEN REJECTED */}
            {actionStatus === "rejected" && !rejectError && (
              <div className="studio-footer-feedback-banner rejected" role="status" id="rejection-feedback-banner">
                <span className="feedback-icon" aria-hidden="true">✕</span>
                <div className="feedback-text">
                  <strong>Refactored Code Candidate Rejected &amp; Discarded</strong>
                  <p>
                    The proposed refactored version has been discarded and recorded as <code>REJECTED</code> in project history.
                    Original source code is active and unchanged. You can request a fresh refactoring via <em>AI Auto Refactor</em> at any time.
                  </p>
                </div>
              </div>
            )}

            {/* IN-VIEWPORT STATUS BANNER WHEN ACCEPTED */}
            {actionStatus === "accepted" && !acceptError && (
              <div className="studio-footer-feedback-banner accepted" role="status" id="acceptance-feedback-banner">
                <span className="feedback-icon" aria-hidden="true">✓</span>
                <div className="feedback-text">
                  <strong>Refactored Candidate Accepted</strong>
                  <p>
                    Designated as the active candidate and saved to history. Phase 5 verification is now unlocked below.
                  </p>
                </div>
              </div>
            )}

            {/* PHASE 5: RE-ANALYZE & VERIFY ACTION */}
            <div className="verification-trigger-container">
              <button
                type="button"
                className={`verify-trigger-btn ${actionStatus === "accepted" ? "active-enabled" : "disabled-locked"}`}
                onClick={handleVerifyCode}
                disabled={actionStatus !== "accepted" || verifyLoading}
                aria-label="Re-analyze and Verify accepted refactored code"
                title={
                  actionStatus === "accepted"
                    ? "Execute Phase 5 independent re-analysis, compilation checks, and delta calculation"
                    : "Accept the refactored code candidate first to enable Phase 5 verification"
                }
              >
                <span className={verifyLoading ? "spinner" : "btn-sparkle"} aria-hidden="true">
                  {verifyLoading ? "⟳" : "✦"}
                </span>
                <span>{verifyLoading ? "Re-analyzing & Verifying..." : "Re-analyze & Verify"}</span>
              </button>

              {actionStatus !== "accepted" ? (
                <span className="verify-lock-hint">
                  🔒 Accept the refactored code candidate above to enable Phase 5 verification
                </span>
              ) : (
                <span className="verify-lock-hint" style={{ color: "var(--risk-low-text)" }}>
                  ✓ Code accepted — Ready for Phase 5 multi-layer verification
                </span>
              )}
            </div>
          </div>

          {/* ================= PHASE 5 VERIFICATION RESULTS PANEL ================= */}
          {/* Render VerificationPanel during verification execution or error */}
          {(verifyLoading || verifyError || (verificationData && !verificationData.success)) && (
            <VerificationPanel
              verificationData={verificationData}
              loading={verifyLoading}
              error={verifyError}
              onDismiss={() => setVerifyError(null)}
            />
          )}

          {/* ================= PHASE 6: QUALITY IMPROVEMENT SCORECARD ================= */}
          {verificationData && verificationData.success && (
            showScorecardInline ? (
              <QualityScorecard
                verificationData={verificationData}
                originalCode={originalCode}
                refactoredCode={refactorData?.refactored_code || acceptedCode?.refactored_code}
                filename={activeFilename}
                language={activeLanguage}
                detectedRisks={activeRisks}
                recommendedActions={activeActions}
              />
            ) : (
              <div className="verification-success-nav-card" role="status">
                <div className="success-banner-content">
                  <span className="success-badge-icon" aria-hidden="true">✓</span>
                  <div>
                    <h4>Phase 5 Verification Completed Successfully</h4>
                    <p>
                      The accepted code candidate passed independent static re-analysis and syntax validation.
                      Detailed metric deltas, circular progress indicators, and audit reports are ready to explore.
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  className="primary-cta-btn highlight"
                  onClick={() => {
                    if (typeof onNavigateScorecard === "function") {
                      onNavigateScorecard();
                    }
                  }}
                >
                  <span>★ View Multi-Page Quality Scorecard →</span>
                </button>
              </div>
            )
          )}
        </div>
      )}
    </section>
  );
}

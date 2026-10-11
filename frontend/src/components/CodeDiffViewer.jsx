import { useState, useMemo, useRef, useEffect } from "react";

/**
 * CodeGuard AI - Side-by-Side Code Diff Viewer (Phase 4)
 * High-performance, zero-dependency line-based visual diff viewer.
 * Computes LCS diff, side-by-side aligned rows, change metrics, and honest no-change detection.
 */

/**
 * Pure JavaScript Line-based LCS diff algorithm
 */
function computeLineDiff(originalCode = "", refactoredCode = "") {
  const normOriginal = (originalCode || "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  const normRefactored = (refactoredCode || "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");

  const origEmpty = !normOriginal.trim();
  const refEmpty = !normRefactored.trim();

  // 1. Identical Check
  if (normOriginal === normRefactored) {
    const lines = normOriginal.length > 0 ? normOriginal.split("\n") : [];
    const rows = lines.map((text, idx) => ({
      left: { lineNumber: idx + 1, text, type: "unchanged" },
      right: { lineNumber: idx + 1, text, type: "unchanged" },
    }));
    return {
      isIdentical: true,
      isWhitespaceOnly: false,
      isEmpty: origEmpty && refEmpty,
      originalLineCount: lines.length,
      refactoredLineCount: lines.length,
      linesAdded: 0,
      linesRemoved: 0,
      linesUnchanged: lines.length,
      linesModified: 0,
      percentChanged: 0,
      rows,
    };
  }

  // 2. Whitespace-only difference check
  const removeAllWs = (s) => (s || "").replace(/\s+/g, "");
  const isWhitespaceOnly = removeAllWs(normOriginal) === removeAllWs(normRefactored);

  const origLines = normOriginal.length > 0 ? normOriginal.split("\n") : [];
  const refLines = normRefactored.length > 0 ? normRefactored.split("\n") : [];

  // Common prefix trimming
  let prefixCount = 0;
  while (
    prefixCount < origLines.length &&
    prefixCount < refLines.length &&
    origLines[prefixCount] === refLines[prefixCount]
  ) {
    prefixCount++;
  }

  // Common suffix trimming
  let suffixCount = 0;
  while (
    suffixCount < origLines.length - prefixCount &&
    suffixCount < refLines.length - prefixCount &&
    origLines[origLines.length - 1 - suffixCount] === refLines[refLines.length - 1 - suffixCount]
  ) {
    suffixCount++;
  }

  const midOrig = origLines.slice(prefixCount, origLines.length - suffixCount);
  const midRef = refLines.slice(prefixCount, refLines.length - suffixCount);

  const M = midOrig.length;
  const N = midRef.length;

  let midEdits = [];

  // Safety check for exceptionally massive middle segments
  if (M * N > 1_500_000) {
    // Fallback line-by-line pairing for massive files to avoid freezing UI
    const maxMid = Math.max(M, N);
    for (let k = 0; k < maxMid; k++) {
      if (k < M && k < N) {
        if (midOrig[k] === midRef[k]) {
          midEdits.push({ type: "unchanged", orig: midOrig[k], ref: midRef[k] });
        } else {
          midEdits.push({ type: "removed", orig: midOrig[k] });
          midEdits.push({ type: "added", ref: midRef[k] });
        }
      } else if (k < M) {
        midEdits.push({ type: "removed", orig: midOrig[k] });
      } else {
        midEdits.push({ type: "added", ref: midRef[k] });
      }
    }
  } else {
    // Dynamic Programming LCS on the trimmed middle section
    const dp = Array.from({ length: M + 1 }, () => new Int32Array(N + 1));
    for (let i = 0; i < M; i++) {
      for (let j = 0; j < N; j++) {
        if (midOrig[i] === midRef[j]) {
          dp[i + 1][j + 1] = dp[i][j] + 1;
        } else {
          dp[i + 1][j + 1] = Math.max(dp[i + 1][j], dp[i][j + 1]);
        }
      }
    }

    let i = M;
    let j = N;
    while (i > 0 || j > 0) {
      if (i > 0 && j > 0 && midOrig[i - 1] === midRef[j - 1]) {
        midEdits.push({ type: "unchanged", orig: midOrig[i - 1], ref: midRef[j - 1] });
        i--;
        j--;
      } else if (j > 0 && (i === 0 || dp[i][j - 1] >= dp[i - 1][j])) {
        midEdits.push({ type: "added", ref: midRef[j - 1] });
        j--;
      } else if (i > 0 && (j === 0 || dp[i][j - 1] < dp[i - 1][j])) {
        midEdits.push({ type: "removed", orig: midOrig[i - 1] });
        i--;
      }
    }
    midEdits.reverse();
  }

  // Combine prefix + middle edits + suffix
  const allEdits = [];
  for (let p = 0; p < prefixCount; p++) {
    allEdits.push({ type: "unchanged", orig: origLines[p], ref: origLines[p] });
  }
  allEdits.push(...midEdits);
  const suffixOrigStart = origLines.length - suffixCount;
  const suffixRefStart = refLines.length - suffixCount;
  for (let s = 0; s < suffixCount; s++) {
    allEdits.push({
      type: "unchanged",
      orig: origLines[suffixOrigStart + s],
      ref: refLines[suffixRefStart + s],
    });
  }

  // Align into side-by-side rows with contiguous modification pairing
  const rows = [];
  let leftLineNum = 1;
  let rightLineNum = 1;
  let idx = 0;
  let linesAdded = 0;
  let linesRemoved = 0;
  let linesUnchanged = 0;
  let linesModified = 0;

  while (idx < allEdits.length) {
    const edit = allEdits[idx];
    if (edit.type === "unchanged") {
      rows.push({
        left: { lineNumber: leftLineNum++, text: edit.orig, type: "unchanged" },
        right: { lineNumber: rightLineNum++, text: edit.ref, type: "unchanged" },
      });
      linesUnchanged++;
      idx++;
    } else {
      // Chunk contiguous modifications
      const removedBlock = [];
      const addedBlock = [];
      while (idx < allEdits.length && allEdits[idx].type !== "unchanged") {
        if (allEdits[idx].type === "removed") {
          removedBlock.push(allEdits[idx].orig);
          linesRemoved++;
        } else if (allEdits[idx].type === "added") {
          addedBlock.push(allEdits[idx].ref);
          linesAdded++;
        }
        idx++;
      }

      const maxBlock = Math.max(removedBlock.length, addedBlock.length);
      const isModification = removedBlock.length > 0 && addedBlock.length > 0;
      if (isModification) {
        linesModified += Math.min(removedBlock.length, addedBlock.length);
      }

      for (let b = 0; b < maxBlock; b++) {
        let leftObj = null;
        let rightObj = null;

        if (b < removedBlock.length) {
          leftObj = {
            lineNumber: leftLineNum++,
            text: removedBlock[b],
            type: isModification ? "modified" : "removed",
          };
        } else {
          leftObj = { lineNumber: null, text: "", type: "empty" };
        }

        if (b < addedBlock.length) {
          rightObj = {
            lineNumber: rightLineNum++,
            text: addedBlock[b],
            type: isModification ? "modified" : "added",
          };
        } else {
          rightObj = { lineNumber: null, text: "", type: "empty" };
        }

        rows.push({ left: leftObj, right: rightObj });
      }
    }
  }

  const originalLineCount = origLines.length;
  const refactoredLineCount = refLines.length;

  // Percentage Calculation:
  // Formula: ((Lines Added + Lines Removed) / Total Affected Lines) * 100%
  // Handled safely: if identical -> 0%; if empty -> 0%; bounded between 0 and 100%.
  const totalBase = Math.max(originalLineCount + linesAdded, 1);
  const percentChanged = Math.min(
    100,
    Number((((linesAdded + linesRemoved) / totalBase) * 100).toFixed(1))
  );

  return {
    isIdentical: false,
    isWhitespaceOnly,
    isEmpty: origEmpty && refEmpty,
    originalLineCount,
    refactoredLineCount,
    linesAdded,
    linesRemoved,
    linesUnchanged,
    linesModified,
    percentChanged,
    rows,
  };
}

export default function CodeDiffViewer({
  originalCode = "",
  refactoredCode = "",
  filename = "source_file.py",
  language = "Python",
  refactoringStatus = "idle",
}) {
  const [viewMode, setViewMode] = useState("split"); // "split" | "unified"
  const [copiedOriginal, setCopiedOriginal] = useState(false);
  const [copiedRefactored, setCopiedRefactored] = useState(false);

  // Synchronized horizontal & vertical scrolling references
  const leftPanelRef = useRef(null);
  const rightPanelRef = useRef(null);
  const isSyncingLeft = useRef(false);
  const isSyncingRight = useRef(false);

  // Compute diff whenever originalCode or refactoredCode changes
  const diff = useMemo(() => {
    return computeLineDiff(originalCode, refactoredCode);
  }, [originalCode, refactoredCode]);

  // Synchronize scrolling between left and right panels in split mode
  const handleLeftScroll = () => {
    if (isSyncingLeft.current) {
      isSyncingLeft.current = false;
      return;
    }
    if (leftPanelRef.current && rightPanelRef.current) {
      isSyncingRight.current = true;
      rightPanelRef.current.scrollTop = leftPanelRef.current.scrollTop;
      rightPanelRef.current.scrollLeft = leftPanelRef.current.scrollLeft;
    }
  };

  const handleRightScroll = () => {
    if (isSyncingRight.current) {
      isSyncingRight.current = false;
      return;
    }
    if (leftPanelRef.current && rightPanelRef.current) {
      isSyncingLeft.current = true;
      leftPanelRef.current.scrollTop = rightPanelRef.current.scrollTop;
      leftPanelRef.current.scrollLeft = rightPanelRef.current.scrollLeft;
    }
  };

  const copyToClipboard = async (text, setFlag) => {
    try {
      await navigator.clipboard.writeText(text);
      setFlag(true);
      setTimeout(() => setFlag(false), 2000);
    } catch {
      // fallback
      const el = document.createElement("textarea");
      el.value = text;
      document.body.appendChild(el);
      el.select();
      document.execCommand("copy");
      document.body.removeChild(el);
      setFlag(true);
      setTimeout(() => setFlag(false), 2000);
    }
  };

  // Validation: both versions must be provided
  if (originalCode === undefined || refactoredCode === undefined) {
    return (
      <div className="diff-empty-container">
        <p>Both original source code and refactored code must be available to render the comparison.</p>
      </div>
    );
  }

  return (
    <div className="code-diff-viewer">
      {/* ================= DIFF STATS & CONTROLS HEADER ================= */}
      <div className="diff-header-bar">
        <div className="diff-title-meta">
          <span className="diff-title-badge">DIFF COMPARISON</span>
          <span className="diff-filename">{filename}</span>
          <span className="file-lang-pill">{language}</span>
          {refactoringStatus === "accepted" && (
            <span className="studio-status-pill accepted">✓ Accepted</span>
          )}
          {refactoringStatus === "rejected" && (
            <span className="studio-status-pill rejected">✕ Rejected</span>
          )}
        </div>

        <div className="diff-header-actions">
          <div className="diff-view-toggle" role="group" aria-label="Diff view layout">
            <button
              type="button"
              className={`toggle-view-btn ${viewMode === "split" ? "active" : ""}`}
              onClick={() => setViewMode("split")}
              title="Side-by-side split comparison"
            >
              Side-by-Side
            </button>
            <button
              type="button"
              className={`toggle-view-btn ${viewMode === "unified" ? "active" : ""}`}
              onClick={() => setViewMode("unified")}
              title="Single continuous unified diff view"
            >
              Unified
            </button>
          </div>
        </div>
      </div>

      {/* ================= CHANGE STATISTICS BAR ================= */}
      <div className="diff-stats-grid">
        <div className="diff-stat-card">
          <span className="diff-stat-label">Original Lines</span>
          <strong className="diff-stat-val neutral">{diff.originalLineCount}</strong>
        </div>

        <div className="diff-stat-card">
          <span className="diff-stat-label">Refactored Lines</span>
          <strong className="diff-stat-val neutral">{diff.refactoredLineCount}</strong>
        </div>

        <div className="diff-stat-card">
          <span className="diff-stat-label">Lines Added</span>
          <strong className="diff-stat-val added">+{diff.linesAdded}</strong>
        </div>

        <div className="diff-stat-card">
          <span className="diff-stat-label">Lines Removed</span>
          <strong className="diff-stat-val removed">-{diff.linesRemoved}</strong>
        </div>

        <div className="diff-stat-card">
          <span className="diff-stat-label">Lines Unchanged</span>
          <strong className="diff-stat-val neutral">{diff.linesUnchanged}</strong>
        </div>

        <div className="diff-stat-card" title="Calculation: ((Lines Added + Removed) / Total Base Lines) * 100%">
          <span className="diff-stat-label">Lines Changed</span>
          <strong className={`diff-stat-val ${diff.percentChanged > 0 ? "highlight" : "neutral"}`}>
            {diff.percentChanged}%
          </strong>
        </div>
      </div>

      {/* ================= NO-CHANGE & SPECIAL BANNERS ================= */}
      {diff.isIdentical && !diff.isEmpty && (
        <div className="diff-alert-banner neutral" role="status">
          <div className="diff-alert-icon">ℹ</div>
          <div className="diff-alert-body">
            <strong>No Changes Detected</strong>
            <p>
              The refactored code candidate is identical to the original source code. Lines added: 0,
              lines removed: 0, changed: 0.0%.
            </p>
            <small>
              The refactoring service returned unchanged code to guarantee zero regressions.
            </small>
          </div>
        </div>
      )}

      {diff.isWhitespaceOnly && !diff.isIdentical && (
        <div className="diff-alert-banner info" role="status">
          <div className="diff-alert-icon">✦</div>
          <div className="diff-alert-body">
            <strong>Formatting / Whitespace-Only Changes</strong>
            <p>
              Only indentation, line breaks, or whitespace formatting differences were detected.
              Programmatic tokens and algorithms remain untouched.
            </p>
          </div>
        </div>
      )}

      {diff.isEmpty && (
        <div className="diff-alert-banner neutral" role="status">
          <div className="diff-alert-icon">📄</div>
          <div className="diff-alert-body">
            <strong>Empty Source Code</strong>
            <p>Both original and refactored code bodies are empty.</p>
          </div>
        </div>
      )}

      {/* ================= SPLIT VIEW (SIDE-BY-SIDE) ================= */}
      {viewMode === "split" && (
        <div className="diff-split-container">
          {/* LEFT: ORIGINAL CODE PANEL */}
          <div className="diff-panel-column left-column">
            <div className="column-panel-header">
              <div className="column-header-title">
                <span className="column-dot original"></span>
                <strong>ORIGINAL CODE</strong>
                <span className="column-line-tag">{diff.originalLineCount} lines</span>
              </div>
              <button
                type="button"
                className="column-copy-btn"
                onClick={() => copyToClipboard(originalCode, setCopiedOriginal)}
                title="Copy original code"
              >
                {copiedOriginal ? "✓ Copied" : "Copy"}
              </button>
            </div>

            <div
              className="diff-code-scrollable"
              ref={leftPanelRef}
              onScroll={handleLeftScroll}
            >
              <table className="diff-code-table">
                <tbody>
                  {diff.rows.map((row, idx) => (
                    <tr
                      key={idx}
                      className={`diff-tr diff-tr-${row.left.type}`}
                    >
                      <td className="diff-td-num">
                        {row.left.lineNumber !== null ? row.left.lineNumber : "—"}
                      </td>
                      <td className="diff-td-marker">
                        {row.left.type === "removed" && "-"}
                        {row.left.type === "modified" && "~"}
                      </td>
                      <td className="diff-td-code">
                        <pre>{row.left.text}</pre>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* RIGHT: REFACTORED CODE PANEL */}
          <div className="diff-panel-column right-column">
            <div className="column-panel-header">
              <div className="column-header-title">
                <span className="column-dot refactored"></span>
                <strong>REFACTORED CODE</strong>
                <span className="column-line-tag">{diff.refactoredLineCount} lines</span>
              </div>
              <button
                type="button"
                className="column-copy-btn"
                onClick={() => copyToClipboard(refactoredCode, setCopiedRefactored)}
                title="Copy refactored code"
              >
                {copiedRefactored ? "✓ Copied" : "Copy"}
              </button>
            </div>

            <div
              className="diff-code-scrollable"
              ref={rightPanelRef}
              onScroll={handleRightScroll}
            >
              <table className="diff-code-table">
                <tbody>
                  {diff.rows.map((row, idx) => (
                    <tr
                      key={idx}
                      className={`diff-tr diff-tr-${row.right.type}`}
                    >
                      <td className="diff-td-num">
                        {row.right.lineNumber !== null ? row.right.lineNumber : "—"}
                      </td>
                      <td className="diff-td-marker">
                        {row.right.type === "added" && "+"}
                        {row.right.type === "modified" && "~"}
                      </td>
                      <td className="diff-td-code">
                        <pre>{row.right.text}</pre>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ================= UNIFIED VIEW (INLINE DIFF) ================= */}
      {viewMode === "unified" && (
        <div className="diff-unified-container">
          <div className="unified-panel-header">
            <strong>UNIFIED CONTINUOUS DIFF</strong>
            <span className="column-line-tag">
              {diff.rows.length} total aligned rows
            </span>
          </div>

          <div className="diff-code-scrollable unified-scrollable">
            <table className="diff-code-table">
              <tbody>
                {diff.rows.map((row, idx) => {
                  // If both are unchanged
                  if (row.left.type === "unchanged" && row.right.type === "unchanged") {
                    return (
                      <tr key={idx} className="diff-tr diff-tr-unchanged">
                        <td className="diff-td-num">{row.left.lineNumber}</td>
                        <td className="diff-td-num">{row.right.lineNumber}</td>
                        <td className="diff-td-marker"> </td>
                        <td className="diff-td-code">
                          <pre>{row.left.text}</pre>
                        </td>
                      </tr>
                    );
                  }

                  // If left has deletion
                  const elements = [];
                  if (row.left.type !== "empty") {
                    elements.push(
                      <tr key={`${idx}-del`} className="diff-tr diff-tr-removed">
                        <td className="diff-td-num">{row.left.lineNumber}</td>
                        <td className="diff-td-num">—</td>
                        <td className="diff-td-marker">-</td>
                        <td className="diff-td-code">
                          <pre>{row.left.text}</pre>
                        </td>
                      </tr>
                    );
                  }

                  // If right has addition
                  if (row.right.type !== "empty") {
                    elements.push(
                      <tr key={`${idx}-add`} className="diff-tr diff-tr-added">
                        <td className="diff-td-num">—</td>
                        <td className="diff-td-num">{row.right.lineNumber}</td>
                        <td className="diff-td-marker">+</td>
                        <td className="diff-td-code">
                          <pre>{row.right.text}</pre>
                        </td>
                      </tr>
                    );
                  }

                  return elements;
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ================= DIFF FOOTER LEGEND ================= */}
      <div className="diff-legend-footer">
        <div className="legend-items">
          <span className="legend-badge added">+ Added Line</span>
          <span className="legend-badge removed">- Removed Line</span>
          <span className="legend-badge modified">~ Modified Line</span>
          <span className="legend-badge neutral">Unchanged</span>
        </div>
        <span className="diff-formula-note">
          Formula: Δ % = ((Added + Removed) / Total Affected Lines) × 100%
        </span>
      </div>
    </div>
  );
}

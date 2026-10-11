import React from "react";
import CircularProgressRing from "./CircularProgressRing";

/**
 * PAGE 2 – QUALITY COMPARISON
 *
 * Displays:
 * - Original vs refactored circular score indicators.
 * - Cyclomatic complexity.
 * - Branch count.
 * - Structural risk.
 * - AI defect probability.
 * - Hybrid risk.
 * - Lines of code.
 * - Before/after metric comparison.
 */
export default function QualityComparisonPage({
  origIndexData,
  refIndexData,
  indexDelta,
  origStructQuality = 50,
  refStructQuality = 50,
  structQualityDelta = 0,
  origMaint = 50,
  refMaint = 50,
  maintDelta = 0,
  metric_comparison = {},
  onNavigate = null,
}) {
  const formatDelta = (val, isPercentage = false) => {
    if (val === undefined || val === null) return "0";
    const sign = val > 0 ? "+" : "";
    if (isPercentage) {
      return `${sign}${(val * 100).toFixed(1)}%`;
    }
    return `${sign}${typeof val === "number" ? val.toFixed(1) : val}`;
  };

  return (
    <div className="scorecard-page page-comparison animation-fade-in" id="scorecard-page-comparison">
      <div className="page-header-block">
        <span className="page-step-tag">PAGE 2 OF 6</span>
        <h4 className="page-heading">Detailed Software Quality Comparison</h4>
        <p className="page-subheading">
          Side-by-side circular indicators and comprehensive 6-dimension software quality comparison matrix.
        </p>
      </div>

      {/* Circular Progress Rings Grid */}
      <div className="circular-rings-grid">
        <CircularProgressRing
          value={origIndexData ? origIndexData.index : 0}
          displayValue={origIndexData ? origIndexData.display : "N/A"}
          color="#6366f1"
          label="Baseline Quality"
          sublabel="Pre-refactoring baseline index"
        />
        <CircularProgressRing
          value={refIndexData ? refIndexData.index : 0}
          displayValue={refIndexData ? refIndexData.display : "N/A"}
          color={indexDelta >= 0 ? "#10b981" : "#ef4444"}
          label="Refactored Quality"
          sublabel="Post-refactoring candidate"
          deltaBadge={indexDelta !== null ? (indexDelta > 0 ? `+${indexDelta.toFixed(1)} pts` : `${indexDelta.toFixed(1)} pts`) : null}
          deltaType={indexDelta >= 0 ? "positive" : "negative"}
        />
        <CircularProgressRing
          value={refStructQuality}
          displayValue={`${refStructQuality.toFixed(0)}%`}
          color="#06b6d4"
          label="Structural Quality"
          sublabel={`Baseline: ${origStructQuality.toFixed(0)}% → Refactored: ${refStructQuality.toFixed(0)}%`}
          deltaBadge={structQualityDelta !== 0 ? `${structQualityDelta > 0 ? "+" : ""}${structQualityDelta.toFixed(0)}%` : null}
          deltaType={structQualityDelta >= 0 ? "positive" : "negative"}
        />
        <CircularProgressRing
          value={refMaint}
          displayValue={`${refMaint.toFixed(0)}%`}
          color="#8b5cf6"
          label="Maintainability Health"
          sublabel={`Baseline: ${origMaint.toFixed(0)}% → Refactored: ${refMaint.toFixed(0)}%`}
          deltaBadge={maintDelta !== 0 ? `${maintDelta > 0 ? "+" : ""}${maintDelta.toFixed(0)}%` : null}
          deltaType={maintDelta >= 0 ? "positive" : "negative"}
        />
      </div>

      {/* Metric Comparison Table */}
      <div className="scorecard-table-wrapper">
        <table className="scorecard-comparison-table">
          <thead>
            <tr>
              <th>Quality Dimension</th>
              <th>Baseline Original</th>
              <th>Refactored Code</th>
              <th>Net Delta</th>
              <th>Classification</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>
                <strong>Cyclomatic Complexity v(g)</strong>
                <span className="table-row-sub">Independent execution paths</span>
              </td>
              <td>{metric_comparison.original_complexity ?? "—"}</td>
              <td><strong>{metric_comparison.refactored_complexity ?? "—"}</strong></td>
              <td className={(metric_comparison.complexity_difference ?? 0) < 0 ? "text-improved" : (metric_comparison.complexity_difference ?? 0) > 0 ? "text-regressed" : "text-unchanged"}>
                {formatDelta(metric_comparison.complexity_difference)}
              </td>
              <td>
                <span className={`table-status-pill ${(metric_comparison.complexity_difference ?? 0) < 0 ? "pill-improved" : (metric_comparison.complexity_difference ?? 0) > 0 ? "pill-regressed" : "pill-unchanged"}`}>
                  {(metric_comparison.complexity_difference ?? 0) < 0 && "✓ Simplified"}
                  {(metric_comparison.complexity_difference ?? 0) > 0 && "⚠ More Paths"}
                  {(metric_comparison.complexity_difference ?? 0) === 0 && "Unchanged"}
                </span>
              </td>
            </tr>

            <tr>
              <td>
                <strong>Branch Count</strong>
                <span className="table-row-sub">Conditional splits &amp; forks</span>
              </td>
              <td>{metric_comparison.original_branch_count ?? "—"}</td>
              <td><strong>{metric_comparison.refactored_branch_count ?? "—"}</strong></td>
              <td className={(metric_comparison.branch_count_difference ?? 0) < 0 ? "text-improved" : (metric_comparison.branch_count_difference ?? 0) > 0 ? "text-regressed" : "text-unchanged"}>
                {formatDelta(metric_comparison.branch_count_difference)}
              </td>
              <td>
                <span className={`table-status-pill ${(metric_comparison.branch_count_difference ?? 0) < 0 ? "pill-improved" : (metric_comparison.branch_count_difference ?? 0) > 0 ? "pill-regressed" : "pill-unchanged"}`}>
                  {(metric_comparison.branch_count_difference ?? 0) < 0 && "✓ Reduced"}
                  {(metric_comparison.branch_count_difference ?? 0) > 0 && "⚠ Added"}
                  {(metric_comparison.branch_count_difference ?? 0) === 0 && "Unchanged"}
                </span>
              </td>
            </tr>

            <tr>
              <td>
                <strong>Structural Code Risk</strong>
                <span className="table-row-sub">Static rule engine penalty score</span>
              </td>
              <td>{metric_comparison.original_structural_risk !== undefined ? `${(metric_comparison.original_structural_risk * 100).toFixed(1)}%` : "—"}</td>
              <td><strong>{metric_comparison.refactored_structural_risk !== undefined ? `${(metric_comparison.refactored_structural_risk * 100).toFixed(1)}%` : "—"}</strong></td>
              <td className={(metric_comparison.structural_risk_difference ?? 0) < 0 ? "text-improved" : (metric_comparison.structural_risk_difference ?? 0) > 0 ? "text-regressed" : "text-unchanged"}>
                {formatDelta(metric_comparison.structural_risk_difference, true)}
              </td>
              <td>
                <span className={`table-status-pill ${(metric_comparison.structural_risk_difference ?? 0) < 0 ? "pill-improved" : (metric_comparison.structural_risk_difference ?? 0) > 0 ? "pill-regressed" : "pill-unchanged"}`}>
                  {(metric_comparison.structural_risk_difference ?? 0) < 0 && "✓ Lower Risk"}
                  {(metric_comparison.structural_risk_difference ?? 0) > 0 && "⚠ Higher Risk"}
                  {(metric_comparison.structural_risk_difference ?? 0) === 0 && "Unchanged"}
                </span>
              </td>
            </tr>

            <tr>
              <td>
                <strong>AI Defect Probability</strong>
                <span className="table-row-sub">NASA KC1 XGBoost model estimate</span>
              </td>
              <td>{metric_comparison.original_defect_probability !== undefined ? `${(metric_comparison.original_defect_probability * 100).toFixed(1)}%` : "—"}</td>
              <td><strong>{metric_comparison.refactored_defect_probability !== undefined ? `${(metric_comparison.refactored_defect_probability * 100).toFixed(1)}%` : "—"}</strong></td>
              <td className={(metric_comparison.defect_probability_difference ?? 0) < 0 ? "text-improved" : (metric_comparison.defect_probability_difference ?? 0) > 0 ? "text-regressed" : "text-unchanged"}>
                {formatDelta(metric_comparison.defect_probability_difference, true)}
              </td>
              <td>
                <span className={`table-status-pill ${(metric_comparison.defect_probability_difference ?? 0) < 0 ? "pill-improved" : (metric_comparison.defect_probability_difference ?? 0) > 0 ? "pill-regressed" : "pill-unchanged"}`}>
                  {(metric_comparison.defect_probability_difference ?? 0) < 0 && "✓ Improved"}
                  {(metric_comparison.defect_probability_difference ?? 0) > 0 && "⚠ Shift Up"}
                  {(metric_comparison.defect_probability_difference ?? 0) === 0 && "Unchanged"}
                </span>
              </td>
            </tr>

            <tr>
              <td>
                <strong>Hybrid Risk Tier</strong>
                <span className="table-row-sub">Composite 60/40 engine classification</span>
              </td>
              <td>
                <span className={`risk-pill-inline risk-${(metric_comparison.original_final_risk_level || "low").toLowerCase()}`}>
                  {metric_comparison.original_final_risk_level || "LOW"}
                </span>
              </td>
              <td>
                <span className={`risk-pill-inline risk-${(metric_comparison.refactored_final_risk_level || "low").toLowerCase()}`}>
                  {metric_comparison.refactored_final_risk_level || "LOW"}
                </span>
              </td>
              <td>{metric_comparison.original_final_risk_level === metric_comparison.refactored_final_risk_level ? "0" : "Shift"}</td>
              <td>
                <span className={`table-status-pill ${metric_comparison.original_final_risk_level !== metric_comparison.refactored_final_risk_level ? "pill-improved" : "pill-unchanged"}`}>
                  {metric_comparison.original_final_risk_level !== metric_comparison.refactored_final_risk_level ? "✓ Tier Shift" : "Stable Tier"}
                </span>
              </td>
            </tr>

            <tr>
              <td>
                <strong>Lines of Code (LOC)</strong>
                <span className="table-row-sub">Physical line count</span>
              </td>
              <td>{metric_comparison.original_loc ?? "—"}</td>
              <td><strong>{metric_comparison.refactored_loc ?? "—"}</strong></td>
              <td>{formatDelta(metric_comparison.loc_difference)}</td>
              <td>
                <span className="table-status-pill pill-neutral">Structural</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      {/* Page Navigation Bar */}
      {onNavigate && (
        <div className="page-next-bar">
          <button type="button" className="btn-page-link secondary" onClick={() => onNavigate("overview")}>
            ← Back to Page 1 – Overview
          </button>
          <button type="button" className="btn-page-link" onClick={() => onNavigate("improvements")}>
            Go to Page 3 – Improvements &amp; Regressions →
          </button>
        </div>
      )}
    </div>
  );
}

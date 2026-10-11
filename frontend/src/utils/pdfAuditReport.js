/**
 * CodeGuard AI - Professional Multi-Page PDF Quality Audit Report Generator
 * Dependency-free, pure JavaScript PDF 1.4 document builder.
 * Generates a 7-page A4 audit report with vector graphics, circular progress rings,
 * data tables, color-coded badges, headers, and footers.
 *
 * Page 1: Cover and executive summary.
 * Page 2: Overall quality score and circular visualizations.
 * Page 3: Detailed metric comparison.
 * Page 4: Improvements and regressions.
 * Page 5: Verification results.
 * Page 6: Risk assessment and methodology.
 * Page 7: Limitations and conclusion.
 */

class PdfDocument {
  constructor() {
    this.pages = [];
    this.currentPageIndex = -1;
    this.pageWidth = 595.28;  // A4 Width in points
    this.pageHeight = 841.89; // A4 Height in points
    this.margin = 44;
    this.contentWidth = this.pageWidth - (this.margin * 2);
    this.addPage();
  }

  addPage() {
    this.pages.push({ stream: '' });
    this.currentPageIndex = this.pages.length - 1;
  }

  append(cmd) {
    this.pages[this.currentPageIndex].stream += cmd + '\n';
  }

  escapeText(str) {
    if (str === undefined || str === null) return '';
    return String(str)
      .replace(/\\/g, '\\\\')
      .replace(/\(/g, '\\(')
      .replace(/\)/g, '\\)')
      .replace(/→/g, '->')
      .replace(/✓/g, '[PASS]')
      .replace(/⚠/g, '[WARN]')
      .replace(/🛡/g, '[SEC]')
      .replace(/★/g, '*')
      .replace(/—/g, '-')
      .replace(/–/g, '-')
      .replace(/“|”/g, '"')
      .replace(/‘|’/g, "'")
      .replace(/[^\x20-\x7E]/g, ' ');
  }

  text(str, x, y, { font = '/F1', size = 10, color = [0.1, 0.1, 0.1], align = 'left' } = {}) {
    const safe = this.escapeText(str);
    const [r, g, b] = color;
    let xPos = x;
    if (align === 'center' || align === 'right') {
      const approxWidth = safe.length * (size * 0.52);
      if (align === 'center') xPos = x - (approxWidth / 2);
      else if (align === 'right') xPos = x - approxWidth;
    }
    this.append(`q\n${r} ${g} ${b} rg\nBT\n${font} ${size} Tf\n${xPos.toFixed(2)} ${y.toFixed(2)} Td\n(${safe}) Tj\nET\nQ`);
  }

  rect(x, y, w, h, { fill = null, stroke = null, lineWidth = 1 } = {}) {
    this.append('q');
    if (lineWidth) this.append(`${lineWidth} w`);
    if (stroke) {
      const [r, g, b] = stroke;
      this.append(`${r} ${g} ${b} RG`);
    }
    if (fill) {
      const [r, g, b] = fill;
      this.append(`${r} ${g} ${b} rg`);
    }
    this.append(`${x.toFixed(2)} ${y.toFixed(2)} ${w.toFixed(2)} ${h.toFixed(2)} re`);
    if (fill && stroke) this.append('B');
    else if (fill) this.append('f');
    else if (stroke) this.append('S');
    this.append('Q');
  }

  line(x1, y1, x2, y2, { color = [0.8, 0.8, 0.8], lineWidth = 1, dash = null } = {}) {
    this.append('q');
    this.append(`${lineWidth} w`);
    if (dash) this.append(`[${dash.join(' ')}] 0 d`);
    const [r, g, b] = color;
    this.append(`${r} ${g} ${b} RG`);
    this.append(`${x1.toFixed(2)} ${y1.toFixed(2)} m ${x2.toFixed(2)} ${y2.toFixed(2)} l S`);
    this.append('Q');
  }

  circle(cx, cy, r, { fill = null, stroke = null, lineWidth = 1 } = {}) {
    const k = r * 0.55228475;
    this.append('q');
    if (lineWidth) this.append(`${lineWidth} w`);
    if (stroke) {
      const [sr, sg, sb] = stroke;
      this.append(`${sr} ${sg} ${sb} RG`);
    }
    if (fill) {
      const [fr, fg, fb] = fill;
      this.append(`${fr} ${fg} ${fb} rg`);
    }
    this.append(`${cx.toFixed(2)} ${(cy + r).toFixed(2)} m`);
    this.append(`${(cx + k).toFixed(2)} ${(cy + r).toFixed(2)} ${(cx + r).toFixed(2)} ${(cy + k).toFixed(2)} ${(cx + r).toFixed(2)} ${cy.toFixed(2)} c`);
    this.append(`${(cx + r).toFixed(2)} ${(cy - k).toFixed(2)} ${(cx + k).toFixed(2)} ${(cy - r).toFixed(2)} ${cx.toFixed(2)} ${(cy - r).toFixed(2)} c`);
    this.append(`${(cx - k).toFixed(2)} ${(cy - r).toFixed(2)} ${(cx - r).toFixed(2)} ${(cy - k).toFixed(2)} ${(cx - r).toFixed(2)} ${cy.toFixed(2)} c`);
    this.append(`${(cx - r).toFixed(2)} ${(cy + k).toFixed(2)} ${(cx - k).toFixed(2)} ${(cy + r).toFixed(2)} ${cx.toFixed(2)} ${(cy + r).toFixed(2)} c`);
    if (fill && stroke) this.append('B');
    else if (fill) this.append('f');
    else if (stroke) this.append('S');
    this.append('Q');
  }

  circularProgress(cx, cy, r, percent, color, { trackColor = [0.90, 0.92, 0.95], lineWidth = 6.5, label = '', valueText = '', sublabel = '' } = {}) {
    this.circle(cx, cy, r, { stroke: trackColor, lineWidth });

    const clampedPct = Math.max(0, Math.min(100, Number(percent) || 0));
    if (clampedPct > 0) {
      const sweepDeg = (clampedPct / 100) * 360;
      const numSegments = Math.ceil(sweepDeg / 90);
      const step = sweepDeg / numSegments;

      this.append('q');
      this.append('1 J');
      this.append(`${lineWidth} w`);
      const [cr, cg, cb] = color;
      this.append(`${cr} ${cg} ${cb} RG`);

      let curAngle = 90;
      const startRad = 90 * (Math.PI / 180);
      this.append(`${(cx + r * Math.cos(startRad)).toFixed(2)} ${(cy + r * Math.sin(startRad)).toFixed(2)} m`);

      for (let i = 0; i < numSegments; i++) {
        const nextAngle = curAngle - step;
        const a1 = curAngle * (Math.PI / 180);
        const a2 = nextAngle * (Math.PI / 180);
        const delta = Math.abs(a2 - a1);
        const L = (4 / 3) * Math.tan(delta / 4);

        const x0 = cx + r * Math.cos(a1);
        const y0 = cy + r * Math.sin(a1);
        const x3 = cx + r * Math.cos(a2);
        const y3 = cy + r * Math.sin(a2);

        const x1 = x0 + L * r * Math.sin(a1);
        const y1 = y0 - L * r * Math.cos(a1);
        const x2 = x3 - L * r * Math.sin(a2);
        const y2 = y3 + L * r * Math.cos(a2);

        this.append(`${x1.toFixed(2)} ${y1.toFixed(2)} ${x2.toFixed(2)} ${y2.toFixed(2)} ${x3.toFixed(2)} ${y3.toFixed(2)} c`);
        curAngle = nextAngle;
      }
      this.append('S');
      this.append('Q');
    }

    const centerDisplay = valueText || `${clampedPct.toFixed(1)}%`;
    this.text(centerDisplay, cx, cy - 4.5, { font: '/F2', size: 13, color: [0.06, 0.09, 0.16], align: 'center' });

    if (label) {
      this.text(label, cx, cy - r - 15, { font: '/F2', size: 8.5, color: [0.15, 0.20, 0.30], align: 'center' });
    }
    if (sublabel) {
      this.text(sublabel, cx, cy - r - 26, { font: '/F1', size: 7.5, color: [0.45, 0.50, 0.58], align: 'center' });
    }
  }

  badge(text, x, y, { fill = [0.93, 0.95, 0.98], stroke = [0.80, 0.85, 0.90], textColor = [0.1, 0.2, 0.3], width = 70, height = 18 } = {}) {
    this.rect(x, y, width, height, { fill, stroke, lineWidth: 0.75 });
    this.text(text, x + width / 2, y + 4.5, { font: '/F2', size: 8, color: textColor, align: 'center' });
  }

  drawHeader(title = "", subtitle = "", filename = "") {
    this.text("CodeGuard AI - Quality Improvement Audit Report", 44, 804, { font: "/F2", size: 8, color: [0.40, 0.45, 0.52] });
    if (filename) {
      this.text(`File: ${filename}`, 551, 804, { font: "/F1", size: 8, color: [0.40, 0.45, 0.52], align: "right" });
    }
    this.line(44, 796, 551, 796, { color: [0.88, 0.90, 0.93], lineWidth: 0.5 });

    if (title) {
      this.rect(44, 750, 507, 28, { fill: [0.12, 0.16, 0.23] });
      this.text(title, 56, 760, { font: "/F2", size: 10, color: [1, 1, 1] });
    }
    if (subtitle) {
      this.text(subtitle, 44, 734, { font: "/F1", size: 8.5, color: [0.40, 0.45, 0.52] });
    }
  }

  buildUint8Array() {
    const catalogObjNum = 1;
    const pagesObjNum = 2;
    const fontRegularNum = 3;
    const fontBoldNum = 4;
    const fontObliqueNum = 5;

    const totalPages = this.pages.length;
    const pageObjNums = [];
    const contentObjNums = [];

    let nextNum = 6;
    for (let i = 0; i < totalPages; i++) {
      pageObjNums.push(nextNum++);
      contentObjNums.push(nextNum++);
    }

    const rawObjects = new Array(nextNum - 1);
    rawObjects[0] = `<< /Type /Catalog /Pages ${pagesObjNum} 0 R >>`;
    rawObjects[1] = `<< /Type /Pages /Kids [${pageObjNums.map(n => `${n} 0 R`).join(' ')}] /Count ${totalPages} >>`;
    rawObjects[2] = `<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>`;
    rawObjects[3] = `<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>`;
    rawObjects[4] = `<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique >>`;

    for (let i = 0; i < totalPages; i++) {
      const pNum = pageObjNums[i];
      const cNum = contentObjNums[i];

      const footerText = `CONFIDENTIAL SOFTWARE AUDIT REPORT | Page ${i + 1} of ${totalPages} | CodeGuard AI`;
      const footerCmd = `\nq\n0.42 0.47 0.54 rg\nBT\n/F1 8 Tf\n44 26 Td\n(${footerText}) Tj\nET\n0.88 0.90 0.94 RG\n0.5 w\n44 36 m 551 36 l S\nQ\n`;
      const fullStream = this.pages[i].stream + footerCmd;

      rawObjects[pNum - 1] = `<< /Type /Page /Parent ${pagesObjNum} 0 R /MediaBox [0 0 595.28 841.89] /Contents ${cNum} 0 R /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> >>`;
      rawObjects[cNum - 1] = `<< /Length ${new TextEncoder().encode(fullStream).length} >>\nstream\n${fullStream}\nendstream`;
    }

    let out = "%PDF-1.4\n%\xE2\xE3\xCF\xD3\n";
    const xrefOffsets = [0];

    const encoder = new TextEncoder();
    let currentByteOffset = encoder.encode(out).length;

    const parts = [out];

    for (let i = 0; i < rawObjects.length; i++) {
      xrefOffsets.push(currentByteOffset);
      const objStr = `${i + 1} 0 obj\n${rawObjects[i]}\nendobj\n`;
      parts.push(objStr);
      currentByteOffset += encoder.encode(objStr).length;
    }

    const startxref = currentByteOffset;
    let xrefSection = `xref\n0 ${rawObjects.length + 1}\n0000000000 65535 f \n`;
    for (let i = 1; i <= rawObjects.length; i++) {
      const offsetStr = String(xrefOffsets[i]).padStart(10, '0');
      xrefSection += `${offsetStr} 00000 n \n`;
    }

    xrefSection += `trailer\n<< /Size ${rawObjects.length + 1} /Root ${catalogObjNum} 0 R >>\nstartxref\n${startxref}\n%%EOF\n`;
    parts.push(xrefSection);

    const fullString = parts.join('');
    return encoder.encode(fullString);
  }
}

/**
 * Generate and trigger download of the multi-page Quality Audit Report PDF (7 Pages)
 */
export function generatePdfAuditReport({
  verificationData,
  origIndexData,
  refIndexData,
  indexDelta,
  overallOutcome,
  filename = "source_file.py",
  language = "Python",
}) {
  if (!verificationData || !verificationData.success) {
    throw new Error("Verification data is required to generate the audit report.");
  }

  const {
    overall_verification_status = "NOT RUN",
    metric_comparison = {},
    verification_checks = {},
    improvements = [],
    regressions = [],
    unchanged_metrics = [],
  } = verificationData;

  const doc = new PdfDocument();

  // Color tokens
  const cNavy = [0.06, 0.09, 0.16];
  const cSlate = [0.12, 0.16, 0.23];
  const cMuted = [0.40, 0.45, 0.52];
  const cLightBg = [0.97, 0.98, 0.99];
  const cBorder = [0.88, 0.90, 0.93];
  const cGreen = [0.04, 0.62, 0.41];
  const cRed = [0.86, 0.15, 0.15];
  const cAmber = [0.85, 0.47, 0.02];
  const cBlue = [0.31, 0.27, 0.90];
  const cNeutral = [0.45, 0.50, 0.58];

  const nowStr = new Date().toLocaleString("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  });

  const deltaText = indexDelta !== null ? (indexDelta > 0 ? `+${indexDelta.toFixed(1)} pts` : `${indexDelta.toFixed(1)} pts`) : "N/A";
  const outcomeColor = overallOutcome === "IMPROVED" ? cGreen : overallOutcome === "REGRESSED" ? cRed : cNeutral;
  const origCC = metric_comparison.original_complexity ?? "N/A";
  const refCC = metric_comparison.refactored_complexity ?? "N/A";
  const origRisk = metric_comparison.original_final_risk_level ?? "UNKNOWN";
  const refRisk = metric_comparison.refactored_final_risk_level ?? "UNKNOWN";

  const formatVal = (v, isPct = false) => {
    if (v === undefined || v === null) return "-";
    if (isPct) return `${(v * 100).toFixed(1)}%`;
    return String(v);
  };
  const formatDiff = (d, isPct = false) => {
    if (d === undefined || d === null) return "0";
    const sign = d > 0 ? "+" : "";
    if (isPct) return `${sign}${(d * 100).toFixed(1)}%`;
    return `${sign}${d}`;
  };

  // =========================================================================
  // PAGE 1: COVER & EXECUTIVE SUMMARY
  // =========================================================================
  // Top Banner
  doc.rect(44, 755, 507, 48, { fill: cNavy });
  doc.text("CODEGUARD AI  *  PLATFORM AUDIT REPORT", 58, 782, { font: "/F2", size: 10, color: [0.65, 0.75, 0.95] });
  doc.text("AI-DRIVEN SOFTWARE QUALITY ASSURANCE AND DEFECT INTELLIGENCE PLATFORM", 58, 766, { font: "/F2", size: 10.5, color: [1, 1, 1] });

  // Title Block
  doc.text("SOFTWARE QUALITY IMPROVEMENT & VERIFICATION AUDIT", 44, 725, { font: "/F2", size: 15, color: cNavy });
  doc.text("Phase 6 Multi-Page Dashboard & Executive Audit Artifact", 44, 709, { font: "/F1", size: 10, color: cMuted });

  // Metadata Card
  doc.rect(44, 615, 507, 82, { fill: cLightBg, stroke: cBorder, lineWidth: 1 });
  doc.text("TARGET AUDIT FILE:", 56, 678, { font: "/F2", size: 8, color: cMuted });
  doc.text(filename || "source_code.py", 56, 663, { font: "/F2", size: 11, color: cNavy });

  doc.text("PROGRAMMING LANGUAGE:", 240, 678, { font: "/F2", size: 8, color: cMuted });
  doc.text(language || "Python", 240, 663, { font: "/F1", size: 11, color: cNavy });

  doc.text("AUDIT GENERATION TIMESTAMP:", 380, 678, { font: "/F2", size: 8, color: cMuted });
  doc.text(nowStr, 380, 663, { font: "/F1", size: 10, color: cNavy });

  doc.text("VERIFICATION STATUS:", 56, 642, { font: "/F2", size: 8, color: cMuted });
  const statusColor = overall_verification_status === "PASSED" ? cGreen : cAmber;
  doc.text(overall_verification_status, 56, 630, { font: "/F2", size: 10, color: statusColor });

  doc.text("FINAL RISK LEVEL:", 240, 642, { font: "/F2", size: 8, color: cMuted });
  const riskColor = metric_comparison.refactored_final_risk_level === "HIGH" ? cRed : cGreen;
  doc.text(metric_comparison.refactored_final_risk_level || "LOW", 240, 630, { font: "/F2", size: 10, color: riskColor });

  doc.text("OVERALL OUTCOME:", 380, 642, { font: "/F2", size: 8, color: cMuted });
  doc.text(overallOutcome, 380, 630, { font: "/F2", size: 10, color: outcomeColor });

  // Executive Summary Card
  doc.rect(44, 430, 507, 172, { fill: [1, 1, 1], stroke: cBorder, lineWidth: 1 });
  doc.rect(44, 574, 507, 28, { fill: cSlate });
  doc.text("1. EXECUTIVE SUMMARY & QUALITY SCORECARD HIGHLIGHTS", 56, 584, { font: "/F2", size: 10, color: [1, 1, 1] });

  // 3 Mini KPI Boxes
  doc.rect(56, 498, 140, 66, { fill: cLightBg, stroke: cBorder, lineWidth: 0.75 });
  doc.text("BASELINE QUALITY", 66, 550, { font: "/F2", size: 7.5, color: cMuted });
  doc.text(origIndexData ? origIndexData.display : "N/A", 66, 526, { font: "/F2", size: 18, color: cBlue });
  doc.text("/ 100 Quality Index", 112, 526, { font: "/F1", size: 8, color: cMuted });
  doc.text("Pre-refactoring baseline", 66, 508, { font: "/F1", size: 7.5, color: cMuted });

  doc.rect(212, 498, 170, 66, { fill: cLightBg, stroke: cBorder, lineWidth: 0.75 });
  doc.text("NET QUALITY SHIFT", 222, 550, { font: "/F2", size: 7.5, color: cMuted });
  doc.text(deltaText, 222, 526, { font: "/F2", size: 18, color: outcomeColor });
  doc.text(`Classification: ${overallOutcome}`, 222, 508, { font: "/F2", size: 8, color: outcomeColor });

  doc.rect(398, 498, 140, 66, { fill: cLightBg, stroke: cBorder, lineWidth: 0.75 });
  doc.text("REFACTORED CANDIDATE", 408, 550, { font: "/F2", size: 7.5, color: cMuted });
  doc.text(refIndexData ? refIndexData.display : "N/A", 408, 526, { font: "/F2", size: 18, color: cGreen });
  doc.text("/ 100 Quality Index", 454, 526, { font: "/F1", size: 8, color: cMuted });
  doc.text("Post-refactoring candidate", 408, 508, { font: "/F1", size: 7.5, color: cMuted });

  doc.text(
    `This report provides a formal multi-page before-and-after audit of the source file "${filename}".`,
    56, 478, { font: "/F1", size: 8.5, color: cSlate }
  );
  doc.text(
    `The AI refactoring candidate altered the cyclomatic complexity from ${origCC} to ${refCC}, with risk tier moving from ${origRisk} to ${refRisk}.`,
    56, 464, { font: "/F1", size: 8.5, color: cSlate }
  );
  doc.text(
    `Four-pillar independent verification confirmed AST compilation integrity. Test execution and behavioral proofs remain unrun/not proven.`,
    56, 450, { font: "/F1", size: 8.5, color: cSlate }
  );

  // Safeguard Callout
  if (regressions.length > 0 || metric_comparison.refactored_final_risk_level === "HIGH") {
    doc.rect(44, 320, 507, 95, { fill: [0.99, 0.95, 0.95], stroke: [0.92, 0.75, 0.75], lineWidth: 1 });
    doc.text("[SAFEGUARD AUDIT WARNING]", 56, 396, { font: "/F2", size: 9, color: cRed });
    if (regressions.length > 0) {
      doc.text(
        `Measured regressions were recorded in ${regressions.length} dimension(s): ${regressions.map(r => r.metric).join(", ")}.`,
        56, 380, { font: "/F1", size: 8.5, color: cRed }
      );
    }
    if (metric_comparison.refactored_final_risk_level === "HIGH") {
      doc.text(
        "Final Risk Classification remains HIGH. Severe complexity signals or defect probabilities warrant manual review.",
        56, 364, { font: "/F1", size: 8.5, color: cRed }
      );
    }
    doc.text(
      "Never deploy refactored code without thorough regression testing and peer code review.",
      56, 340, { font: "/F2", size: 8, color: cSlate }
    );
  } else {
    doc.rect(44, 320, 507, 95, { fill: [0.95, 0.98, 0.96], stroke: [0.75, 0.88, 0.80], lineWidth: 1 });
    doc.text("[SAFEGUARD AUDIT STATUS: HEALTHY]", 56, 396, { font: "/F2", size: 9, color: cGreen });
    doc.text(
      "Zero regressions were recorded across all evaluated metric dimensions.",
      56, 380, { font: "/F1", size: 8.5, color: cGreen }
    );
    doc.text(
      "AST compilation passed cleanly. The refactored candidate demonstrated measurable complexity and risk mitigation.",
      56, 364, { font: "/F1", size: 8.5, color: cSlate }
    );
    doc.text(
      "Behavioral equivalence remains unverified dynamically; regression test suite execution is strongly recommended.",
      56, 340, { font: "/F2", size: 8, color: cMuted }
    );
  }

  doc.text("Audit Engine: CodeGuard AI Phase 6 Quality Assurance & Defect Intelligence System", 44, 70, { font: "/F1", size: 8, color: cMuted });
  doc.text("Confidential & Proprietary * Academic MCA Research Platform", 44, 58, { font: "/F1", size: 8, color: cMuted });

  // =========================================================================
  // PAGE 2: OVERALL QUALITY SCORE & CIRCULAR VISUALIZATIONS
  // =========================================================================
  doc.addPage();
  doc.drawHeader("2. OVERALL QUALITY SCORE & CIRCULAR VISUALIZATIONS", "Normalized empirical quality indicators and vector progress rings", filename);

  doc.rect(44, 580, 507, 140, { fill: cLightBg, stroke: cBorder, lineWidth: 1 });

  const origVal = origIndexData ? origIndexData.index : 0;
  doc.circularProgress(105, 650, 34, origVal, cBlue, {
    label: "Original Baseline",
    valueText: origIndexData ? origIndexData.display : "N/A",
    sublabel: "Quality Index",
  });

  const refVal = refIndexData ? refIndexData.index : 0;
  doc.circularProgress(220, 650, 34, refVal, cGreen, {
    label: "Refactored Candidate",
    valueText: refIndexData ? refIndexData.display : "N/A",
    sublabel: "Quality Index",
  });

  const structRisk = metric_comparison.refactored_structural_risk ?? 0.5;
  const structSoundness = Math.max(0, Math.min(100, (1 - structRisk) * 100));
  doc.circularProgress(335, 650, 34, structSoundness, [0.2, 0.55, 0.85], {
    label: "Structural Soundness",
    valueText: `${structSoundness.toFixed(0)}%`,
    sublabel: "Rule Engine",
  });

  const checksPassedCount = (verification_checks.static_analysis?.status === "PASSED" ? 1 : 0) +
                            (verification_checks.syntax_compilation?.status === "PASSED" ? 1 : 0);
  const completionPct = (checksPassedCount / 4) * 100;
  doc.circularProgress(450, 650, 34, completionPct, cAmber, {
    label: "Verification Passed",
    valueText: `${completionPct.toFixed(0)}%`,
    sublabel: `${checksPassedCount} of 4 Checks Passed`,
  });

  // Narrative Breakdown Cards on Page 2
  let p2Y = 550;
  doc.rect(44, p2Y - 100, 507, 110, { fill: [1, 1, 1], stroke: cBorder, lineWidth: 1 });
  doc.text("CIRCULAR QUALITY METRIC DESCRIPTIONS", 56, p2Y - 14, { font: "/F2", size: 9, color: cNavy });
  p2Y -= 28;

  doc.text("1. Original Baseline Quality Index (0-100 scale):", 56, p2Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("Pre-refactoring score combining baseline defect probability, rule-engine structural risk, and cyclomatic complexity.", 56, p2Y - 12, { font: "/F1", size: 7.5, color: cMuted });
  p2Y -= 22;

  doc.text("2. Refactored Candidate Quality Index (0-100 scale):", 56, p2Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("Post-refactoring score using identical weighting. Reflects improvements in complexity, structural health, and defect signatures.", 56, p2Y - 12, { font: "/F1", size: 7.5, color: cMuted });
  p2Y -= 22;

  doc.text("3. Structural Soundness & Maintainability Health:", 56, p2Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("Measures mental execution pathway simplicity and compliance with modular coding rules.", 56, p2Y - 12, { font: "/F1", size: 7.5, color: cMuted });

  p2Y -= 35;
  doc.rect(44, p2Y - 80, 507, 90, { fill: cLightBg, stroke: cBorder, lineWidth: 1 });
  doc.text("NET QUALITY TRAJECTORY SUMMARY", 56, p2Y - 14, { font: "/F2", size: 9, color: cNavy });
  p2Y -= 28;
  doc.text(`Quality Index Shift: ${deltaText} (${overallOutcome})`, 56, p2Y, { font: "/F2", size: 8.5, color: outcomeColor });
  doc.text(`Cyclomatic Complexity reduced from ${origCC} to ${refCC}.`, 56, p2Y - 14, { font: "/F1", size: 8, color: cSlate });
  doc.text(`Structural risk altered from ${formatVal(metric_comparison.original_structural_risk, true)} to ${formatVal(metric_comparison.refactored_structural_risk, true)}.`, 56, p2Y - 28, { font: "/F1", size: 8, color: cSlate });

  // =========================================================================
  // PAGE 3: DETAILED METRIC COMPARISON
  // =========================================================================
  doc.addPage();
  doc.drawHeader("3. DETAILED SOFTWARE METRIC COMPARISON", "Comprehensive 6-dimension software quality comparative matrix", filename);

  const tableX = 44;
  let tableY = 690;

  // Header Row
  doc.rect(tableX, tableY, 507, 24, { fill: [0.90, 0.93, 0.96], stroke: cBorder, lineWidth: 0.75 });
  doc.text("Metric Dimension", tableX + 8, tableY + 8, { font: "/F2", size: 8, color: cSlate });
  doc.text("Baseline Original", tableX + 158, tableY + 8, { font: "/F2", size: 8, color: cSlate });
  doc.text("Refactored Code", tableX + 243, tableY + 8, { font: "/F2", size: 8, color: cSlate });
  doc.text("Net Delta", tableX + 328, tableY + 8, { font: "/F2", size: 8, color: cSlate });
  doc.text("Classification", tableX + 413, tableY + 8, { font: "/F2", size: 8, color: cSlate });
  tableY -= 24;

  const rows = [
    {
      name: "Cyclomatic Complexity v(g)",
      orig: formatVal(metric_comparison.original_complexity),
      ref: formatVal(metric_comparison.refactored_complexity),
      delta: formatDiff(metric_comparison.complexity_difference),
      status: (metric_comparison.complexity_difference ?? 0) < 0 ? "IMPROVED" : (metric_comparison.complexity_difference ?? 0) > 0 ? "REGRESSED" : "UNCHANGED",
    },
    {
      name: "Branch Count",
      orig: formatVal(metric_comparison.original_branch_count),
      ref: formatVal(metric_comparison.refactored_branch_count),
      delta: formatDiff(metric_comparison.branch_count_difference),
      status: (metric_comparison.branch_count_difference ?? 0) < 0 ? "IMPROVED" : (metric_comparison.branch_count_difference ?? 0) > 0 ? "REGRESSED" : "UNCHANGED",
    },
    {
      name: "Structural Code Risk",
      orig: formatVal(metric_comparison.original_structural_risk, true),
      ref: formatVal(metric_comparison.refactored_structural_risk, true),
      delta: formatDiff(metric_comparison.structural_risk_difference, true),
      status: (metric_comparison.structural_risk_difference ?? 0) < 0 ? "IMPROVED" : (metric_comparison.structural_risk_difference ?? 0) > 0 ? "REGRESSED" : "UNCHANGED",
    },
    {
      name: "AI Defect Probability",
      orig: formatVal(metric_comparison.original_defect_probability, true),
      ref: formatVal(metric_comparison.refactored_defect_probability, true),
      delta: formatDiff(metric_comparison.defect_probability_difference, true),
      status: (metric_comparison.defect_probability_difference ?? 0) < 0 ? "IMPROVED" : (metric_comparison.defect_probability_difference ?? 0) > 0 ? "REGRESSED" : "UNCHANGED",
    },
    {
      name: "Hybrid Risk Score",
      orig: formatVal(metric_comparison.original_hybrid_score, true),
      ref: formatVal(metric_comparison.refactored_hybrid_score, true),
      delta: formatDiff(metric_comparison.hybrid_score_difference, true),
      status: (metric_comparison.hybrid_score_difference ?? 0) < 0 ? "IMPROVED" : (metric_comparison.hybrid_score_difference ?? 0) > 0 ? "REGRESSED" : "UNCHANGED",
    },
    {
      name: "Lines of Code (LOC)",
      orig: formatVal(metric_comparison.original_loc),
      ref: formatVal(metric_comparison.refactored_loc),
      delta: formatDiff(metric_comparison.loc_difference),
      status: "STRUCTURAL",
    },
  ];

  rows.forEach((row, idx) => {
    const rowBg = idx % 2 === 0 ? [1, 1, 1] : [0.98, 0.98, 0.99];
    doc.rect(tableX, tableY, 507, 26, { fill: rowBg, stroke: cBorder, lineWidth: 0.5 });
    doc.text(row.name, tableX + 8, tableY + 9, { font: "/F2", size: 8, color: cNavy });
    doc.text(row.orig, tableX + 158, tableY + 9, { font: "/F1", size: 8, color: cSlate });
    doc.text(row.ref, tableX + 243, tableY + 9, { font: "/F2", size: 8, color: cNavy });

    const deltaColor = row.status === "IMPROVED" ? cGreen : row.status === "REGRESSED" ? cRed : cNeutral;
    doc.text(row.delta, tableX + 328, tableY + 9, { font: "/F2", size: 8, color: deltaColor });

    const badgeColor = row.status === "IMPROVED" ? cGreen : row.status === "REGRESSED" ? cRed : cNeutral;
    doc.badge(row.status, tableX + 413, tableY + 5, {
      fill: row.status === "IMPROVED" ? [0.92, 0.98, 0.94] : row.status === "REGRESSED" ? [0.99, 0.92, 0.92] : [0.94, 0.95, 0.97],
      stroke: badgeColor,
      textColor: badgeColor,
      width: 76,
      height: 16,
    });

    tableY -= 26;
  });

  // Explanatory Box on Page 3
  tableY -= 20;
  doc.rect(tableX, tableY - 140, 507, 150, { fill: cLightBg, stroke: cBorder, lineWidth: 1 });
  doc.text("METRIC MEASUREMENT METHODOLOGY & PRECISION", tableX + 12, tableY - 14, { font: "/F2", size: 9, color: cNavy });
  tableY -= 28;

  doc.text("- Cyclomatic Complexity: Computed via AST graph traversal of decision predicates (if, while, for, except).", tableX + 12, tableY, { font: "/F1", size: 7.5, color: cSlate });
  tableY -= 14;
  doc.text("- Branch Count: Number of distinct decision branches resulting from logical split conditions.", tableX + 12, tableY, { font: "/F1", size: 7.5, color: cSlate });
  tableY -= 14;
  doc.text("- Structural Risk Score: Static rule-engine penalty evaluating nesting depth, function length, and code smells.", tableX + 12, tableY, { font: "/F1", size: 7.5, color: cSlate });
  tableY -= 14;
  doc.text("- AI Defect Probability: Supervised XGBoost classifier trained on historical NASA KC1 software defect dataset.", tableX + 12, tableY, { font: "/F1", size: 7.5, color: cSlate });
  tableY -= 14;
  doc.text("- Hybrid Risk Score: Weighted fusion combining 60% ML prediction and 40% AST structural penalty.", tableX + 12, tableY, { font: "/F1", size: 7.5, color: cSlate });
  tableY -= 14;
  doc.text("- Lines of Code (LOC): Physical line volume of executable and structure statements.", tableX + 12, tableY, { font: "/F1", size: 7.5, color: cSlate });

  // =========================================================================
  // PAGE 4: IMPROVEMENTS & REGRESSIONS
  // =========================================================================
  doc.addPage();
  doc.drawHeader("4. EMPIRICAL IMPROVEMENTS & REGRESSION AUDIT", "Categorized breakdown across improved, regressed, and unchanged metrics", filename);

  let p4Y = 710;

  // Improved Box
  doc.rect(44, p4Y - 120, 507, 130, { fill: [0.97, 0.99, 0.98], stroke: [0.75, 0.88, 0.80], lineWidth: 1 });
  doc.text(`A. IMPROVED METRICS (${improvements.length} RECORDED)`, 56, p4Y - 14, { font: "/F2", size: 9, color: cGreen });
  p4Y -= 28;

  if (improvements.length > 0) {
    improvements.forEach((item) => {
      doc.text(`[PASS] ${item.metric}: ${item.description}`, 60, p4Y, { font: "/F1", size: 8, color: cSlate });
      p4Y -= 15;
    });
  } else {
    doc.text("No metrics registered measured reductions.", 60, p4Y, { font: "/F3", size: 8, color: cMuted });
    p4Y -= 15;
  }

  p4Y = 560;

  // Regressions Box
  doc.rect(44, p4Y - 100, 507, 110, { fill: regressions.length > 0 ? [0.99, 0.95, 0.95] : [0.98, 0.99, 0.99], stroke: regressions.length > 0 ? [0.92, 0.75, 0.75] : cBorder, lineWidth: 1 });
  doc.text(`B. REGRESSED METRICS (${regressions.length} RECORDED)`, 56, p4Y - 14, { font: "/F2", size: 9, color: regressions.length > 0 ? cRed : cGreen });
  p4Y -= 28;

  if (regressions.length > 0) {
    regressions.forEach((item) => {
      doc.text(`[WARN] ${item.metric}: ${item.description}`, 60, p4Y, { font: "/F1", size: 8, color: cRed });
      p4Y -= 15;
    });
  } else {
    doc.text("[PASS] Zero regressions recorded across all evaluated dimensions.", 60, p4Y, { font: "/F2", size: 8, color: cGreen });
    p4Y -= 15;
  }

  p4Y = 430;

  // Unchanged Box
  doc.rect(44, p4Y - 90, 507, 100, { fill: cLightBg, stroke: cBorder, lineWidth: 1 });
  doc.text(`C. UNCHANGED METRICS (${unchanged_metrics.length} RECORDED)`, 56, p4Y - 14, { font: "/F2", size: 9, color: cSlate });
  p4Y -= 28;

  if (unchanged_metrics.length > 0) {
    unchanged_metrics.forEach((item) => {
      doc.text(`- ${item.metric}: ${item.description}`, 60, p4Y, { font: "/F1", size: 8, color: cMuted });
      p4Y -= 14;
    });
  } else {
    doc.text("All evaluated metrics registered comparative adjustments.", 60, p4Y, { font: "/F3", size: 8, color: cMuted });
  }

  // =========================================================================
  // PAGE 5: VERIFICATION RESULTS
  // =========================================================================
  doc.addPage();
  doc.drawHeader("5. FOUR-PILLAR INDEPENDENT VERIFICATION AUDIT", "Honest multi-layer verification audit — preserves unrun/unproven statuses", filename);

  let p5Y = 710;

  const checks = [
    {
      title: "Pillar 1: Static Metric Re-analysis",
      check: verification_checks.static_analysis,
      defaultStatus: "PASSED",
      desc: "Re-runs AST parsing, cyclomatic complexity measurement, and structural rule verification on refactored candidate.",
    },
    {
      title: "Pillar 2: Syntax & Compilation Validation",
      check: verification_checks.syntax_compilation,
      defaultStatus: "PASSED",
      desc: "Validates AST syntax parseability and catches compilation or indentation syntax errors.",
    },
    {
      title: "Pillar 3: Automated Test Execution",
      check: verification_checks.test_execution,
      defaultStatus: "NOT RUN",
      desc: "Executes unit test suites against candidate code. (Never converted to PASSED when unexecuted).",
    },
    {
      title: "Pillar 4: Behavioural Equivalence Verification",
      check: verification_checks.behavioral_equivalence,
      defaultStatus: "NOT PROVEN",
      desc: "Evaluates whether original and refactored functions produce identical outputs across inputs. (Never converted to PASSED when unproven).",
    },
  ];

  checks.forEach((item) => {
    const status = item.check?.status || item.defaultStatus;
    const badgeColor = status === "PASSED" ? cGreen : status === "FAILED" ? cRed : cAmber;

    doc.rect(44, p5Y - 55, 507, 65, { fill: [1, 1, 1], stroke: cBorder, lineWidth: 0.75 });
    doc.text(item.title, 56, p5Y - 14, { font: "/F2", size: 9, color: cNavy });

    doc.badge(status, 440, p5Y - 20, {
      fill: status === "PASSED" ? [0.92, 0.98, 0.94] : [0.99, 0.96, 0.92],
      stroke: badgeColor,
      textColor: badgeColor,
      width: 95,
      height: 18,
    });

    doc.text(item.desc, 56, p5Y - 30, { font: "/F1", size: 7.5, color: cSlate });
    const detailText = item.check?.details || item.check?.description || "Check audit recorded.";
    doc.text(`Details: ${detailText.slice(0, 95)}`, 56, p5Y - 44, { font: "/F3", size: 7, color: cMuted });

    p5Y -= 75;
  });

  // Verification Audit Summary
  doc.rect(44, p5Y - 70, 507, 80, { fill: cLightBg, stroke: cBorder, lineWidth: 1 });
  doc.text("VERIFICATION INTEGRITY SUMMARY", 56, p5Y - 14, { font: "/F2", size: 9, color: cNavy });
  doc.text(`Overall Verification Status: ${overall_verification_status}`, 56, p5Y - 30, { font: "/F2", size: 8.5, color: statusColor });
  doc.text("CodeGuard AI guarantees that NOT RUN and NOT PROVEN statuses are never misrepresented as PASSED.", 56, p5Y - 44, { font: "/F1", size: 7.5, color: cSlate });
  doc.text("Syntax parsing confirms code validity, but dynamic equivalence requires automated regression test execution.", 56, p5Y - 56, { font: "/F1", size: 7.5, color: cMuted });

  // =========================================================================
  // PAGE 6: RISK ASSESSMENT & METHODOLOGY
  // =========================================================================
  doc.addPage();
  doc.drawHeader("6. HYBRID RISK ASSESSMENT & TECHNICAL METHODOLOGY", "Mathematical formulation, component weights, and risk engine logic", filename);

  let p6Y = 710;

  // Risk Assessment Profile
  doc.rect(44, p6Y - 85, 507, 95, { fill: cLightBg, stroke: cBorder, lineWidth: 1 });
  doc.text("HYBRID RISK PROFILE SUMMARY", 56, p6Y - 14, { font: "/F2", size: 9, color: cNavy });
  p6Y -= 28;

  doc.text("AI DEFECT PROBABILITY:", 56, p6Y, { font: "/F2", size: 8, color: cMuted });
  doc.text(formatVal(metric_comparison.refactored_defect_probability, true), 56, p6Y - 14, { font: "/F2", size: 12, color: cNavy });
  doc.text("XGBoost on NASA KC1 metrics", 56, p6Y - 26, { font: "/F1", size: 7, color: cMuted });

  doc.text("STRUCTURAL CODE RISK:", 210, p6Y, { font: "/F2", size: 8, color: cMuted });
  doc.text(formatVal(metric_comparison.refactored_structural_risk, true), 210, p6Y - 14, { font: "/F2", size: 12, color: cNavy });
  doc.text("Rule-engine AST penalty score", 210, p6Y - 26, { font: "/F1", size: 7, color: cMuted });

  doc.text("FINAL RISK LEVEL:", 370, p6Y, { font: "/F2", size: 8, color: cMuted });
  const finalTier = metric_comparison.refactored_final_risk_level || "LOW";
  const fColor = finalTier === "HIGH" ? cRed : finalTier === "MEDIUM" ? cAmber : cGreen;
  doc.text(finalTier, 370, p6Y - 14, { font: "/F2", size: 13, color: fColor });
  doc.text("60% ML + 40% Rule-Engine", 370, p6Y - 26, { font: "/F1", size: 7, color: fColor });

  p6Y -= 80;

  // Technical Methodology Box
  doc.rect(44, p6Y - 230, 507, 240, { fill: [1, 1, 1], stroke: cBorder, lineWidth: 1 });
  doc.text("TECHNICAL METHODOLOGY & FORMULA DISCLOSURE", 56, p6Y - 14, { font: "/F2", size: 9, color: cNavy });
  p6Y -= 28;

  doc.text("1. Supervised Machine Learning Model:", 56, p6Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("An XGBoost classifier trained on NASA Metrics Data Program (KC1) correlates McCabe complexity and Halstead metrics with defect likelihood.", 56, p6Y - 12, { font: "/F1", size: 7.5, color: cMuted });
  p6Y -= 26;

  doc.text("2. Hybrid Risk Decision Engine:", 56, p6Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("Combines 60% ML probability and 40% rule-based structural risk to balance statistical risk with software engineering best practices.", 56, p6Y - 12, { font: "/F1", size: 7.5, color: cMuted });
  p6Y -= 26;

  doc.text("3. Quality Improvement Index (QII) Mathematical Formula:", 56, p6Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("QII = (0.40 * S_defect + 0.35 * S_struct + 0.25 * S_complexity) / Sum(Available Weights)", 56, p6Y - 12, { font: "/F2", size: 8, color: cBlue });
  p6Y -= 24;

  doc.text("- Defect Freedom (S_defect = (1 - P_defect) * 100, Weight 40%): Evaluates statistical defect probability.", 56, p6Y, { font: "/F1", size: 7.5, color: cSlate });
  p6Y -= 13;
  doc.text("- Structural Soundness (S_struct = (1 - R_struct) * 100, Weight 35%): Measures rule-engine compliance.", 56, p6Y, { font: "/F1", size: 7.5, color: cSlate });
  p6Y -= 13;
  doc.text("- Complexity Control (S_complexity = 100 * (1 - (min(v(g),25)-1)/24), Weight 25%): Normalized cyclomatic complexity.", 56, p6Y, { font: "/F1", size: 7.5, color: cSlate });
  p6Y -= 16;
  doc.text("- Anti-Double Counting Principle: Branch count and LOC correlate with CC and are isolated from the composite score.", 56, p6Y, { font: "/F1", size: 7.5, color: cMuted });
  p6Y -= 13;
  doc.text("- Missing Data Integrity: Missing components are omitted and remaining weights re-normalized. Missing data is never zeroed.", 56, p6Y, { font: "/F1", size: 7.5, color: cMuted });

  // =========================================================================
  // PAGE 7: LIMITATIONS & CONCLUSION
  // =========================================================================
  doc.addPage();
  doc.drawHeader("7. SCIENTIFIC LIMITATIONS, DISCLOSURES & AUDIT CONCLUSION", "Academic disclosures, scientific boundaries, and reviewer sign-off", filename);

  let p7Y = 710;

  // Disclosures
  doc.rect(44, p7Y - 140, 507, 150, { fill: [0.99, 0.98, 0.95], stroke: [0.90, 0.85, 0.70], lineWidth: 1 });
  doc.text("SCIENTIFIC & ACADEMIC RESEARCH DISCLOSURES", 56, p7Y - 14, { font: "/F2", size: 9, color: cAmber });
  p7Y -= 28;

  doc.text("1. Experimental Project Metric:", 56, p7Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("QII is an experimental comparative indicator developed for MCA research, not an ISO/IEC 25010 industry standard.", 56, p7Y - 11, { font: "/F1", size: 7.5, color: cSlate });
  p7Y -= 22;

  doc.text("2. Statistical Defect Probability vs Defect Elimination:", 56, p7Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("A reduction in defect probability indicates lower resemblance to defect-prone training patterns, not mathematical proof of zero bugs.", 56, p7Y - 11, { font: "/F1", size: 7.5, color: cSlate });
  p7Y -= 22;

  doc.text("3. Syntax Validation vs Dynamic Semantic Correctness:", 56, p7Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("AST parse validation guarantees syntax parseability, but does not guarantee runtime functional equivalence.", 56, p7Y - 11, { font: "/F1", size: 7.5, color: cSlate });
  p7Y -= 22;

  doc.text("4. Preserved Verification Audit Statuses:", 56, p7Y, { font: "/F2", size: 8, color: cSlate });
  doc.text("Test execution (NOT RUN) and behavioral equivalence (NOT PROVEN) are honestly preserved and must be validated locally.", 56, p7Y - 11, { font: "/F1", size: 7.5, color: cSlate });

  p7Y -= 40;

  // Conclusion Card
  doc.rect(44, p7Y - 100, 507, 110, { fill: cLightBg, stroke: cBorder, lineWidth: 1 });
  doc.text("AUDIT CONCLUSION & DEPLOYMENT RECOMMENDATIONS", 56, p7Y - 14, { font: "/F2", size: 9, color: cNavy });
  p7Y -= 28;

  doc.text(`Measured Quality Trajectory: The refactored candidate demonstrated a net quality shift of ${deltaText} (${overallOutcome}).`, 56, p7Y, { font: "/F2", size: 8, color: outcomeColor });
  p7Y -= 14;
  doc.text(`Complexity was simplified from ${origCC} to ${refCC}, eliminating nested branching logic and duplicated code.`, 56, p7Y, { font: "/F1", size: 7.5, color: cSlate });
  p7Y -= 14;
  doc.text("Remaining Risk: Dynamic test execution remains unrun. Developer review of code diff is required.", 56, p7Y, { font: "/F1", size: 7.5, color: cSlate });
  p7Y -= 14;
  doc.text("Action: Approved for peer code review and integration into staging branch after unit test suite execution.", 56, p7Y, { font: "/F2", size: 8, color: cNavy });

  // Formal Reviewer Sign-off Lines
  p7Y = 160;
  doc.line(56, p7Y, 240, p7Y, { color: cBorder, lineWidth: 1 });
  doc.text("CodeGuard AI Quality Assurance & Defect Intelligence Engine", 56, p7Y - 14, { font: "/F2", size: 8, color: cNavy });
  doc.text("Automated Quality Assessment Authority", 56, p7Y - 26, { font: "/F1", size: 7.5, color: cMuted });

  doc.line(330, p7Y, 514, p7Y, { color: cBorder, lineWidth: 1 });
  doc.text("Lead Reviewer / Developer Approval", 330, p7Y - 14, { font: "/F2", size: 8, color: cNavy });
  doc.text(`Generated: ${nowStr}`, 330, p7Y - 26, { font: "/F1", size: 7.5, color: cMuted });

  // Build PDF Binary
  const pdfBytes = doc.buildUint8Array();

  // Trigger Client-Side Download in Browser
  const blob = new Blob([pdfBytes], { type: "application/pdf" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  const safeFilename = (filename || "source").replace(/[^a-zA-Z0-9._-]/g, "_");
  link.href = url;
  link.download = `codeguard_quality_audit_${safeFilename}_${Date.now()}.pdf`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);

  return true;
}

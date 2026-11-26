import React, { createContext, useContext, useState, useEffect, useRef } from "react";

const AppContext = createContext(null);

export const languageExtensionMap = {
  Python: {
    extensions: [".py"],
    description: "a Python file (.py)",
  },
  Java: {
    extensions: [".java"],
    description: "a Java file (.java)",
  },
  C: {
    extensions: [".c"],
    description: "a C file (.c)",
  },
  "C++": {
    extensions: [".cpp", ".cc", ".cxx"],
    description: "a C++ file (.cpp, .cc, or .cxx)",
  },
  JavaScript: {
    extensions: [".js", ".jsx", ".mjs", ".cjs"],
    description: "a JavaScript file (.js, .jsx, .mjs, .cjs)",
  },
  HTML: {
    extensions: [".html", ".htm"],
    description: "an HTML file (.html, .htm)",
  },
  CSS: {
    extensions: [".css"],
    description: "a CSS file (.css)",
  },
};

export const allowedExtensions = [
  ".py",
  ".java",
  ".c",
  ".cpp",
  ".cc",
  ".cxx",
  ".js",
  ".jsx",
  ".mjs",
  ".cjs",
  ".html",
  ".htm",
  ".css",
];

export function AppProvider({ children }) {
  // Theme state
  const [theme, setTheme] = useState(() => {
    try {
      const savedTheme = localStorage.getItem("codeguard_theme");
      if (savedTheme === "light" || savedTheme === "dark") {
        return savedTheme;
      }
    } catch {
      // LocalStorage fallback
    }
    return "dark"; // Default is Dark mode
  });

  useEffect(() => {
    try {
      localStorage.setItem("codeguard_theme", theme);
    } catch {
      // Ignore storage errors
    }
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  };

  // Active File & Language State
  const [language, setLanguage] = useState("Python");
  const [file, setFile] = useState(null);
  const [fileName, setFileName] = useState("");
  const [fileSize, setFileSize] = useState(0);
  const [sourceCode, setSourceCode] = useState("");

  // Analysis State
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [analysisError, setAnalysisError] = useState(null);
  const [analysisData, setAnalysisData] = useState(null);
  const [analysisSuccess, setAnalysisSuccess] = useState(false);

  // Refactoring State
  const [refactorData, setRefactorData] = useState(null);
  const [acceptedRefactoredCode, setAcceptedRefactoredCode] = useState(null);

  // Verification State (Phase 5 & 6)
  const [verificationData, setVerificationData] = useState(null);
  const [verificationLoading, setVerificationLoading] = useState(false);
  const [verificationError, setVerificationError] = useState(null);

  // Phase 7: Project & History Tracking State
  const [selectedProjectId, setSelectedProjectId] = useState("default-project");
  const [lastRefactoringId, setLastRefactoringId] = useState(null);

  const fileInputRef = useRef(null);

  // File Handling
  const handleFile = (selectedFile) => {
    if (!selectedFile) return;

    const lastDotIndex = selectedFile.name.lastIndexOf(".");
    if (lastDotIndex === -1) {
      setFile(null);
      setFileName("");
      setAnalysisError("Please upload a supported source-code file with a valid extension.");
      setAnalysisSuccess(false);
      return false;
    }

    const extension = selectedFile.name.substring(lastDotIndex).toLowerCase();
    const currentLangConfig = languageExtensionMap[language];

    if (!currentLangConfig || !currentLangConfig.extensions.includes(extension)) {
      setFile(null);
      setFileName("");
      const expectedDesc = currentLangConfig
        ? currentLangConfig.description
        : "a supported source file";
      setAnalysisError(`❌ Invalid file for selected language.\nPlease select ${expectedDesc}.`);
      setAnalysisSuccess(false);
      return false;
    }

    setFile(selectedFile);
    setFileName(selectedFile.name);
    setFileSize(selectedFile.size);
    setAnalysisError(null);
    setAnalysisSuccess(false);
    setAcceptedRefactoredCode(null);
    setVerificationData(null);

    // Read source code text
    if (typeof selectedFile.text === "function") {
      selectedFile.text().then((text) => {
        setSourceCode(text);
      }).catch(() => {
        const reader = new FileReader();
        reader.onload = (e) => setSourceCode(e.target?.result || "");
        reader.readAsText(selectedFile);
      });
    } else {
      const reader = new FileReader();
      reader.onload = (e) => setSourceCode(e.target?.result || "");
      reader.readAsText(selectedFile);
    }
    return true;
  };

  const handleLanguageChange = (newLanguage) => {
    setLanguage(newLanguage);
    if (file) {
      const ext = file.name.substring(file.name.lastIndexOf(".")).toLowerCase();
      const targetConfig = languageExtensionMap[newLanguage];
      if (targetConfig && !targetConfig.extensions.includes(ext)) {
        setFile(null);
        setFileName("");
        setSourceCode("");
        setAnalysisError(`❌ Invalid file for selected language.\nPlease select ${targetConfig.description}.`);
        setAnalysisSuccess(false);
      } else {
        setAnalysisError(null);
      }
    } else {
      setAnalysisError(null);
    }
  };

  const handleRemoveFile = (e) => {
    if (e && e.stopPropagation) e.stopPropagation();
    setFile(null);
    setFileName("");
    setFileSize(0);
    setSourceCode("");
    setAcceptedRefactoredCode(null);
    setVerificationData(null);
    setAnalysisError(null);
    setAnalysisSuccess(false);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  // Run Backend Analysis
  const runAnalysis = async () => {
    if (!file && !sourceCode) {
      setAnalysisError("Please select a file to analyze.");
      return false;
    }

    setAnalysisLoading(true);
    setAnalysisError(null);
    setAnalysisSuccess(false);
    setAcceptedRefactoredCode(null);
    setVerificationData(null);

    try {
      const sendRequest = async (url) => {
        let body;
        if (file) {
          const data = new FormData();
          data.append("file", file);
          body = data;
          return fetch(url, { method: "POST", body });
        } else {
          // Fallback if source code was loaded without file object
          const blob = new Blob([sourceCode], { type: "text/plain" });
          const syntheticFile = new File([blob], fileName || "source_file.py");
          const data = new FormData();
          data.append("file", syntheticFile);
          body = data;
          return fetch(url, { method: "POST", body });
        }
      };

      let response;
      try {
        response = await sendRequest("http://127.0.0.1:8000/analyze");
      } catch {
        // Fallback to localhost:8000
        response = await sendRequest("http://localhost:8000/analyze");
      }

      if (!response.ok) {
        let errorMessage = `Analysis request failed with status ${response.status}`;
        try {
          const errorData = await response.json();
          if (errorData?.detail) {
            errorMessage = errorData.detail;
          }
        } catch {
          // fallback
        }
        throw new Error(errorMessage);
      }

      const data = await response.json();

      // Automatically register analysis into analysis_history so it has a valid analysis_id
      try {
        const historyBody = {
          project_id: selectedProjectId || "default-project",
          filename: data.file?.name || fileName || (file ? file.name : "source_file.py"),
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
        const hRes = await fetch("http://127.0.0.1:8000/history/analyses", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(historyBody),
        });
        if (hRes.ok) {
          const hData = await hRes.json();
          if (hData?.analysis_id) {
            data.analysis_id = hData.analysis_id;
            data.project_id = hData.project_id || selectedProjectId || "default-project";
          }
        }
      } catch {
        // Non-blocking analysis history registration
      }

      await new Promise((resolve) => setTimeout(resolve, 400));
      setAnalysisData(data);
      setAnalysisSuccess(true);
      return true;
    } catch (err) {
      if (err.message === "Failed to fetch" || err.name === "TypeError") {
        setAnalysisError("Cannot connect to backend server at http://localhost:8000. Please ensure the backend is running.");
      } else {
        setAnalysisError(err.message || "Failed to analyze source code.");
      }
      setAnalysisSuccess(false);
      return false;
    } finally {
      setAnalysisLoading(false);
    }
  };

  // Ensure active analysis is persisted in analysis_history before recording refactoring
  const ensureAnalysisInHistory = async (targetAnalysis, targetProjectId) => {
    if (!targetAnalysis) return null;
    if (targetAnalysis.analysis_id) return targetAnalysis.analysis_id;

    try {
      const projId = targetProjectId || targetAnalysis.project_id || selectedProjectId || "default-project";
      const body = {
        project_id: projId,
        filename: targetAnalysis.file?.name || fileName || (file ? file.name : "source_file.py"),
        programming_language: targetAnalysis.file?.language || language || "Python",
        file_hash: "",
        loc: targetAnalysis.metrics?.loc ?? 0,
        cyclomatic_complexity: targetAnalysis.metrics?.cyclomatic_complexity ?? 0,
        branch_count: targetAnalysis.metrics?.branch_count ?? 0,
        structural_risk: targetAnalysis.code_quality?.risk_score ?? 0,
        ai_defect_probability: targetAnalysis.ai_analysis?.defect_probability ?? 0,
        hybrid_risk: targetAnalysis.hybrid_analysis?.hybrid_score ?? 0,
        final_risk_level: targetAnalysis.hybrid_analysis?.final_risk_level ?? "UNKNOWN",
        analysis_status: "COMPLETED",
        raw_metrics: targetAnalysis.metrics || {},
        raw_analysis: targetAnalysis,
        model_version: "1.0",
      };
      const res = await fetch("http://127.0.0.1:8000/history/analyses", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (res.ok) {
        const saved = await res.json();
        if (saved?.analysis_id) {
          targetAnalysis.analysis_id = saved.analysis_id;
          targetAnalysis.project_id = saved.project_id || projId;
          setAnalysisData((prev) => (prev ? { ...prev, analysis_id: saved.analysis_id, project_id: saved.project_id || projId } : prev));
          return saved.analysis_id;
        }
      }
    } catch (e) {
      console.warn("Could not register analysis in history:", e);
    }
    return null;
  };

  // Persist refactoring decision (ACCEPTED or REJECTED) to backend SQLite database
  const saveRefactoringRecord = async (decision, payloadData) => {
    const currentAnalysis = analysisData;
    if (!currentAnalysis) {
      throw new Error("No active analysis found. Please run code analysis first.");
    }

    let aid = currentAnalysis.analysis_id;
    if (!aid) {
      aid = await ensureAnalysisInHistory(currentAnalysis, selectedProjectId);
    }
    if (!aid) {
      throw new Error("Could not link analysis to project history.");
    }

    const pid = currentAnalysis.project_id || selectedProjectId || "default-project";
    const payload = {
      analysis_id: aid,
      project_id: pid,
      provider_used: payloadData?.provider_used || refactorData?.provider_used || "groq",
      accepted_or_rejected: decision,
      summary_of_changes: payloadData?.summary_of_changes || refactorData?.summary_of_changes || [],
      verification_status: "NOT RUN",
    };

    let res = await fetch("http://127.0.0.1:8000/history/refactoring", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    // If 404 (e.g. analysis was cleared from SQLite), re-register analysis and retry once
    if (res.status === 404) {
      currentAnalysis.analysis_id = null;
      const freshAid = await ensureAnalysisInHistory(currentAnalysis, pid);
      if (freshAid) {
        payload.analysis_id = freshAid;
        res = await fetch("http://127.0.0.1:8000/history/refactoring", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
      }
    }

    if (!res.ok) {
      let detailMsg = `HTTP ${res.status}`;
      try {
        const errJson = await res.json();
        if (errJson?.detail) {
          detailMsg = typeof errJson.detail === "string" ? errJson.detail : JSON.stringify(errJson.detail);
        }
      } catch {}
      throw new Error(`Failed to persist refactoring decision: ${detailMsg}`);
    }

    const savedRecord = await res.json();
    if (savedRecord?.refactoring_id) {
      setLastRefactoringId(savedRecord.refactoring_id);
    }
    return savedRecord;
  };

  const handleAcceptRefactoring = async (data) => {
    setAcceptedRefactoredCode(data?.refactored_code || null);
    if (data?.refactored_code) {
      setRefactorData((prev) => ({
        ...prev,
        ...data,
      }));
    }
    return await saveRefactoringRecord("ACCEPTED", data);
  };

  const handleRejectRefactoring = async (data) => {
    setAcceptedRefactoredCode(null);
    return await saveRefactoringRecord("REJECTED", data || refactorData);
  };

  const handleUpdateVerificationStatus = async (status) => {
    if (!lastRefactoringId) return;
    try {
      await fetch(`http://127.0.0.1:8000/history/refactoring/${lastRefactoringId}/verification`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ verification_status: status }),
      });
    } catch (e) {
      console.warn("Failed to update verification status:", e);
    }
  };

  // Helper summary calculations
  const getPrioritySummary = () => {
    if (!analysisData) {
      return {
        overallRisk: "LOW",
        primaryConcern: "None",
        recommendedResponse: "Upload and analyze code",
      };
    }

    const complexity = analysisData.metrics?.cyclomatic_complexity ?? 0;
    const branchCount = analysisData.metrics?.branch_count ?? 0;
    const codeQualityRisk = analysisData.code_quality?.risk_score ?? 0;
    const overallRisk = (analysisData.hybrid_analysis?.final_risk_level || "LOW").toUpperCase();

    let primaryConcern = "General Quality";
    if (complexity >= 20) {
      primaryConcern = "Complexity";
    } else if (branchCount >= 15) {
      primaryConcern = "Branching";
    } else if (codeQualityRisk >= 0.70) {
      primaryConcern = "Code Quality";
    } else {
      primaryConcern = "General Quality";
    }

    let recommendedResponse = "Monitor";
    if (primaryConcern === "Complexity" || primaryConcern === "Branching") {
      recommendedResponse = "Refactor + Test";
    } else if (primaryConcern === "Code Quality") {
      recommendedResponse = "Review + Test";
    } else {
      recommendedResponse = "Monitor";
    }

    return {
      overallRisk,
      primaryConcern,
      recommendedResponse,
    };
  };

  const contextValue = {
    // Theme
    theme,
    toggleTheme,

    // File & Code
    language,
    file,
    fileName: fileName || (file ? file.name : (analysisData?.file?.name || "")),
    fileSize,
    sourceCode,
    fileInputRef,
    setFile,
    setSourceCode,
    handleFile,
    handleLanguageChange,
    handleRemoveFile,

    // Analysis
    analysisLoading,
    analysisError,
    setAnalysisError,
    analysisData,
    setAnalysisData,
    analysisSuccess,
    runAnalysis,
    getPrioritySummary,

    // Refactoring
    refactorData,
    setRefactorData,
    acceptedRefactoredCode,
    handleAcceptRefactoring,
    handleRejectRefactoring,
    handleUpdateVerificationStatus,
    saveRefactoringRecord,
    lastRefactoringId,

    // Project & History Context
    selectedProjectId,
    setSelectedProjectId,

    // Verification
    verificationData,
    setVerificationData,
    verificationLoading,
    setVerificationLoading,
    verificationError,
    setVerificationError,
  };

  return <AppContext.Provider value={contextValue}>{children}</AppContext.Provider>;
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error("useApp must be used within an AppProvider");
  }
  return ctx;
}

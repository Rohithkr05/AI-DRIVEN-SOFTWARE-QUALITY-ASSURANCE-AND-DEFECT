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

  const handleAcceptRefactoring = (data) => {
    setAcceptedRefactoredCode(data?.refactored_code || null);
    if (data?.refactored_code) {
      setRefactorData((prev) => ({
        ...prev,
        ...data,
      }));
    }
  };

  const handleRejectRefactoring = () => {
    setAcceptedRefactoredCode(null);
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

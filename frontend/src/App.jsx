import React from "react";
import "./App.css";
import { BrowserRouter, Routes, Route } from "./router/Router";
import { AuthProvider } from "./context/AuthContext";
import { AppProvider } from "./context/AppContext";
import AppLayout from "./layout/AppLayout";

// Phase 1–6 Pages
import DashboardPage from "./pages/DashboardPage";
import AnalyzePage from "./pages/AnalyzePage";
import AnalysisPage from "./pages/AnalysisPage";
import RefactoringPage from "./pages/RefactoringPage";
import QualityScorecardPage from "./pages/QualityScorecardPage";
import AuditReportsPage from "./pages/AuditReportsPage";

// Phase 7 Pages — Historical Analysis & Project Intelligence
import ProjectManagementPage from "./pages/ProjectManagementPage";
import AnalysisHistoryPage from "./pages/AnalysisHistoryPage";
import ProjectIntelligencePage from "./pages/ProjectIntelligencePage";
import RefactoringHistoryPage from "./pages/RefactoringHistoryPage";

// Phase 8 Pages — Intelligent Quality Recommendations & Optimization
import RecommendationsPage from "./pages/RecommendationsPage";

/**
 * CodeGuard AI — Multi-Page Web Application (Phase 8)
 *
 * Phase 1–6 routes:
 * /            Dashboard
 * /analyze     Analyze Source Code
 * /analysis    AI Quality Analysis
 * /refactoring AI Refactoring Studio
 * /scorecard   Quality Scorecard
 * /reports     Audit Reports
 *
 * Phase 7 routes:
 * /projects        Project Management
 * /history         Analysis History
 * /intelligence    Project Intelligence
 * /refactor-history Refactoring History
 *
 * Phase 8 routes:
 * /recommendations Quality Recommendations & Optimization
 */
function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppProvider>
          <AppLayout>
          <Routes>
            {/* Phase 1–6 */}
            <Route path="/" element={<DashboardPage />} />
            <Route path="/analyze" element={<AnalyzePage />} />
            <Route path="/analysis" element={<AnalysisPage />} />
            <Route path="/refactoring" element={<RefactoringPage />} />
            <Route path="/scorecard" element={<QualityScorecardPage />} />
            <Route path="/reports" element={<AuditReportsPage />} />
            {/* Phase 7 */}
            <Route path="/projects" element={<ProjectManagementPage />} />
            <Route path="/history" element={<AnalysisHistoryPage />} />
            <Route path="/intelligence" element={<ProjectIntelligencePage />} />
            <Route path="/refactor-history" element={<RefactoringHistoryPage />} />
            {/* Phase 8 */}
            <Route path="/recommendations" element={<RecommendationsPage />} />
            <Route path="*" element={<DashboardPage />} />
          </Routes>
        </AppLayout>
      </AppProvider>
    </AuthProvider>
  </BrowserRouter>
  );
}

export default App;
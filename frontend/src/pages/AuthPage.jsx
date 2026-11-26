import React, { useState } from "react";
import { useAuth } from "../context/AuthContext";

export default function AuthPage({ onLoginSuccess }) {
  const { login, register, error: authError } = useAuth();

  const [mode, setMode] = useState("login"); // "login" | "register"
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [adminToken, setAdminToken] = useState("");
  const [showAdminToken, setShowAdminToken] = useState(false);
  const [localError, setLocalError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLocalError("");

    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      setLocalError("Please enter your email address.");
      return;
    }

    if (!password) {
      setLocalError("Please enter your password.");
      return;
    }

    if (mode === "register") {
      if (password.length < 8) {
        setLocalError("Password must be at least 8 characters long.");
        return;
      }
      if (!/[A-Za-z]/.test(password)) {
        setLocalError("Password must contain at least one letter.");
        return;
      }
      if (!/[0-9]/.test(password)) {
        setLocalError("Password must contain at least one number.");
        return;
      }
    }

    setIsLoading(true);
    try {
      if (mode === "login") {
        await login(trimmedEmail, password);
      } else {
        await register(trimmedEmail, password, fullName.trim(), adminToken.trim());
      }
      if (onLoginSuccess) {
        onLoginSuccess();
      }
    } catch (err) {
      setLocalError(err.message || "Authentication failed. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const switchMode = (newMode) => {
    setMode(newMode);
    setLocalError("");
  };

  const activeError = localError || authError;

  return (
    <div className="auth-page-wrapper">
      <div className="auth-card-container">
        {/* BRANDING HEADER */}
        <div className="auth-brand-header">
          <div className="auth-logo-badge">
            <svg
              width="36"
              height="36"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#00f3ff"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              <path d="m9 12 2 2 4-4" />
            </svg>
          </div>
          <h1 className="auth-title">CodeGuard AI</h1>
          <p className="auth-subtitle">
            Software Quality Assurance & Defect Intelligence Platform
          </p>
        </div>

        {/* TABS SWITCHER */}
        <div className="auth-tabs" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "login"}
            className={`auth-tab-btn ${mode === "login" ? "active" : ""}`}
            onClick={() => switchMode("login")}
          >
            Sign In
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "register"}
            className={`auth-tab-btn ${mode === "register" ? "active" : ""}`}
            onClick={() => switchMode("register")}
          >
            Create Account
          </button>
        </div>

        {/* ERROR NOTIFICATION */}
        {activeError && (
          <div className="auth-alert error" role="alert">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <span>{activeError}</span>
          </div>
        )}

        {/* FORM */}
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          {mode === "register" && (
            <div className="auth-form-group">
              <label htmlFor="auth-fullname" className="auth-label">
                Full Name <span className="auth-optional">(optional)</span>
              </label>
              <div className="auth-input-wrapper">
                <input
                  id="auth-fullname"
                  type="text"
                  className="auth-input"
                  placeholder="e.g. Dr. Alex Mercer"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  autoComplete="name"
                />
              </div>
            </div>
          )}

          <div className="auth-form-group">
            <label htmlFor="auth-email" className="auth-label">
              Email Address
            </label>
            <div className="auth-input-wrapper">
              <input
                id="auth-email"
                type="email"
                className="auth-input"
                placeholder="developer@enterprise.internal"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
                required
              />
            </div>
          </div>

          <div className="auth-form-group">
            <div className="auth-label-row">
              <label htmlFor="auth-password" className="auth-label">
                Password
              </label>
              {mode === "register" && (
                <span className="auth-password-hint">Min 8 chars, 1 letter, 1 number</span>
              )}
            </div>
            <div className="auth-input-wrapper">
              <input
                id="auth-password"
                type={showPassword ? "text" : "password"}
                className="auth-input"
                placeholder={mode === "login" ? "Enter your password" : "Create a secure password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                required
              />
              <button
                type="button"
                className="auth-show-pwd-btn"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
          </div>

          {mode === "register" && (
            <div className="auth-admin-toggle-section">
              <button
                type="button"
                className="auth-admin-toggle-link"
                onClick={() => setShowAdminToken(!showAdminToken)}
              >
                {showAdminToken ? "− Hide Admin Setup Token" : "+ Have an Admin Setup Token?"}
              </button>
              {showAdminToken && (
                <div className="auth-form-group" style={{ marginTop: "0.5rem" }}>
                  <input
                    type="password"
                    className="auth-input"
                    placeholder="Enter INITIAL_ADMIN_SETUP_TOKEN if configured"
                    value={adminToken}
                    onChange={(e) => setAdminToken(e.target.value)}
                  />
                  <small className="auth-token-help">
                    Note: The first registered account automatically receives the ADMIN role.
                  </small>
                </div>
              )}
            </div>
          )}

          <button
            type="submit"
            className="auth-submit-btn"
            disabled={isLoading}
          >
            {isLoading ? (
              <span className="auth-spinner-row">
                <span className="auth-spinner" />
                {mode === "login" ? "Authenticating..." : "Creating Account..."}
              </span>
            ) : mode === "login" ? (
              "Sign In to CodeGuard"
            ) : (
              "Complete Registration"
            )}
          </button>
        </form>

        {/* SECURITY & TENANT ISOLATION BADGE */}
        <div className="auth-footer-badge">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#00f3ff" strokeWidth="2">
            <rect width="18" height="11" x="3" y="11" rx="2" ry="2" />
            <path d="M7 11V7a5 5 0 0 1 10 0v4" />
          </svg>
          <span>Multi-Tenant Encrypted Isolation • PyJWT & Bcrypt Protected</span>
        </div>
      </div>
    </div>
  );
}

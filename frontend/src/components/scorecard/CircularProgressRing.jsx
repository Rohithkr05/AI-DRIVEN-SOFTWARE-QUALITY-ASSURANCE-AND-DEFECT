import React from "react";

/**
 * Reusable Circular SVG Progress Ring Component
 */
export default function CircularProgressRing({
  value = 0,
  size = 118,
  strokeWidth = 9,
  color = "#10b981",
  trackColor = "var(--ring-track, rgba(255, 255, 255, 0.08))",
  label = "",
  sublabel = "",
  displayValue = null,
  deltaBadge = null,
  deltaType = "positive",
}) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clampedVal = Math.max(0, Math.min(100, Number(value) || 0));
  const strokeDashoffset = circumference - (clampedVal / 100) * circumference;

  return (
    <div className="circular-indicator-card">
      <div className="circular-ring-wrapper" style={{ width: size, height: size }}>
        <svg className="circular-ring-svg" width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
          {/* Background Track */}
          <circle
            className="ring-bg"
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={trackColor}
            strokeWidth={strokeWidth}
            fill="transparent"
          />
          {/* Active Progress Arc */}
          <circle
            className="ring-progress"
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={color}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            fill="transparent"
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
          />
        </svg>

        {/* Center Percentage / Value */}
        <div className="ring-center-content">
          <span className="ring-center-val">
            {displayValue !== null ? displayValue : `${clampedVal.toFixed(1)}%`}
          </span>
          {deltaBadge && (
            <span className={`ring-delta-badge delta-${deltaType}`}>{deltaBadge}</span>
          )}
        </div>
      </div>

      <div className="ring-meta">
        <h5 className="ring-title">{label}</h5>
        {sublabel && <p className="ring-sublabel">{sublabel}</p>}
      </div>
    </div>
  );
}

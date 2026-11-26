import React from "react";
import "./TextShimmerWave.css";

/**
 * 3D Wave + Shimmer character animation (zero-dependency CSS 3D keyframes).
 */
export function TextShimmerWave({
  children,
  className = "",
  duration = 1,
  spread = 1,
  zDistance = 1,
  scaleDistance = 1.1,
  rotateYDistance = 20,
  baseColor,
  gradientColor,
}) {
  const text = typeof children === "string" ? children : String(children || "");
  const chars = text.split("");
  const total = Math.max(chars.length, 1);

  const rootStyle = {
    "--tsw-z": `${zDistance}px`,
    "--tsw-scale": scaleDistance,
    "--tsw-rotate-y": `${rotateYDistance}deg`,
    ...(baseColor ? { "--base-color": baseColor } : {}),
    ...(gradientColor ? { "--base-gradient-color": gradientColor } : {}),
  };

  return (
    <span
      className={`tsw-root ${className}`.trim()}
      style={rootStyle}
      aria-label={text}
    >
      <span className="tsw-inner" aria-hidden="true">
        {chars.map((char, i) => {
          const delay = ((i * duration * (1 / Math.max(spread, 0.1))) / total).toFixed(3);
          return (
            <span
              key={i}
              className="tsw-char"
              style={{
                animationDuration: `${duration}s`,
                animationDelay: `${delay}s`,
              }}
            >
              {char === " " ? "\u00A0" : char}
            </span>
          );
        })}
      </span>
    </span>
  );
}

import React, { useEffect, useState } from "react";
import "./TextRoll.css";

/**
 * 3D RotateX TextRoll component (matching motion-primitives TextRollBasic).
 * Rolls on mount, replays periodically, and replays on hover.
 */
export function TextRoll({
  children,
  className = "",
  charClassName = "",
  duration = 0.5,
  initialDelay = 0.1,
  loopInterval = 5000,
  getEnterDelay = (i) => i * 0.055,
  getExitDelay = (i) => i * 0.055 + 0.18,
}) {
  const text = typeof children === "string" ? children : String(children || "");
  const [rollKey, setRollKey] = useState(0);

  useEffect(() => {
    if (!loopInterval || loopInterval <= 0) return;
    const timer = setInterval(() => {
      setRollKey((k) => k + 1);
    }, loopInterval);
    return () => clearInterval(timer);
  }, [loopInterval]);

  const tokens = text.split(/(\s+)/);
  let charCounter = 0;

  return (
    <span
      className={`tr-root ${className}`.trim()}
      aria-label={text}
      onMouseEnter={() => setRollKey((k) => k + 1)}
    >
      <span key={rollKey} className="tr-inner" aria-hidden="true">
        {tokens.map((token, tIdx) => {
          if (/^\s+$/.test(token)) {
            return (
              <span key={`ws-${tIdx}`} className="tr-space">
                {token}
              </span>
            );
          }

          return (
            <span key={`word-${tIdx}`} className="tr-word">
              {token.split("").map((letter, lIdx) => {
                const idx = charCounter++;
                const enterDelay = `${(initialDelay + getEnterDelay(idx)).toFixed(3)}s`;
                const exitDelay = `${(initialDelay + getExitDelay(idx)).toFixed(3)}s`;

                return (
                  <span key={`c-${lIdx}`} className="tr-char-slot">
                    <span
                      className={`tr-face tr-enter ${charClassName}`.trim()}
                      style={{
                        animationDuration: `${duration}s`,
                        animationDelay: enterDelay,
                      }}
                    >
                      {letter}
                    </span>
                    <span
                      className={`tr-face tr-exit ${charClassName}`.trim()}
                      style={{
                        animationDuration: `${duration}s`,
                        animationDelay: exitDelay,
                      }}
                    >
                      {letter}
                    </span>
                  </span>
                );
              })}
            </span>
          );
        })}
      </span>
    </span>
  );
}

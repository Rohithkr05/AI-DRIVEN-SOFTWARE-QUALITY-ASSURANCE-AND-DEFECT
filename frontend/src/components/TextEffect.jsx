import React from "react";
import "./TextEffect.css";

const defaultStaggerTimes = {
  char: 0.03,
  word: 0.05,
  line: 0.1,
};

/**
 * Lightweight zero-dependency TextEffect with preset animations
 * ('fade-in-blur', 'blur', 'scale', 'fade', 'slide') and speed controls.
 */
export function TextEffect({
  children,
  per = "word",
  as = "p",
  className = "",
  preset = "fade-in-blur",
  delay = 0,
  speedReveal = 1,
  speedSegment = 1,
  trigger = true,
  segmentWrapperClassName = "",
  style,
}) {
  if (!trigger || typeof children !== "string") {
    return null;
  }

  const Tag = as || "p";
  const segments = per === "line" ? children.split("\n") : children.split(/(\s+)/);
  const stagger = defaultStaggerTimes[per] / speedReveal;
  const duration = 0.3 / speedSegment;

  let animatedIndex = 0;

  return (
    <Tag className={`te-root ${className}`.trim()} style={style} aria-label={children}>
      {segments.map((segment, index) => {
        const isWhitespace = per !== "line" && /^\s+$/.test(segment);
        const itemDelay = delay + animatedIndex * stagger;
        if (!isWhitespace) {
          animatedIndex += 1;
        }

        if (per === "char" && !isWhitespace) {
          return (
            <span
              key={`seg-${index}`}
              className={`te-inline-block te-whitespace-pre ${segmentWrapperClassName}`.trim()}
            >
              {segment.split("").map((char, charIdx) => {
                const charDelay = delay + (animatedIndex - 1 + charIdx * 0.25) * stagger;
                return (
                  <span
                    key={`char-${charIdx}`}
                    aria-hidden="true"
                    className={`te-segment te-preset-${preset} te-inline-block te-whitespace-pre`}
                    style={{
                      animationDuration: `${duration}s`,
                      animationDelay: `${charDelay}s`,
                    }}
                  >
                    {char}
                  </span>
                );
              })}
            </span>
          );
        }

        if (isWhitespace) {
          return (
            <span key={`ws-${index}`} aria-hidden="true" className="te-whitespace-pre">
              {segment}
            </span>
          );
        }

        return (
          <span
            key={`seg-${index}`}
            aria-hidden="true"
            className={`te-segment te-preset-${preset} ${
              per === "line" ? "te-block" : "te-inline-block te-whitespace-pre"
            } ${segmentWrapperClassName}`.trim()}
            style={{
              animationDuration: `${duration}s`,
              animationDelay: `${itemDelay}s`,
            }}
          >
            {segment}
          </span>
        );
      })}
    </Tag>
  );
}

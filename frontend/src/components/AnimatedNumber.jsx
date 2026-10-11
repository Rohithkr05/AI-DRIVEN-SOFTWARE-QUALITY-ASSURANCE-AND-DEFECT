import React, { useState, useEffect, useRef } from "react";

export default function AnimatedNumber({ value, decimals = 0, suffix = "" }) {
  if (value === undefined || value === null) {
    return null;
  }
  const numericValue = typeof value === "number" ? value : parseFloat(value);
  const isNumeric = typeof numericValue === "number" && !isNaN(numericValue);

  const [displayValue, setDisplayValue] = useState(isNumeric ? numericValue : value);
  const prevValueRef = useRef(isNumeric ? numericValue : value);
  const frameRef = useRef(null);

  useEffect(() => {
    if (!isNumeric) {
      setDisplayValue(value);
      return;
    }

    const startValue = typeof prevValueRef.current === "number" ? prevValueRef.current : 0;
    const endValue = numericValue;

    if (startValue === endValue && displayValue === endValue) {
      return;
    }

    prevValueRef.current = endValue;

    const prefersReducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (prefersReducedMotion) {
      setDisplayValue(endValue);
      return;
    }

    const duration = 650;
    const startTime = performance.now();

    const animate = (currentTime) => {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const ease = 1 - Math.pow(1 - progress, 3);
      const current = startValue + (endValue - startValue) * ease;

      setDisplayValue(current);

      if (progress < 1) {
        frameRef.current = requestAnimationFrame(animate);
      } else {
        setDisplayValue(endValue);
      }
    };

    frameRef.current = requestAnimationFrame(animate);

    return () => {
      if (frameRef.current) {
        cancelAnimationFrame(frameRef.current);
      }
    };
  }, [numericValue, isNumeric, value]);

  if (!isNumeric) {
    return <>{value}{suffix}</>;
  }

  const formatted = decimals > 0 ? displayValue.toFixed(decimals) : Math.round(displayValue);
  return <>{formatted}{suffix}</>;
}

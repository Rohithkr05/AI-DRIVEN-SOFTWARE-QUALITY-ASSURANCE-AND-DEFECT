import React, { useEffect, useRef, useState } from "react";

/**
 * Smooth AnimatedNumber component (zero-dependency requestAnimationFrame spring/ease).
 * Counts smoothly from 0 (on mount) or previous value to target `value` over `duration` ms.
 */
export function AnimatedNumber({
  value = 0,
  className = "",
  springOptions = { bounce: 0, duration: 2000 },
  decimals = 0,
  suffix = "",
  prefix = "",
  format,
}) {
  const target = Number.isFinite(Number(value)) ? Number(value) : 0;
  const duration = Math.max(Number(springOptions?.duration ?? 2000), 100);

  const [displayValue, setDisplayValue] = useState(0);
  const currentRef = useRef(0);
  const rafRef = useRef(null);

  useEffect(() => {
    const startVal = currentRef.current;
    const endVal = target;
    if (startVal === endVal) {
      setDisplayValue(endVal);
      return;
    }

    let startTime = null;

    const step = (timestamp) => {
      if (startTime === null) startTime = timestamp;
      const elapsed = timestamp - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Smooth critically-damped ease-out (matches bounce: 0 spring feel)
      const eased = 1 - Math.pow(1 - progress, 3);
      const next = startVal + (endVal - startVal) * eased;

      currentRef.current = next;
      setDisplayValue(next);

      if (progress < 1) {
        rafRef.current = requestAnimationFrame(step);
      } else {
        currentRef.current = endVal;
        setDisplayValue(endVal);
      }
    };

    rafRef.current = requestAnimationFrame(step);
    return () => {
      if (rafRef.current !== null) {
        cancelAnimationFrame(rafRef.current);
      }
    };
  }, [target, duration]);

  const formatted = format
    ? format(displayValue)
    : `${prefix}${displayValue.toFixed(decimals)}${suffix}`;

  return (
    <span
      className={className}
      style={{ fontVariantNumeric: "tabular-nums" }}
    >
      {formatted}
    </span>
  );
}

export default AnimatedNumber;

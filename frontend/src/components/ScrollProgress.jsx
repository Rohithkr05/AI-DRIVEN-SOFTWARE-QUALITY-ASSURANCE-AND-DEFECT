import React, { useEffect, useRef, useState } from "react";
import "./ScrollProgress.css";

/**
 * Smooth spring-damped ScrollProgress indicator.
 * Tracks either a scrollable container (via containerRef) or the window viewport.
 */
export function ScrollProgress({
  className = "",
  containerRef = null,
  springOptions = { stiffness: 280, damping: 18, mass: 0.3 },
}) {
  const [progress, setProgress] = useState(0);
  const targetRef = useRef(0);
  const currentRef = useRef(0);
  const velocityRef = useRef(0);
  const rafRef = useRef(null);

  useEffect(() => {
    const getScrollProgress = () => {
      if (containerRef?.current) {
        const el = containerRef.current;
        const max = el.scrollHeight - el.clientHeight;
        return max > 0 ? Math.min(1, Math.max(0, el.scrollTop / max)) : 0;
      }
      const scrollTop = window.scrollY || document.documentElement.scrollTop || 0;
      const docHeight = Math.max(
        document.documentElement.scrollHeight,
        document.body.scrollHeight
      );
      const max = docHeight - window.innerHeight;
      return max > 0 ? Math.min(1, Math.max(0, scrollTop / max)) : 0;
    };

    const { stiffness = 280, damping = 18, mass = 0.3 } = springOptions || {};
    let lastTime = performance.now();

    const tick = (now) => {
      const dt = Math.min(0.05, (now - lastTime) / 1000);
      lastTime = now;

      const force = stiffness * (targetRef.current - currentRef.current);
      const dampingForce = damping * velocityRef.current;
      const accel = (force - dampingForce) / mass;

      velocityRef.current += accel * dt;
      currentRef.current += velocityRef.current * dt;

      if (
        Math.abs(targetRef.current - currentRef.current) < 0.0005 &&
        Math.abs(velocityRef.current) < 0.0005
      ) {
        currentRef.current = targetRef.current;
        velocityRef.current = 0;
        setProgress(currentRef.current);
        rafRef.current = null;
        return;
      }

      setProgress(Math.min(1, Math.max(0, currentRef.current)));
      rafRef.current = requestAnimationFrame(tick);
    };

    const onScroll = () => {
      targetRef.current = getScrollProgress();
      if (!rafRef.current) {
        lastTime = performance.now();
        rafRef.current = requestAnimationFrame(tick);
      }
    };

    targetRef.current = getScrollProgress();
    currentRef.current = targetRef.current;
    setProgress(targetRef.current);

    const target = containerRef?.current || window;
    target.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });

    return () => {
      target.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      if (rafRef.current) {
        cancelAnimationFrame(rafRef.current);
      }
    };
  }, [containerRef, springOptions?.stiffness, springOptions?.damping, springOptions?.mass]);

  return (
    <div
      className={`cg-scroll-progress-bar ${className}`.trim()}
      style={{ transform: `scaleX(${progress})` }}
      aria-hidden="true"
    />
  );
}

import React, { useEffect, useRef, useState } from "react";

const DEFAULT_VARIANTS = {
  hidden: { opacity: 0, y: 48, filter: "blur(4px)" },
  visible: { opacity: 1, y: 0, filter: "blur(0px)" },
};

/**
 * Viewport scroll-reveal wrapper using IntersectionObserver.
 * Supports variants (hidden/visible), viewOptions (margin, threshold),
 * transition (duration, delay, ease), and once mode.
 */
export function InView({
  children,
  variants = DEFAULT_VARIANTS,
  transition = { duration: 0.45, ease: "cubic-bezier(0.22, 1, 0.36, 1)", delay: 0 },
  viewOptions = { margin: "0px 0px -80px 0px", amount: 0.12 },
  once = true,
  className = "",
}) {
  const ref = useRef(null);
  const [inView, setInView] = useState(() => {
    if (typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      return true;
    }
    return false;
  });

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    if (typeof IntersectionObserver === "undefined") {
      setInView(true);
      return;
    }

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setInView(true);
          if (once) {
            observer.unobserve(el);
          }
        } else if (!once) {
          setInView(false);
        }
      },
      {
        rootMargin: viewOptions?.margin || "0px 0px -80px 0px",
        threshold: viewOptions?.amount ?? 0.12,
      }
    );

    observer.observe(el);
    return () => observer.disconnect();
  }, [once, viewOptions?.margin, viewOptions?.amount]);

  const hidden = variants?.hidden || DEFAULT_VARIANTS.hidden;
  const visible = variants?.visible || DEFAULT_VARIANTS.visible;
  const active = inView ? visible : hidden;

  const duration = transition?.duration ?? 0.45;
  const delay = transition?.delay ?? 0;
  const ease =
    transition?.ease === "easeInOut"
      ? "ease-in-out"
      : transition?.ease === "easeOut"
      ? "ease-out"
      : transition?.ease || "cubic-bezier(0.22, 1, 0.36, 1)";

  const style = {
    opacity: active.opacity ?? 1,
    transform: `translate3d(0, ${active.y ?? 0}px, 0) scale(${active.scale ?? 1})`,
    filter: active.filter || "none",
    transition: `opacity ${duration}s ${ease} ${delay}s, transform ${duration}s ${ease} ${delay}s, filter ${duration}s ${ease} ${delay}s`,
    willChange: inView ? "auto" : "opacity, transform, filter",
  };

  return (
    <div ref={ref} className={className} style={style}>
      {children}
    </div>
  );
}

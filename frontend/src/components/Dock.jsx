import React, { createContext, useContext, useRef, useState } from "react";
import "./Dock.css";

const DockContext = createContext({
  mouseX: null,
  magnification: 68,
  distance: 130,
  baseSize: 42,
});

export function Dock({
  children,
  className = "",
  magnification = 68,
  distance = 130,
  baseSize = 42,
}) {
  const [mouseX, setMouseX] = useState(null);

  return (
    <DockContext.Provider value={{ mouseX, magnification, distance, baseSize }}>
      <div
        className={`cg-dock ${className}`.trim()}
        onMouseMove={(e) => setMouseX(e.clientX)}
        onMouseLeave={() => setMouseX(null)}
        role="toolbar"
        aria-label="Interactive Quick Dock"
      >
        {children}
      </div>
    </DockContext.Provider>
  );
}

export function DockItem({
  children,
  className = "",
  onClick,
  ariaLabel,
  title,
}) {
  const ref = useRef(null);
  const { mouseX, magnification, distance, baseSize } = useContext(DockContext);
  const [hovered, setHovered] = useState(false);

  let size = baseSize;
  if (mouseX !== null && ref.current) {
    const rect = ref.current.getBoundingClientRect();
    const center = rect.left + rect.width / 2;
    const dist = Math.abs(mouseX - center);
    if (dist < distance) {
      const ratio = 1 - dist / distance;
      // Smooth cosine falloff for Apple-style dock curve
      const ease = 0.5 - 0.5 * Math.cos(ratio * Math.PI);
      size = Math.round(baseSize + (magnification - baseSize) * ease);
    }
  }

  return (
    <button
      ref={ref}
      type="button"
      className={`cg-dock-item ${hovered ? "is-hovered" : ""} ${className}`.trim()}
      style={{ width: `${size}px`, height: `${size}px` }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onClick={onClick}
      aria-label={ariaLabel || title}
    >
      {React.Children.map(children, (child) => {
        if (React.isValidElement(child) && child.type === DockLabel) {
          return React.cloneElement(child, { visible: hovered });
        }
        return child;
      })}
    </button>
  );
}

export function DockLabel({ children, visible = false, className = "" }) {
  if (!visible) return null;
  return (
    <span className={`cg-dock-label ${className}`.trim()} role="tooltip">
      {children}
    </span>
  );
}

export function DockIcon({ children, className = "" }) {
  return <span className={`cg-dock-icon ${className}`.trim()}>{children}</span>;
}

import React, { useCallback, useEffect, useRef, useState } from "react";

/**
 * Shared-element hover/active background highlight for card grids and tab groups.
 * Smoothly glides a single backdrop highlight to the hovered child matching [data-id].
 */
export function AnimatedBackground({
  children,
  className = "",
  containerClassName = "",
  defaultValue = null,
  onValueChange,
  enableHover = false,
}) {
  const containerRef = useRef(null);
  const [activeId, setActiveId] = useState(defaultValue);
  const [rect, setRect] = useState(null);

  const updateRectForId = useCallback((id) => {
    if (!id || !containerRef.current) {
      setRect(null);
      return;
    }
    const target = containerRef.current.querySelector(`[data-id="${id}"]`);
    if (!target) {
      setRect(null);
      return;
    }
    setRect({
      left: target.offsetLeft,
      top: target.offsetTop,
      width: target.offsetWidth,
      height: target.offsetHeight,
    });
  }, []);

  useEffect(() => {
    updateRectForId(activeId);
  }, [activeId, updateRectForId]);

  useEffect(() => {
    const onResize = () => updateRectForId(activeId);
    window.addEventListener("resize", onResize, { passive: true });
    return () => window.removeEventListener("resize", onResize);
  }, [activeId, updateRectForId]);

  const handleSelect = (id) => {
    setActiveId(id);
    if (onValueChange) {
      onValueChange(id);
    }
  };

  return (
    <div
      ref={containerRef}
      className={containerClassName ? `cg-animated-bg-base ${containerClassName}` : "cg-animated-bg-container"}
      onMouseLeave={enableHover ? () => handleSelect(null) : undefined}
    >
      {rect && (
        <div
          className={`cg-animated-bg-highlight ${className}`.trim()}
          style={{
            transform: `translate3d(${rect.left}px, ${rect.top}px, 0)`,
            width: `${rect.width}px`,
            height: `${rect.height}px`,
          }}
          aria-hidden="true"
        />
      )}
      {React.Children.map(children, (child, index) => {
        if (!React.isValidElement(child)) return child;
        const id = child.props["data-id"] || `item-${index}`;
        return React.cloneElement(child, {
          "data-id": id,
          "data-checked": activeId === id ? "true" : "false",
          className: `${child.props.className || ""} cg-animated-bg-child`.trim(),
          onMouseEnter: enableHover
            ? (e) => {
                handleSelect(id);
                child.props.onMouseEnter?.(e);
              }
            : child.props.onMouseEnter,
          onClick: !enableHover
            ? (e) => {
                handleSelect(id);
                child.props.onClick?.(e);
              }
            : child.props.onClick,
        });
      })}
    </div>
  );
}

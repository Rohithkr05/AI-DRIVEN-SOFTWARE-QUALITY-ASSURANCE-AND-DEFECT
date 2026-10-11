import React, { createContext, useContext, useState, useEffect, useMemo, useCallback } from "react";

const RouterContext = createContext({
  pathname: "/",
  navigate: () => {},
});

/**
 * Normalizes a URL path to a clean format:
 * - "/" stays "/"
 * - "/analyze/" -> "/analyze"
 * - Handles hash fallbacks: e.g. "/#analyze" -> "/analyze"
 */
function normalizePath(rawPath) {
  if (!rawPath) return "/";
  let clean = rawPath;

  // Handle hash-based URLs if passed (e.g., /#analyze or /#/analyze)
  if (clean.includes("#")) {
    const afterHash = clean.split("#")[1];
    if (afterHash) {
      clean = afterHash.startsWith("/") ? afterHash : `/${afterHash}`;
    }
  }

  // Remove query strings for path matching
  clean = clean.split("?")[0];

  // Remove trailing slash if not root
  if (clean.length > 1 && clean.endsWith("/")) {
    clean = clean.slice(0, -1);
  }

  return clean || "/";
}

export function BrowserRouter({ children }) {
  const getInitialPath = () => {
    if (typeof window === "undefined") return "/";
    // If hash routing is used (e.g. from previous bookmark #dashboard or #/analyze)
    if (window.location.hash && window.location.hash.length > 1) {
      const hash = window.location.hash.slice(1);
      const mapped = hash.startsWith("/") ? hash : `/${hash}`;
      // Clean up hash to clean path
      if (["/analyze", "/analysis", "/refactoring", "/scorecard", "/reports",
          "/projects", "/history", "/intelligence", "/refactor-history", "/recommendations"].includes(mapped)) {
        return mapped;
      }
      if (mapped === "/dashboard") return "/";
    }
    return normalizePath(window.location.pathname);
  };

  const [pathname, setPathname] = useState(getInitialPath);

  useEffect(() => {
    const handlePopState = () => {
      setPathname(normalizePath(window.location.pathname));
    };

    const handleHashChange = () => {
      if (window.location.hash) {
        const hash = window.location.hash.slice(1);
        const mapped = hash.startsWith("/") ? hash : `/${hash}`;
        if (mapped === "/dashboard") {
          navigate("/");
        } else if (["/analyze", "/analysis", "/refactoring", "/scorecard", "/reports",
                    "/projects", "/history", "/intelligence", "/refactor-history", "/recommendations"].includes(mapped)) {
          navigate(mapped);
        }
      }
    };

    window.addEventListener("popstate", handlePopState);
    window.addEventListener("hashchange", handleHashChange);

    return () => {
      window.removeEventListener("popstate", handlePopState);
      window.removeEventListener("hashchange", handleHashChange);
    };
  }, []);

  const navigate = useCallback((to, { replace = false } = {}) => {
    const targetPath = normalizePath(to);
    if (typeof window !== "undefined") {
      if (replace) {
        window.history.replaceState({}, "", targetPath);
      } else {
        window.history.pushState({}, "", targetPath);
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
    setPathname(targetPath);
  }, []);

  const contextValue = useMemo(() => ({ pathname, navigate }), [pathname, navigate]);

  return (
    <RouterContext.Provider value={contextValue}>
      {children}
    </RouterContext.Provider>
  );
}

export function useNavigate() {
  const ctx = useContext(RouterContext);
  return ctx.navigate;
}

export function useLocation() {
  const ctx = useContext(RouterContext);
  return { pathname: ctx.pathname };
}

export function Link({ to, children, className = "", activeClassName = "active", onClick, ...rest }) {
  const { pathname, navigate } = useContext(RouterContext);
  const targetPath = normalizePath(to);
  const isActive = pathname === targetPath;

  const handleClick = (e) => {
    if (onClick) onClick(e);
    if (!e.defaultPrevented && e.button === 0 && !e.metaKey && !e.altKey && !e.ctrlKey && !e.shiftKey) {
      e.preventDefault();
      navigate(targetPath);
    }
  };

  const combinedClass = [className, isActive ? activeClassName : ""].filter(Boolean).join(" ");

  return (
    <a
      href={targetPath}
      className={combinedClass}
      onClick={handleClick}
      aria-current={isActive ? "page" : undefined}
      {...rest}
    >
      {children}
    </a>
  );
}

export function Routes({ children }) {
  const { pathname } = useContext(RouterContext);

  let matchedElement = null;
  let fallbackElement = null;

  React.Children.forEach(children, (child) => {
    if (!React.isValidElement(child)) return;

    const { path, element } = child.props;
    if (path === "*") {
      fallbackElement = element;
    } else if (normalizePath(path) === pathname) {
      matchedElement = element;
    }
  });

  return matchedElement || fallbackElement || null;
}

export function Route({ path, element }) {
  // Routes container uses the props directly
  return element;
}

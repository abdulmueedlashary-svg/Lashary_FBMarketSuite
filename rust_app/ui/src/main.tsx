import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/plus-jakarta-sans";
import "@fontsource-variable/instrument-sans";
import "@fontsource-variable/jetbrains-mono";
import "./styles.css";
import { App } from "./App";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { AppStoreProvider } from "./stores/appStore";

// Production WebView2 hardening: prevent DevTools inspection & source viewing in release builds.
if (import.meta.env.PROD) {
  window.addEventListener("contextmenu", (e) => {
    const el = e.target as HTMLElement | null;
    if (el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.isContentEditable)) {
      return;
    }
    e.preventDefault();
  });
  window.addEventListener("keydown", (e) => {
    const key = e.key.toLowerCase();
    if (
      e.key === "F12" ||
      ((e.ctrlKey || e.metaKey) && e.shiftKey && (key === "i" || key === "j" || key === "c")) ||
      ((e.ctrlKey || e.metaKey) && key === "u")
    ) {
      e.preventDefault();
      e.stopPropagation();
    }
  });
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ErrorBoundary>
      <AppStoreProvider>
        <App />
      </AppStoreProvider>
    </ErrorBoundary>
  </StrictMode>,
);

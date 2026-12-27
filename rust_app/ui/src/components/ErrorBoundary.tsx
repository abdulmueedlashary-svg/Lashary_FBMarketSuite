import { Component, type ErrorInfo, type ReactNode } from "react";
import { AlertTriangle, RotateCcw } from "lucide-react";

interface Props {
  children: ReactNode;
}

interface State {
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("MarketDesk UI boundary caught error:", error, info.componentStack);
  }

  render() {
    if (!this.state.error) {
      return this.props.children;
    }

    return (
      <div className="flex h-screen w-screen items-center justify-center p-6">
        <div className="w-full max-w-[460px] rounded-xl p-6 card-surface space-y-4 text-center">
          <div
            className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl"
            style={{ backgroundColor: "var(--danger-soft)", color: "#ef4444" }}
          >
            <AlertTriangle className="h-5 w-5" strokeWidth={1.75} />
          </div>
          <div className="space-y-1">
            <h2 className="text-[16px] font-semibold">Workspace View Interrupted</h2>
            <p className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
              MarketDesk caught an unexpected rendering error. Your local encrypted database and running automation were not affected.
            </p>
          </div>
          <pre
            className="rounded-lg p-3 inset-surface text-left text-[11px] font-mono overflow-auto max-h-[140px]"
            style={{ color: "#ef4444" }}
          >
            {this.state.error.message || String(this.state.error)}
          </pre>
          <div className="flex justify-center gap-2">
            <button
              type="button"
              onClick={() => this.setState({ error: null })}
              className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary"
            >
              Recover View
            </button>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary"
            >
              <RotateCcw className="h-3.5 w-3.5" strokeWidth={1.75} /> Reload Workspace
            </button>
          </div>
        </div>
      </div>
    );
  }
}

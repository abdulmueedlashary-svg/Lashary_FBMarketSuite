import { useState } from "react";
import { Check, FileText, Lock, ShieldCheck } from "lucide-react";
import { LEGAL_DOCUMENTS, LEGAL_POLICY_VERSION } from "../data/policies";
import { api } from "../ipc";
import { playUiChime } from "./ui/MotionPrimitives";

export function LegalConsentModal({
  open,
  initialTelemetry = true,
  readOnly = false,
  onAccepted,
  onClose,
}: {
  open: boolean;
  initialTelemetry?: boolean;
  readOnly?: boolean;
  onAccepted?: (telemetryOptIn: boolean) => void;
  onClose?: () => void;
}) {
  const [activeDoc, setActiveDoc] = useState<"terms" | "privacy" | "acceptable-use">("terms");
  const [agreedTerms, setAgreedTerms] = useState(readOnly);
  const [telemetryOptIn, setTelemetryOptIn] = useState(initialTelemetry);
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  const doc = LEGAL_DOCUMENTS.find((d) => d.id === activeDoc) || LEGAL_DOCUMENTS[0];

  const handleAccept = async () => {
    setSaving(true);
    try {
      await api.syncLegalConsent(LEGAL_POLICY_VERSION, telemetryOptIn);
      playUiChime("complete");
      onAccepted?.(telemetryOptIn);
    } catch {
      onAccepted?.(telemetryOptIn);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center modal-backdrop p-4">
      <div className="w-full max-w-[700px] rounded-2xl modal-card overflow-hidden flex flex-col max-h-[88vh]">
        <div
          className="px-6 py-4 border-b flex items-center justify-between gap-3 shrink-0"
          style={{ borderColor: "var(--border)", backgroundColor: "var(--sidebar)" }}
        >
          <div className="flex items-center gap-3">
            <img
              src="/brand/marketdesk-icon.webp"
              alt="MarketDesk"
              className="h-9 w-9 object-contain"
              draggable={false}
            />
            <div>
              <div className="type-meta" style={{ color: "var(--accent)" }}>
                MarketDesk v{LEGAL_POLICY_VERSION} · Policies & Privacy
              </div>
              <h2 className="type-section text-[16px]">
                {readOnly ? "Terms, Privacy & Safe Selling" : "Quick Policy Check Before You Start"}
              </h2>
            </div>
          </div>
          {readOnly && onClose && (
            <button type="button" onClick={onClose} className="rounded-lg px-3 py-1.5 text-[12.5px] btn-secondary">
              Close
            </button>
          )}
        </div>

        <div className="px-6 pt-3 pb-2.5 border-b flex flex-wrap gap-1.5 shrink-0" style={{ borderColor: "var(--border)" }}>
          {LEGAL_DOCUMENTS.map((d) => {
            const active = d.id === activeDoc;
            return (
              <button
                key={d.id}
                type="button"
                onClick={() => setActiveDoc(d.id)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12.5px] font-medium transition-colors ${
                  active ? "btn-primary" : "inset-surface"
                }`}
              >
                {d.id === "terms" ? (
                  <FileText className="h-3.5 w-3.5" strokeWidth={1.6} />
                ) : d.id === "privacy" ? (
                  <Lock className="h-3.5 w-3.5" strokeWidth={1.6} />
                ) : (
                  <ShieldCheck className="h-3.5 w-3.5" strokeWidth={1.6} />
                )}
                {d.id === "terms" ? "Terms" : d.id === "privacy" ? "Privacy" : "Safe Selling"}
              </button>
            );
          })}
        </div>

        <div className="p-6 overflow-y-auto space-y-4 flex-1 min-h-0">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-[15px] font-semibold">{doc.title}</h3>
            <span className="type-meta">{doc.updated}</span>
          </div>
          <div className="space-y-3">
            {doc.sections.map((s) => (
              <div key={s.heading} className="rounded-xl p-4 inset-surface space-y-1">
                <div className="text-[13px] font-semibold">{s.heading}</div>
                <p className="text-[12.5px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                  {s.body}
                </p>
              </div>
            ))}
          </div>
        </div>

        {!readOnly && (
          <div
            className="px-6 py-4 border-t space-y-3 shrink-0"
            style={{ borderColor: "var(--border)", backgroundColor: "var(--sidebar)" }}
          >
            <label className="flex items-start gap-2.5 cursor-pointer text-[12.5px]">
              <input
                type="checkbox"
                checked={telemetryOptIn}
                onChange={(e) => setTelemetryOptIn(e.target.checked)}
                className="mt-0.5 accent-emerald-600"
              />
              <span>
                <span className="font-medium">Help improve MarketDesk (Recommended):</span>{" "}
                <span style={{ color: "var(--text-secondary)" }}>
                  Share automatic cleaned error reports so posting issues get fixed quickly (no passwords, logins, or personal data are ever sent).
                </span>
              </span>
            </label>

            <label className="flex items-start gap-2.5 cursor-pointer text-[13px]">
              <input
                type="checkbox"
                checked={agreedTerms}
                onChange={(e) => setAgreedTerms(e.target.checked)}
                className="mt-0.5 accent-emerald-600"
              />
              <span className="font-medium">
                I agree to the MarketDesk Terms, Privacy Policy, and Safe Selling Rules (v{LEGAL_POLICY_VERSION}).
              </span>
            </label>

            <div className="flex items-center justify-between pt-1">
              <span className="type-meta">Your logins stay private on your PC</span>
              <button
                type="button"
                disabled={!agreedTerms || saving}
                onClick={handleAccept}
                className="inline-flex items-center gap-1.5 rounded-lg px-5 py-2 text-[13px] btn-primary"
              >
                <Check className="h-4 w-4" />
                {saving ? "Saving..." : "Accept & Continue"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

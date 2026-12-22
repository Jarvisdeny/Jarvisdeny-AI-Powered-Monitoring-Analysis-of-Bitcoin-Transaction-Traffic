import React from "react";
import { AlertCircle, Inbox, Info } from "lucide-react";

export function LoadingState({ message = "Loading data..." }) {
  return (
    <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 12, padding: "40px 16px", color: "#94A3B8" }}>
      <div className="spinner" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({ title = "No records found", description = "Try adjusting filters or collecting live transactions." }) {
  return (
    <div style={{ textAlign: "center", padding: "42px 20px", color: "#94A3B8" }}>
      <Inbox size={38} style={{ marginBottom: 10, opacity: 0.6 }} />
      <h4 style={{ color: "#F1F5F9", marginBottom: 6 }}>{title}</h4>
      <p style={{ fontSize: "0.86rem", maxWidth: 420, margin: "0 auto" }}>{description}</p>
    </div>
  );
}

export function ErrorBanner({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="error-banner">
      <AlertCircle size={18} style={{ flexShrink: 0 }} />
      <span style={{ flex: 1 }}>{message}</span>
      {onRetry && (
        <button className="btn btn-secondary btn-sm" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}

export function EducationalDisclaimer({ text }) {
  return (
    <div className="disclaimer-bar">
      <Info size={16} color="#3B82F6" style={{ flexShrink: 0 }} />
      <span>
        {text ||
          "Educational Anomaly-Monitoring Notice: Statistical anomalies and risk scores highlight unusual traffic patterns for research review and do not constitute proof of fraud, money laundering, or criminal activity."}
      </span>
    </div>
  );
}

export function ConfirmDialog({ open, title, message, confirmLabel = "Confirm", onConfirm, onCancel, loading }) {
  if (!open) return null;
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card">
        <h3 style={{ marginBottom: 10, fontSize: "1.08rem" }}>{title}</h3>
        <p style={{ color: "#94A3B8", fontSize: "0.9rem", lineHeight: 1.5, marginBottom: 22 }}>{message}</p>
        <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
          <button className="btn btn-secondary" onClick={onCancel} disabled={loading}>
            Cancel
          </button>
          <button className="btn btn-primary" onClick={onConfirm} disabled={loading}>
            {loading ? "Processing..." : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

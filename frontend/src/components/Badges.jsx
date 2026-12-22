import React from "react";
import { AlertTriangle, CheckCircle2, ShieldAlert, ShieldCheck } from "lucide-react";

export function RiskBadge({ level, score }) {
  const normalized = (level || "Low").toLowerCase();
  const cls =
    normalized === "high"
      ? "badge-high"
      : normalized === "medium"
      ? "badge-medium"
      : "badge-low";

  return (
    <span className={`badge ${cls}`}>
      {normalized === "high" ? (
        <ShieldAlert size={13} />
      ) : normalized === "medium" ? (
        <AlertTriangle size={13} />
      ) : (
        <ShieldCheck size={13} />
      )}
      {level || "Low"}
      {score !== undefined && score !== null ? ` (${score})` : ""}
    </span>
  );
}

export function PredictionBadge({ prediction }) {
  const isAnomaly = prediction === "Anomaly";
  return (
    <span className={`badge ${isAnomaly ? "badge-anomaly" : "badge-normal"}`}>
      {isAnomaly ? <AlertTriangle size={13} /> : <CheckCircle2 size={13} />}
      {prediction || "Normal"}
    </span>
  );
}

export function AlertStatusBadge({ status }) {
  const s = (status || "Open").toLowerCase();
  const cls =
    s === "resolved" ? "badge-success" : s === "acknowledged" ? "badge-info" : "badge-warning";
  return <span className={`badge ${cls}`}>{status}</span>;
}

import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, Check, CheckCheck } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import { AlertStatusBadge, RiskBadge } from "../components/Badges";
import { ConfirmDialog, EmptyState, ErrorBanner, LoadingState } from "../components/UIStates";
import { formatBTC, formatDateTime, shortenHash } from "../utils/formatters";

export default function AlertsPage() {
  const { addToast } = useToast();
  const [alerts, setAlerts] = useState([]);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState("All");
  const [riskFilter, setRiskFilter] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [pendingAction, setPendingAction] = useState(null);
  const [updating, setUpdating] = useState(false);

  const loadAlerts = useCallback(async () => {
    setError("");
    try {
      const res = await api.get("/api/alerts", {
        params: {
          status: statusFilter,
          risk_level: riskFilter,
          page_size: 50,
        },
      });
      setAlerts(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load alerts."));
    } finally {
      setLoading(false);
    }
  }, [statusFilter, riskFilter]);

  useEffect(() => {
    loadAlerts();
  }, [loadAlerts]);

  const confirmStatusUpdate = async () => {
    if (!pendingAction) return;
    setUpdating(true);
    try {
      await api.patch(`/api/alerts/${pendingAction.alertId}/status`, {
        status: pendingAction.nextStatus,
      });
      addToast(`Alert ${pendingAction.alertId} marked as ${pendingAction.nextStatus}.`, "success");
      setPendingAction(null);
      await loadAlerts();
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to update alert status."), "error");
    } finally {
      setUpdating(false);
    }
  };

  return (
    <>
      <div className="card">
        <div className="card-header" style={{ flexWrap: "wrap" }}>
          <div className="card-title">
            <Bell size={18} color="#F59E0B" />
            Suspicious Activity Alerts ({total})
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <select
              className="select"
              style={{ width: 160 }}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="All">All Statuses</option>
              <option value="Open">Open</option>
              <option value="Acknowledged">Acknowledged</option>
              <option value="Resolved">Resolved</option>
            </select>
            <select
              className="select"
              style={{ width: 150 }}
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
            >
              <option value="All">All Risk Levels</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>
        </div>

        <ErrorBanner message={error} onRetry={loadAlerts} />

        {loading ? (
          <LoadingState message="Loading alerts..." />
        ) : alerts.length === 0 ? (
          <EmptyState
            title="No alerts match the selected filters"
            description="Alerts are automatically generated when monitored transactions exceed risk or anomaly thresholds."
          />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Alert ID</th>
                  <th>Transaction</th>
                  <th>Amount</th>
                  <th>Risk</th>
                  <th>Reason</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {alerts.map((al) => (
                  <tr key={al.alert_id}>
                    <td className="mono">{al.alert_id}</td>
                    <td className="mono">
                      <Link to={`/transactions/${al.txid}`} style={{ color: "#60A5FA" }}>
                        {shortenHash(al.txid, 8, 6)}
                      </Link>
                    </td>
                    <td className="mono">{formatBTC(al.amount_btc, 5)}</td>
                    <td>
                      <RiskBadge level={al.risk_level} score={al.risk_score} />
                    </td>
                    <td style={{ maxWidth: 320, fontSize: "0.81rem", color: "#CBD5E1" }}>
                      {al.reason}
                    </td>
                    <td>
                      <AlertStatusBadge status={al.status} />
                    </td>
                    <td style={{ fontSize: "0.78rem", color: "#94A3B8" }}>
                      {formatDateTime(al.created_at)}
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: 6 }}>
                        {al.status === "Open" && (
                          <button
                            className="btn btn-secondary btn-sm"
                            onClick={() =>
                              setPendingAction({ alertId: al.alert_id, nextStatus: "Acknowledged" })
                            }
                          >
                            <Check size={13} />
                            Ack
                          </button>
                        )}
                        {al.status !== "Resolved" && (
                          <button
                            className="btn btn-primary btn-sm"
                            onClick={() =>
                              setPendingAction({ alertId: al.alert_id, nextStatus: "Resolved" })
                            }
                          >
                            <CheckCheck size={13} />
                            Resolve
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={Boolean(pendingAction)}
        title={`Mark alert as ${pendingAction?.nextStatus}?`}
        message={`This will update alert ${pendingAction?.alertId} to '${pendingAction?.nextStatus}' and log your username in the audit trail.`}
        confirmLabel={`Mark ${pendingAction?.nextStatus || ""}`}
        onConfirm={confirmStatusUpdate}
        onCancel={() => setPendingAction(null)}
        loading={updating}
      />
    </>
  );
}

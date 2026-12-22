import React, { useEffect, useState } from "react";
import { Save, Settings as SettingsIcon } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import { ErrorBanner, LoadingState } from "../components/UIStates";

export default function SettingsPage() {
  const { addToast } = useToast();
  const [form, setForm] = useState({
    risk_low_max: 34,
    risk_medium_max: 69,
    high_value_btc_threshold: 10.0,
    high_fee_rate_threshold: 100.0,
    alert_risk_threshold: 60,
    allow_offline_demo_fallback: false,
  });
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      try {
        const [threshRes, healthRes] = await Promise.all([
          api.get("/api/settings/thresholds"),
          api.get("/health"),
        ]);
        setForm(threshRes.data);
        setHealth(healthRes.data);
      } catch (err) {
        setError(extractErrorMessage(err, "Failed to load system settings."));
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const res = await api.put("/api/settings/thresholds", {
        risk_low_max: Number(form.risk_low_max),
        risk_medium_max: Number(form.risk_medium_max),
        high_value_btc_threshold: Number(form.high_value_btc_threshold),
        high_fee_rate_threshold: Number(form.high_fee_rate_threshold),
        alert_risk_threshold: Number(form.alert_risk_threshold),
        allow_offline_demo_fallback: Boolean(form.allow_offline_demo_fallback),
      });
      setForm(res.data.thresholds);
      addToast("Risk scoring thresholds saved.", "success");
    } catch (err) {
      const msg = extractErrorMessage(err, "Failed to update thresholds.");
      setError(msg);
      addToast(msg, "error");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState message="Loading settings..." />;

  return (
    <>
      <ErrorBanner message={error} />

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <SettingsIcon size={18} color="#3B82F6" />
              Configurable Risk Scoring Thresholds
            </div>
          </div>

          <form onSubmit={handleSave} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div className="grid-2">
              <div className="form-group">
                <label className="form-label">Low Risk Max Score (10 - 60)</label>
                <input
                  type="number"
                  className="input"
                  min="10"
                  max="60"
                  value={form.risk_low_max}
                  onChange={(e) => setForm({ ...form, risk_low_max: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Medium Risk Max Score (30 - 95)</label>
                <input
                  type="number"
                  className="input"
                  min="30"
                  max="95"
                  value={form.risk_medium_max}
                  onChange={(e) => setForm({ ...form, risk_medium_max: e.target.value })}
                />
              </div>
            </div>

            <div className="grid-2">
              <div className="form-group">
                <label className="form-label">High Value BTC Threshold</label>
                <input
                  type="number"
                  step="0.5"
                  min="0.1"
                  className="input"
                  value={form.high_value_btc_threshold}
                  onChange={(e) => setForm({ ...form, high_value_btc_threshold: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">High Fee Rate (sat/vB)</label>
                <input
                  type="number"
                  step="1"
                  min="1"
                  className="input"
                  value={form.high_fee_rate_threshold}
                  onChange={(e) => setForm({ ...form, high_fee_rate_threshold: e.target.value })}
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Alert Generation Score Threshold (10 - 99)</label>
              <input
                type="number"
                min="10"
                max="99"
                className="input"
                value={form.alert_risk_threshold}
                onChange={(e) => setForm({ ...form, alert_risk_threshold: e.target.value })}
              />
            </div>

            <label style={{ display: "flex", alignItems: "center", gap: 10, fontSize: "0.86rem", color: "#CBD5E1" }}>
              <input
                type="checkbox"
                checked={Boolean(form.allow_offline_demo_fallback)}
                onChange={(e) =>
                  setForm({ ...form, allow_offline_demo_fallback: e.target.checked })
                }
              />
              Enable clearly labelled Offline Demo Mode ONLY when Mempool.space is unreachable
            </label>

            <button type="submit" className="btn btn-primary" disabled={saving}>
              <Save size={16} />
              {saving ? "Saving..." : "Save Threshold Configuration"}
            </button>
          </form>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title">System Health & Connections</div>
          </div>
          {health ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 12, fontSize: "0.88rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", padding: "10px 0", borderBottom: "1px solid rgba(148,163,184,0.1)" }}>
                <span style={{ color: "#94A3B8" }}>Backend API</span>
                <span className="badge badge-success">{health.status?.toUpperCase()}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", padding: "10px 0", borderBottom: "1px solid rgba(148,163,184,0.1)" }}>
                <span style={{ color: "#94A3B8" }}>MongoDB Connection</span>
                <span className={`badge ${health.database?.connected ? "badge-success" : "badge-danger"}`}>
                  {health.database?.connected ? `Connected (${health.database.database})` : "Disconnected"}
                </span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", padding: "10px 0", borderBottom: "1px solid rgba(148,163,184,0.1)" }}>
                <span style={{ color: "#94A3B8" }}>Isolation Forest Model</span>
                <span className={`badge ${health.ml_model_loaded ? "badge-success" : "badge-warning"}`}>
                  {health.ml_model_loaded ? "Loaded (Joblib)" : "Fallback Mode"}
                </span>
              </div>
            </div>
          ) : (
            <p style={{ color: "#94A3B8" }}>Health check unavailable.</p>
          )}
        </div>
      </div>
    </>
  );
}

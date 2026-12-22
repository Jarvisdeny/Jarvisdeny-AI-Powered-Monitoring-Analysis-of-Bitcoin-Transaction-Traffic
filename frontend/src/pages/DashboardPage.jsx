import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Chart as ChartJS,
  ArcElement,
  CategoryScale,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from "chart.js";
import { Doughnut, Line } from "react-chartjs-2";
import {
  Activity,
  AlertTriangle,
  ArrowLeftRight,
  Bell,
  Bitcoin,
  Clock,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Wifi,
  WifiOff,
} from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import StatCard from "../components/StatCard";
import { PredictionBadge, RiskBadge, AlertStatusBadge } from "../components/Badges";
import {
  EducationalDisclaimer,
  EmptyState,
  ErrorBanner,
  LoadingState,
} from "../components/UIStates";
import { formatBTC, formatDateTime, shortenHash } from "../utils/formatters";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
  Tooltip,
  Legend,
  Filler
);

export default function DashboardPage() {
  const { addToast } = useToast();
  const [summary, setSummary] = useState(null);
  const [activity, setActivity] = useState([]);
  const [distribution, setDistribution] = useState(null);
  const [loading, setLoading] = useState(true);
  const [collecting, setCollecting] = useState(false);
  const [error, setError] = useState("");
  const [demoNotice, setDemoNotice] = useState("");

  const loadDashboard = useCallback(async () => {
    setError("");
    try {
      const [sumRes, actRes, distRes] = await Promise.all([
        api.get("/api/analytics/summary"),
        api.get("/api/analytics/activity"),
        api.get("/api/analytics/risk-distribution"),
      ]);
      setSummary(sumRes.data);
      setActivity(actRes.data.series || []);
      setDistribution(distRes.data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load dashboard analytics."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
    const pollMs = Number(import.meta.env.VITE_POLL_INTERVAL_MS || 20000);
    const id = setInterval(loadDashboard, pollMs);
    return () => clearInterval(id);
  }, [loadDashboard]);

  const handleCollectLive = async () => {
    setCollecting(true);
    setDemoNotice("");
    try {
      const res = await api.get("/api/transactions/live", { params: { limit: 10 } });
      if (res.data.is_demo) {
        setDemoNotice(res.data.message);
        addToast("Loaded offline demo samples (API unreachable).", "info");
      } else {
        addToast(
          `Collected ${res.data.fetched_count} live txs (${res.data.inserted_count} new, ${res.data.alerts_created} alerts).`,
          "success"
        );
      }
      await loadDashboard();
    } catch (err) {
      addToast(extractErrorMessage(err, "Unable to collect live transactions."), "error");
    } finally {
      setCollecting(false);
    }
  };

  if (loading && !summary) {
    return <LoadingState message="Loading live BitGuard AI analytics..." />;
  }

  const lineData = {
    labels: activity.map((d) => d.timestamp),
    datasets: [
      {
        label: "Normal Transactions",
        data: activity.map((d) => d.normal),
        borderColor: "#3B82F6",
        backgroundColor: "rgba(59, 130, 246, 0.16)",
        fill: true,
        tension: 0.35,
      },
      {
        label: "Anomalous Transactions",
        data: activity.map((d) => d.anomaly),
        borderColor: "#EF4444",
        backgroundColor: "rgba(239, 68, 68, 0.16)",
        fill: true,
        tension: 0.35,
      },
    ],
  };

  const riskCounts = distribution?.risk_levels || [
    { label: "Low", count: 0 },
    { label: "Medium", count: 0 },
    { label: "High", count: 0 },
  ];

  const doughnutData = {
    labels: riskCounts.map((r) => `${r.label} Risk`),
    datasets: [
      {
        data: riskCounts.map((r) => r.count),
        backgroundColor: ["#22C55E", "#F59E0B", "#EF4444"],
        borderColor: "#111C2D",
        borderWidth: 2,
      },
    ],
  };

  const apiConnected = summary?.api_status?.connected;

  return (
    <>
      <EducationalDisclaimer />

      {demoNotice && (
        <div className="demo-banner">
          <AlertTriangle size={18} />
          <span>{demoNotice}</span>
        </div>
      )}

      <ErrorBanner message={error} onRetry={loadDashboard} />

      {/* Top Action & API Health Strip */}
      <div
        className="card"
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 14,
          padding: "14px 20px",
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 18 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: "0.86rem" }}>
            {apiConnected === true ? (
              <Wifi size={17} color="#22C55E" />
            ) : apiConnected === false ? (
              <WifiOff size={17} color="#EF4444" />
            ) : (
              <Activity size={17} color="#94A3B8" />
            )}
            <span style={{ color: "#94A3B8" }}>Mempool.space API:</span>
            <strong>
              {apiConnected === true
                ? "Connected"
                : apiConnected === false
                ? "Unavailable"
                : "Idle (Click Collect)"}
            </strong>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: "0.86rem" }}>
            <Clock size={16} color="#3B82F6" />
            <span style={{ color: "#94A3B8" }}>Last Collection:</span>
            <span>{formatDateTime(summary?.last_collection_time)}</span>
          </div>
        </div>

        <button className="btn btn-btc" onClick={handleCollectLive} disabled={collecting}>
          <RefreshCw size={16} className={collecting ? "spin" : ""} />
          {collecting ? "Collecting Live Feed..." : "Collect Live Mempool Data"}
        </button>
      </div>

      {/* KPI Grid */}
      <div className="grid-kpi">
        <StatCard
          title="Total Transactions"
          value={summary?.total_transactions ?? 0}
          subtitle={`${summary?.normal_transactions ?? 0} Normal · ${summary?.anomalous_transactions ?? 0} Anomalous`}
          icon={ArrowLeftRight}
          accentColor="#3B82F6"
        />
        <StatCard
          title="BTC Traffic Volume"
          value={formatBTC(summary?.total_btc_volume ?? 0, 4)}
          subtitle={`Avg Fee: ${summary?.avg_fee_rate ?? 0} sat/vB`}
          icon={Bitcoin}
          accentColor="#F7931A"
        />
        <StatCard
          title="Risk Breakdown"
          value={`${summary?.high_risk_transactions ?? 0} High`}
          subtitle={`${summary?.low_risk_transactions ?? 0} Low · ${summary?.medium_risk_transactions ?? 0} Medium`}
          icon={ShieldAlert}
          accentColor="#EF4444"
        />
        <StatCard
          title="Normal vs Anomaly"
          value={`${summary?.normal_transactions ?? 0} / ${summary?.anomalous_transactions ?? 0}`}
          subtitle={`Avg Risk Score: ${summary?.avg_risk_score ?? 0}/100`}
          icon={ShieldCheck}
          accentColor="#22C55E"
        />
        <StatCard
          title="Active Alerts"
          value={summary?.total_alerts ?? 0}
          subtitle={`${summary?.open_alerts ?? 0} currently Open`}
          icon={Bell}
          accentColor="#F59E0B"
        />
      </div>

      {/* Charts */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div className="card-title">Transaction Activity Over Time</div>
            <span className="badge badge-info">Real-time Backend Data</span>
          </div>
          {activity.length === 0 ? (
            <EmptyState
              title="No activity timeline yet"
              description="Click 'Collect Live Mempool Data' above to ingest public Bitcoin transactions."
            />
          ) : (
            <div style={{ height: 270 }}>
              <Line
                data={lineData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { labels: { color: "#CBD5E1" } } },
                  scales: {
                    x: { ticks: { color: "#94A3B8" }, grid: { color: "rgba(148,163,184,0.08)" } },
                    y: {
                      beginAtZero: true,
                      ticks: { color: "#94A3B8", precision: 0 },
                      grid: { color: "rgba(148,163,184,0.08)" },
                    },
                  },
                }}
              />
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title">Risk Level Distribution</div>
            <span className="badge badge-btc">Low / Medium / High</span>
          </div>
          {(summary?.total_transactions ?? 0) === 0 ? (
            <EmptyState
              title="No risk data available"
              description="Collected transactions will automatically populate the risk distribution chart."
            />
          ) : (
            <div style={{ height: 270, display: "flex", justifyContent: "center" }}>
              <Doughnut
                data={doughnutData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { position: "bottom", labels: { color: "#CBD5E1", padding: 16 } } },
                }}
              />
            </div>
          )}
        </div>
      </div>

      {/* Recent Feed & Recent Alerts */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div className="card-title">Recent Transaction Feed</div>
            <Link to="/transactions" className="btn btn-secondary btn-sm">
              View All
            </Link>
          </div>
          {(summary?.recent_transactions || []).length === 0 ? (
            <EmptyState title="No transactions collected yet" />
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>TXID</th>
                    <th>Amount</th>
                    <th>AI</th>
                    <th>Risk</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.recent_transactions.map((tx) => (
                    <tr key={tx.txid}>
                      <td className="mono">
                        <Link to={`/transactions/${tx.txid}`} style={{ color: "#60A5FA" }}>
                          {shortenHash(tx.txid, 8, 6)}
                        </Link>
                      </td>
                      <td className="mono">{formatBTC(tx.amount_btc, 5)}</td>
                      <td>
                        <PredictionBadge prediction={tx.prediction} />
                      </td>
                      <td>
                        <RiskBadge level={tx.risk_level} score={tx.risk_score} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title">Recent Alerts</div>
            <Link to="/alerts" className="btn btn-secondary btn-sm">
              Manage Alerts
            </Link>
          </div>
          {(summary?.recent_alerts || []).length === 0 ? (
            <EmptyState
              title="No alerts triggered"
              description="Alerts are created automatically when transactions exceed configured risk thresholds."
            />
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Alert ID</th>
                    <th>TXID</th>
                    <th>Risk</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.recent_alerts.map((al) => (
                    <tr key={al.alert_id}>
                      <td className="mono">{al.alert_id}</td>
                      <td className="mono">
                        <Link to={`/transactions/${al.txid}`} style={{ color: "#60A5FA" }}>
                          {shortenHash(al.txid, 7, 5)}
                        </Link>
                      </td>
                      <td>
                        <RiskBadge level={al.risk_level} score={al.risk_score} />
                      </td>
                      <td>
                        <AlertStatusBadge status={al.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </>
  );
}

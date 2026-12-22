import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Bar } from "react-chartjs-2";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from "chart.js";
import { Search, Shield, Wallet } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import StatCard from "../components/StatCard";
import { RiskBadge } from "../components/Badges";
import { EducationalDisclaimer, ErrorBanner, LoadingState } from "../components/UIStates";
import { formatBTC, formatDateTime, shortenHash } from "../utils/formatters";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

const SAMPLE_ADDRESSES = [
  { label: "Genesis Address (1A1z...)", addr: "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa" },
  { label: "SegWit Sample (bc1q...)", addr: "bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh" },
];

export default function WalletAnalysisPage() {
  const { addToast } = useToast();
  const [address, setAddress] = useState("");
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const analyzeAddress = async (targetAddr) => {
    const clean = (targetAddr ?? address).trim();
    if (!clean) {
      setError("Please enter a public Bitcoin address.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await api.get(`/api/wallet/${encodeURIComponent(clean)}`);
      setAnalysis(res.data);
      addToast("Public wallet analysis loaded.", "success");
    } catch (err) {
      setAnalysis(null);
      setError(extractErrorMessage(err, "Failed to analyze Bitcoin address."));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    analyzeAddress(address);
  };

  const chartData = analysis
    ? {
        labels: ["Total Received (BTC)", "Total Spent (BTC)", "Confirmed Balance (BTC)"],
        datasets: [
          {
            label: "BTC Volume",
            data: [
              analysis.total_received_btc,
              analysis.total_spent_btc,
              analysis.confirmed_balance_btc,
            ],
            backgroundColor: ["#3B82F6", "#F59E0B", "#22C55E"],
            borderRadius: 6,
          },
        ],
      }
    : null;

  return (
    <>
      <EducationalDisclaimer text="Public Ledger Privacy Notice: Only enter public Bitcoin addresses. Never enter seed phrases, private keys, or wallet passwords. BitGuard AI does not identify real-world wallet owners." />

      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Wallet size={18} color="#F7931A" />
            Inspect Public Bitcoin Wallet Address
          </div>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <input
            type="text"
            className="input mono"
            style={{ flex: "1 1 360px" }}
            placeholder="Enter public BTC address (1..., 3..., or bc1...)"
            value={address}
            onChange={(e) => setAddress(e.target.value)}
          />
          <button type="submit" className="btn btn-btc" disabled={loading}>
            <Search size={16} />
            {loading ? "Analyzing..." : "Analyze Address"}
          </button>
        </form>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12 }}>
          <span style={{ fontSize: "0.78rem", color: "#94A3B8", alignSelf: "center" }}>
            Public examples:
          </span>
          {SAMPLE_ADDRESSES.map((s) => (
            <button
              key={s.addr}
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => {
                setAddress(s.addr);
                analyzeAddress(s.addr);
              }}
            >
              {s.label}
            </button>
          ))}
        </div>
      </div>

      <ErrorBanner message={error} />
      {loading && <LoadingState message="Querying public Bitcoin address statistics from Mempool.space..." />}

      {analysis && !loading && (
        <>
          <div className="card">
            <div className="card-header" style={{ flexWrap: "wrap" }}>
              <div>
                <div style={{ fontSize: "0.78rem", color: "#94A3B8" }}>
                  Address ({analysis.address_type})
                </div>
                <div className="mono" style={{ fontSize: "0.95rem", wordBreak: "break-all" }}>
                  {analysis.address}
                </div>
              </div>
              <RiskBadge level={analysis.risk_level} score={analysis.risk_score} />
            </div>

            <div className="grid-kpi" style={{ marginTop: 10 }}>
              <StatCard
                title="Confirmed Balance"
                value={formatBTC(analysis.confirmed_balance_btc, 6)}
                subtitle={`Unconfirmed: ${formatBTC(analysis.unconfirmed_balance_btc, 6)}`}
                accentColor="#22C55E"
              />
              <StatCard
                title="Total Received"
                value={formatBTC(analysis.total_received_btc, 6)}
                subtitle={`${analysis.confirmed_tx_count} Confirmed Txs`}
                accentColor="#3B82F6"
              />
              <StatCard
                title="Total Spent"
                value={formatBTC(analysis.total_spent_btc, 6)}
                subtitle={`${analysis.unconfirmed_tx_count} Unconfirmed Txs`}
                accentColor="#F59E0B"
              />
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <div className="card-header">
                <div className="card-title">Balance & Flow Breakdown</div>
              </div>
              <div style={{ height: 240 }}>
                <Bar
                  data={chartData}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                      x: { ticks: { color: "#94A3B8" }, grid: { display: false } },
                      y: { ticks: { color: "#94A3B8" }, grid: { color: "rgba(148,163,184,0.08)" } },
                    },
                  }}
                />
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <div className="card-title">
                  <Shield size={17} color="#3B82F6" />
                  Explainable Activity Indicators
                </div>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {analysis.risk_indicators.map((ind, i) => (
                  <div
                    key={i}
                    style={{
                      padding: 12,
                      borderRadius: 9,
                      background: "#0B1322",
                      border: "1px solid rgba(148,163,184,0.12)",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                      <strong style={{ fontSize: "0.88rem" }}>{ind.indicator}</strong>
                      <RiskBadge level={ind.severity} />
                    </div>
                    <p style={{ fontSize: "0.82rem", color: "#94A3B8" }}>{ind.detail}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <div className="card-title">
                Recent Public Transactions ({analysis.recent_transactions.length})
              </div>
            </div>
            {analysis.recent_transactions.length === 0 ? (
              <p style={{ color: "#94A3B8", fontSize: "0.88rem" }}>
                No recent transactions returned by Mempool.space for this address.
              </p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>TXID</th>
                      <th>Amount (BTC)</th>
                      <th>Fee (sat/vB)</th>
                      <th>I / O</th>
                      <th>Status</th>
                      <th>Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {analysis.recent_transactions.map((tx) => (
                      <tr key={tx.txid}>
                        <td className="mono">
                          <Link to={`/transactions/${tx.txid}`} style={{ color: "#60A5FA" }}>
                            {shortenHash(tx.txid, 10, 8)}
                          </Link>
                        </td>
                        <td className="mono">{formatBTC(tx.amount_btc, 6)}</td>
                        <td className="mono">{tx.fee_rate_sat_vb}</td>
                        <td className="mono">
                          {tx.input_count} / {tx.output_count}
                        </td>
                        <td>
                          <span className={`badge ${tx.confirmed ? "badge-success" : "badge-info"}`}>
                            {tx.confirmed ? "Confirmed" : "Mempool"}
                          </span>
                        </td>
                        <td style={{ color: "#94A3B8", fontSize: "0.8rem" }}>
                          {formatDateTime(tx.timestamp)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </>
  );
}

import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { RefreshCw, Search } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import { PredictionBadge, RiskBadge } from "../components/Badges";
import { EmptyState, ErrorBanner, LoadingState } from "../components/UIStates";
import { formatBTC, formatDateTime, shortenHash } from "../utils/formatters";

export default function TransactionsPage() {
  const { addToast } = useToast();
  const navigate = useNavigate();

  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [riskFilter, setRiskFilter] = useState("All");
  const [predictionFilter, setPredictionFilter] = useState("All");
  const [searchInput, setSearchInput] = useState("");
  const [lookupTxid, setLookupTxid] = useState("");
  const [loading, setLoading] = useState(true);
  const [collecting, setCollecting] = useState(false);
  const [error, setError] = useState("");

  const fetchHistory = useCallback(async () => {
    setError("");
    try {
      const res = await api.get("/api/transactions/history", {
        params: {
          page,
          page_size: 15,
          risk_level: riskFilter,
          prediction: predictionFilter,
          search: searchInput.trim() || undefined,
        },
      });
      setItems(res.data.items || []);
      setTotal(res.data.total || 0);
      setTotalPages(res.data.total_pages || 1);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load transaction history."));
    } finally {
      setLoading(false);
    }
  }, [page, riskFilter, predictionFilter, searchInput]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  useEffect(() => {
    const pollMs = Number(import.meta.env.VITE_POLL_INTERVAL_MS || 20000);
    const timer = setInterval(fetchHistory, pollMs);
    return () => clearInterval(timer);
  }, [fetchHistory]);

  const handleCollect = async () => {
    setCollecting(true);
    try {
      const res = await api.get("/api/transactions/live", { params: { limit: 10 } });
      addToast(
        `Fetched ${res.data.fetched_count} live transactions (${res.data.inserted_count} newly stored).`,
        "success"
      );
      setPage(1);
      await fetchHistory();
    } catch (err) {
      addToast(extractErrorMessage(err, "Live collection failed."), "error");
    } finally {
      setCollecting(false);
    }
  };

  const handleDirectLookup = (e) => {
    e.preventDefault();
    const cleaned = lookupTxid.trim();
    if (!/^[0-9a-fA-F]{64}$/.test(cleaned)) {
      addToast("Enter a valid 64-character hexadecimal Bitcoin TXID.", "error");
      return;
    }
    navigate(`/transactions/${cleaned}`);
  };

  return (
    <>
      <div className="card">
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: 12,
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <form
            onSubmit={handleDirectLookup}
            style={{ display: "flex", gap: 8, flex: "1 1 360px", maxWidth: 620 }}
          >
            <input
              type="text"
              className="input mono"
              placeholder="Inspect any 64-char Bitcoin TXID directly via Mempool.space..."
              value={lookupTxid}
              onChange={(e) => setLookupTxid(e.target.value)}
            />
            <button type="submit" className="btn btn-primary">
              <Search size={16} />
              Inspect TXID
            </button>
          </form>

          <button className="btn btn-btc" onClick={handleCollect} disabled={collecting}>
            <RefreshCw size={16} />
            {collecting ? "Fetching..." : "Fetch Live Mempool"}
          </button>
        </div>
      </div>

      <div className="card">
        <div className="card-header" style={{ flexWrap: "wrap" }}>
          <div className="card-title">Stored Bitcoin Transactions ({total})</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
            <input
              type="text"
              className="input"
              style={{ width: 220 }}
              placeholder="Filter stored TXID..."
              value={searchInput}
              onChange={(e) => {
                setPage(1);
                setSearchInput(e.target.value);
              }}
            />
            <select
              className="select"
              style={{ width: 150 }}
              value={riskFilter}
              onChange={(e) => {
                setPage(1);
                setRiskFilter(e.target.value);
              }}
            >
              <option value="All">All Risk Levels</option>
              <option value="Low">Low Risk</option>
              <option value="Medium">Medium Risk</option>
              <option value="High">High Risk</option>
            </select>
            <select
              className="select"
              style={{ width: 150 }}
              value={predictionFilter}
              onChange={(e) => {
                setPage(1);
                setPredictionFilter(e.target.value);
              }}
            >
              <option value="All">All Predictions</option>
              <option value="Normal">Normal</option>
              <option value="Anomaly">Anomaly</option>
            </select>
          </div>
        </div>

        <ErrorBanner message={error} onRetry={fetchHistory} />

        {loading ? (
          <LoadingState message="Loading transaction records..." />
        ) : items.length === 0 ? (
          <EmptyState
            title="No matching transactions"
            description="Click 'Fetch Live Mempool' or clear your filters."
          />
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>TXID</th>
                    <th>Amount (BTC)</th>
                    <th>Fee (sat/vB)</th>
                    <th>vSize</th>
                    <th>Inputs / Outputs</th>
                    <th>Status</th>
                    <th>Prediction</th>
                    <th>Risk Score</th>
                    <th>Collected</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((tx) => (
                    <tr key={tx.txid}>
                      <td className="mono">
                        <Link to={`/transactions/${tx.txid}`} style={{ color: "#60A5FA" }}>
                          {shortenHash(tx.txid, 10, 8)}
                        </Link>
                      </td>
                      <td className="mono">{formatBTC(tx.amount_btc, 6)}</td>
                      <td className="mono">{tx.fee_rate_sat_vb}</td>
                      <td className="mono">{tx.vsize} vB</td>
                      <td className="mono">
                        {tx.input_count} / {tx.output_count}
                      </td>
                      <td>
                        <span className={`badge ${tx.confirmed ? "badge-success" : "badge-info"}`}>
                          {tx.confirmed ? "Confirmed" : "Mempool"}
                        </span>
                      </td>
                      <td>
                        <PredictionBadge prediction={tx.prediction} />
                      </td>
                      <td>
                        <RiskBadge level={tx.risk_level} score={tx.risk_score} />
                      </td>
                      <td style={{ color: "#94A3B8", fontSize: "0.8rem" }}>
                        {formatDateTime(tx.collected_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginTop: 16,
              }}
            >
              <span style={{ fontSize: "0.84rem", color: "#94A3B8" }}>
                Page {page} of {totalPages}
              </span>
              <div style={{ display: "flex", gap: 8 }}>
                <button
                  className="btn btn-secondary btn-sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </button>
                <button
                  className="btn btn-secondary btn-sm"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </>
  );
}

import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, ShieldAlert } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { PredictionBadge, RiskBadge } from "../components/Badges";
import { EducationalDisclaimer, ErrorBanner, LoadingState } from "../components/UIStates";
import { formatBTC, formatDateTime, formatSatoshis } from "../utils/formatters";

export default function TransactionDetailPage() {
  const { txid } = useParams();
  const [tx, setTx] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const loadTx = async () => {
      setLoading(true);
      setError("");
      try {
        const res = await api.get(`/api/transactions/${txid}`);
        if (active) setTx(res.data);
      } catch (err) {
        if (active) setError(extractErrorMessage(err, "Unable to retrieve transaction details."));
      } finally {
        if (active) setLoading(false);
      }
    };
    loadTx();
    return () => {
      active = false;
    };
  }, [txid]);

  if (loading) return <LoadingState message="Fetching Bitcoin transaction details..." />;

  return (
    <>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
        <Link to="/transactions" className="btn btn-secondary btn-sm">
          <ArrowLeft size={16} />
          Back to Transactions
        </Link>
        {tx && (
          <a
            href={`https://mempool.space/tx/${tx.txid}`}
            target="_blank"
            rel="noreferrer"
            className="btn btn-secondary btn-sm"
          >
            View on Mempool.space
            <ExternalLink size={14} />
          </a>
        )}
      </div>

      <ErrorBanner message={error} />

      {tx && (
        <>
          <EducationalDisclaimer />

          <div className="card">
            <div className="card-header" style={{ flexWrap: "wrap" }}>
              <div>
                <div style={{ fontSize: "0.78rem", color: "#94A3B8", marginBottom: 4 }}>
                  Transaction Hash (TXID)
                </div>
                <div className="mono" style={{ wordBreak: "break-all", fontSize: "0.95rem" }}>
                  {tx.txid}
                </div>
              </div>
              <div style={{ display: "flex", gap: 10 }}>
                <PredictionBadge prediction={tx.prediction} />
                <RiskBadge level={tx.risk_level} score={tx.risk_score} />
              </div>
            </div>

            <div className="grid-kpi" style={{ marginTop: 12 }}>
              <div>
                <div className="stat-top">Amount</div>
                <div style={{ fontSize: "1.2rem", fontWeight: 700, marginTop: 4 }} className="mono">
                  {formatBTC(tx.amount_btc, 8)}
                </div>
                <div className="stat-sub">{formatSatoshis(tx.amount_satoshis)}</div>
              </div>
              <div>
                <div className="stat-top">Fee & Fee Rate</div>
                <div style={{ fontSize: "1.2rem", fontWeight: 700, marginTop: 4 }} className="mono">
                  {tx.fee_rate_sat_vb} sat/vB
                </div>
                <div className="stat-sub">{formatSatoshis(tx.fee_satoshis)}</div>
              </div>
              <div>
                <div className="stat-top">Virtual Size / I/O</div>
                <div style={{ fontSize: "1.2rem", fontWeight: 700, marginTop: 4 }} className="mono">
                  {tx.vsize} vB
                </div>
                <div className="stat-sub">
                  {tx.input_count} Inputs · {tx.output_count} Outputs
                </div>
              </div>
              <div>
                <div className="stat-top">Confirmation Status</div>
                <div style={{ fontSize: "1.05rem", fontWeight: 700, marginTop: 4 }}>
                  {tx.status}
                </div>
                <div className="stat-sub">
                  {tx.block_height ? `Block #${tx.block_height}` : formatDateTime(tx.collected_at)}
                </div>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <div className="card-title">
                <ShieldAlert size={18} color="#F59E0B" />
                Explainable AI & Risk Assessment (Anomaly Score: {tx.anomaly_score})
              </div>
            </div>
            <ul style={{ paddingLeft: 20, display: "flex", flexDirection: "column", gap: 8, color: "#CBD5E1" }}>
              {(tx.risk_reasons || []).map((reason, idx) => (
                <li key={idx}>{reason}</li>
              ))}
            </ul>
          </div>

          <div className="grid-2">
            <div className="card">
              <div className="card-header">
                <div className="card-title">Inputs Summary (Top {tx.inputs_summary?.length || 0})</div>
              </div>
              {(tx.inputs_summary || []).length === 0 ? (
                <p style={{ color: "#94A3B8", fontSize: "0.86rem" }}>
                  Input address details were not expanded for this mempool summary record.
                </p>
              ) : (
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Address</th>
                        <th>Value</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tx.inputs_summary.map((inp, idx) => (
                        <tr key={idx}>
                          <td className="mono" style={{ fontSize: "0.78rem" }}>{inp.address}</td>
                          <td className="mono">{formatSatoshis(inp.value_satoshis)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <div className="card-title">Outputs Summary (Top {tx.outputs_summary?.length || 0})</div>
              </div>
              {(tx.outputs_summary || []).length === 0 ? (
                <p style={{ color: "#94A3B8", fontSize: "0.86rem" }}>
                  Output address details were not expanded for this mempool summary record.
                </p>
              ) : (
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Address</th>
                        <th>Value</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tx.outputs_summary.map((out, idx) => (
                        <tr key={idx}>
                          <td className="mono" style={{ fontSize: "0.78rem" }}>{out.address}</td>
                          <td className="mono">{formatSatoshis(out.value_satoshis)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </>
  );
}

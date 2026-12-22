import React, { useCallback, useEffect, useState } from "react";
import { BrainCircuit, CheckCircle2, Play, Sparkles } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import { PredictionBadge, RiskBadge } from "../components/Badges";
import { EducationalDisclaimer, ErrorBanner, LoadingState } from "../components/UIStates";
import { formatDateTime } from "../utils/formatters";

export default function AIAnalysisPage() {
  const { addToast } = useToast();
  const [status, setStatus] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState(false);
  const [predicting, setPredicting] = useState(false);
  const [error, setError] = useState("");

  const [trainForm, setTrainForm] = useState({
    dataset_source: "hybrid",
    contamination: 0.08,
    n_estimators: 150,
    use_database_history: true,
  });

  const [predictForm, setPredictForm] = useState({
    amount_btc: "2.5",
    fee_satoshis: "4500",
    vsize: "225",
    input_count: "2",
    output_count: "2",
    tx_age_seconds: "",
    address_tx_count: "",
  });
  const [predictionResult, setPredictionResult] = useState(null);

  const loadAIState = useCallback(async () => {
    setError("");
    try {
      const [statusRes, metricsRes] = await Promise.all([
        api.get("/api/ai/status"),
        api.get("/api/ai/metrics"),
      ]);
      setStatus(statusRes.data);
      setMetrics(metricsRes.data);
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to fetch AI model state."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAIState();
  }, [loadAIState]);

  const handleTrain = async (e) => {
    e.preventDefault();
    setTraining(true);
    setError("");
    try {
      const res = await api.post("/api/ai/train", {
        dataset_source: trainForm.dataset_source,
        contamination: Number(trainForm.contamination),
        n_estimators: Number(trainForm.n_estimators),
        use_database_history: trainForm.use_database_history,
      });
      setStatus(res.data.status);
      setMetrics(res.data.metrics);
      addToast("Isolation Forest trained and persisted with Joblib.", "success");
    } catch (err) {
      const msg = extractErrorMessage(err, "Training failed.");
      setError(msg);
      addToast(msg, "error");
    } finally {
      setTraining(false);
    }
  };

  const handlePredict = async (e) => {
    e.preventDefault();
    setPredicting(true);
    setError("");
    try {
      const payload = {
        amount_btc: Number(predictForm.amount_btc),
        fee_satoshis: Number(predictForm.fee_satoshis),
        vsize: Number(predictForm.vsize),
        input_count: Number(predictForm.input_count),
        output_count: Number(predictForm.output_count),
        tx_age_seconds: predictForm.tx_age_seconds ? Number(predictForm.tx_age_seconds) : null,
        address_tx_count: predictForm.address_tx_count ? Number(predictForm.address_tx_count) : null,
      };
      const res = await api.post("/api/ai/predict", payload);
      setPredictionResult(res.data);
      addToast("Transaction anomaly prediction completed.", "info");
    } catch (err) {
      addToast(extractErrorMessage(err, "Prediction failed."), "error");
    } finally {
      setPredicting(false);
    }
  };

  if (loading) return <LoadingState message="Loading Isolation Forest engine status..." />;

  const cm = metrics?.confusion_matrix;

  return (
    <>
      <EducationalDisclaimer text="Unsupervised Isolation Forest predictions identify statistical deviations in fee rate, value, size, and UTXO structure. Predictions do not constitute proof of fraud or illicit activity." />
      <ErrorBanner message={error} onRetry={loadAIState} />

      <div className="grid-2">
        {/* Training Card */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <BrainCircuit size={19} color="#3B82F6" />
              Isolation Forest Model Status & Training
            </div>
            <span className={`badge ${status?.model_loaded ? "badge-success" : "badge-warning"}`}>
              {status?.model_loaded ? "Model Ready" : "Fallback Active"}
            </span>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 18, fontSize: "0.86rem" }}>
            <div>
              <span style={{ color: "#94A3B8" }}>Training Samples:</span>{" "}
              <strong>{status?.training_samples ?? 0}</strong>
            </div>
            <div>
              <span style={{ color: "#94A3B8" }}>Min Required:</span>{" "}
              <strong>{status?.minimum_samples_required ?? 30}</strong>
            </div>
            <div>
              <span style={{ color: "#94A3B8" }}>Source:</span>{" "}
              <span>{status?.dataset_source || "Not trained yet"}</span>
            </div>
            <div>
              <span style={{ color: "#94A3B8" }}>Last Trained:</span>{" "}
              <span>{formatDateTime(status?.trained_at)}</span>
            </div>
          </div>

          <form onSubmit={handleTrain} style={{ display: "flex", flexDirection: "column", gap: 13 }}>
            <div className="form-group">
              <label className="form-label">Training Dataset Mode</label>
              <select
                className="select"
                value={trainForm.dataset_source}
                onChange={(e) => setTrainForm({ ...trainForm, dataset_source: e.target.value })}
              >
                <option value="hybrid">Hybrid (Benchmark Dataset + MongoDB History)</option>
                <option value="benchmark">Labelled Benchmark Dataset Only</option>
                <option value="database">MongoDB Collected Transactions Only (min 30)</option>
              </select>
            </div>

            <div className="grid-2">
              <div className="form-group">
                <label className="form-label">Contamination (0.01 - 0.30)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  max="0.30"
                  className="input"
                  value={trainForm.contamination}
                  onChange={(e) => setTrainForm({ ...trainForm, contamination: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Estimators (Trees)</label>
                <input
                  type="number"
                  min="50"
                  max="500"
                  step="10"
                  className="input"
                  value={trainForm.n_estimators}
                  onChange={(e) => setTrainForm({ ...trainForm, n_estimators: e.target.value })}
                />
              </div>
            </div>

            <button type="submit" className="btn btn-primary" disabled={training}>
              <Play size={16} />
              {training ? "Training Isolation Forest..." : "Train & Save Model (Joblib)"}
            </button>
          </form>
        </div>

        {/* Metrics Card */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <CheckCircle2 size={19} color="#22C55E" />
              Held-Out Test Evaluation Metrics
            </div>
          </div>

          {!metrics?.available ? (
            <p style={{ color: "#94A3B8", fontSize: "0.9rem" }}>
              Train the Isolation Forest model to compute precision, recall, F1-score, and the confusion matrix on the separated test split.
            </p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <div style={{ fontSize: "0.82rem", color: "#94A3B8" }}>
                <strong>Evaluation Mode:</strong> {metrics.evaluation_type} ({metrics.test_samples} held-out samples)
              </div>

              <div className="grid-kpi" style={{ gridTemplateColumns: "repeat(4, 1fr)" }}>
                <div>
                  <div className="stat-top">Precision</div>
                  <div style={{ fontSize: "1.25rem", fontWeight: 700, marginTop: 4 }}>
                    {metrics.precision !== null ? `${(metrics.precision * 100).toFixed(1)}%` : "N/A"}
                  </div>
                </div>
                <div>
                  <div className="stat-top">Recall</div>
                  <div style={{ fontSize: "1.25rem", fontWeight: 700, marginTop: 4 }}>
                    {metrics.recall !== null ? `${(metrics.recall * 100).toFixed(1)}%` : "N/A"}
                  </div>
                </div>
                <div>
                  <div className="stat-top">F1-Score</div>
                  <div style={{ fontSize: "1.25rem", fontWeight: 700, marginTop: 4 }}>
                    {metrics.f1_score !== null ? `${(metrics.f1_score * 100).toFixed(1)}%` : "N/A"}
                  </div>
                </div>
                <div>
                  <div className="stat-top">Accuracy</div>
                  <div style={{ fontSize: "1.25rem", fontWeight: 700, marginTop: 4 }}>
                    {metrics.accuracy !== null ? `${(metrics.accuracy * 100).toFixed(1)}%` : "N/A"}
                  </div>
                </div>
              </div>

              {cm && (
                <div>
                  <div style={{ fontSize: "0.84rem", fontWeight: 600, marginBottom: 8 }}>Confusion Matrix</div>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Actual \ Predicted</th>
                          <th>Normal (0)</th>
                          <th>Anomaly (1)</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <td><strong>Normal (0)</strong></td>
                          <td className="mono" style={{ color: "#22C55E" }}>TN: {cm[0][0]}</td>
                          <td className="mono" style={{ color: "#F59E0B" }}>FP: {cm[0][1]}</td>
                        </tr>
                        <tr>
                          <td><strong>Anomaly (1)</strong></td>
                          <td className="mono" style={{ color: "#EF4444" }}>FN: {cm[1][0]}</td>
                          <td className="mono" style={{ color: "#22C55E" }}>TP: {cm[1][1]}</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              <p style={{ fontSize: "0.78rem", color: "#94A3B8" }}>{metrics.notes}</p>
            </div>
          )}
        </div>
      </div>

      {/* Interactive Prediction Simulator */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Sparkles size={18} color="#F7931A" />
            Test Custom Transaction Feature Prediction & Risk Scoring
          </div>
        </div>

        <form onSubmit={handlePredict} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="grid-kpi">
            <div className="form-group">
              <label className="form-label">Amount (BTC)</label>
              <input
                type="number"
                step="0.0001"
                min="0"
                className="input"
                value={predictForm.amount_btc}
                onChange={(e) => setPredictForm({ ...predictForm, amount_btc: e.target.value })}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label">Fee (Satoshis)</label>
              <input
                type="number"
                min="0"
                className="input"
                value={predictForm.fee_satoshis}
                onChange={(e) => setPredictForm({ ...predictForm, fee_satoshis: e.target.value })}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label">Virtual Size (vBytes)</label>
              <input
                type="number"
                min="1"
                className="input"
                value={predictForm.vsize}
                onChange={(e) => setPredictForm({ ...predictForm, vsize: e.target.value })}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label">Input Count</label>
              <input
                type="number"
                min="1"
                className="input"
                value={predictForm.input_count}
                onChange={(e) => setPredictForm({ ...predictForm, input_count: e.target.value })}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label">Output Count</label>
              <input
                type="number"
                min="1"
                className="input"
                value={predictForm.output_count}
                onChange={(e) => setPredictForm({ ...predictForm, output_count: e.target.value })}
                required
              />
            </div>
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <button type="submit" className="btn btn-btc" disabled={predicting}>
              {predicting ? "Analyzing..." : "Run Anomaly & Risk Scoring"}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() =>
                setPredictForm({
                  amount_btc: "65.5",
                  fee_satoshis: "820000",
                  vsize: "3100",
                  input_count: "42",
                  output_count: "2",
                  tx_age_seconds: "",
                  address_tx_count: "850",
                })
              }
            >
              Load High-Complexity Sample
            </button>
          </div>
        </form>

        {predictionResult && (
          <div
            style={{
              marginTop: 18,
              padding: 16,
              borderRadius: 10,
              background: "#0B1322",
              border: "1px solid rgba(148,163,184,0.16)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 10 }}>
              <PredictionBadge prediction={predictionResult.prediction} />
              <RiskBadge level={predictionResult.risk_level} score={predictionResult.risk_score} />
              <span className="badge badge-info">
                Anomaly Score: {predictionResult.anomaly_score}
              </span>
              {predictionResult.used_fallback && (
                <span className="badge badge-warning">Fallback Heuristic Used</span>
              )}
            </div>
            <ul style={{ paddingLeft: 18, color: "#CBD5E1", fontSize: "0.88rem", display: "flex", flexDirection: "column", gap: 4 }}>
              {predictionResult.risk_reasons.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </>
  );
}

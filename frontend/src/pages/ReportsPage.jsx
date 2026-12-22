import React, { useState } from "react";
import { FileDown, FileSpreadsheet, FileText } from "lucide-react";
import { downloadReportFile, extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import { EducationalDisclaimer } from "../components/UIStates";

export default function ReportsPage() {
  const { addToast } = useToast();
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [riskLevel, setRiskLevel] = useState("All");
  const [alertStatus, setAlertStatus] = useState("All");
  const [downloading, setDownloading] = useState("");

  const handleDownload = async (type) => {
    setDownloading(type);
    try {
      const commonDates = {
        start_date: startDate || undefined,
        end_date: endDate || undefined,
      };
      if (type === "tx_csv") {
        await downloadReportFile(
          "/api/reports/transactions/csv",
          { ...commonDates, risk_level: riskLevel },
          "bitguard_transactions_report.csv"
        );
      } else if (type === "tx_pdf") {
        await downloadReportFile(
          "/api/reports/transactions/pdf",
          { ...commonDates, risk_level: riskLevel },
          "bitguard_transactions_report.pdf"
        );
      } else {
        await downloadReportFile(
          "/api/reports/alerts/pdf",
          { ...commonDates, status: alertStatus },
          "bitguard_alerts_report.pdf"
        );
      }
      addToast("Report downloaded successfully.", "success");
    } catch (err) {
      addToast(extractErrorMessage(err, "Report download failed."), "error");
    } finally {
      setDownloading("");
    }
  };

  return (
    <>
      <EducationalDisclaimer />

      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <FileDown size={18} color="#3B82F6" />
            Report Filters
          </div>
        </div>
        <div className="grid-kpi">
          <div className="form-group">
            <label className="form-label">Start Date (UTC)</label>
            <input
              type="date"
              className="input"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">End Date (UTC)</label>
            <input
              type="date"
              className="input"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Transaction Risk Filter</label>
            <select
              className="select"
              value={riskLevel}
              onChange={(e) => setRiskLevel(e.target.value)}
            >
              <option value="All">All Risk Levels</option>
              <option value="Low">Low Risk</option>
              <option value="Medium">Medium Risk</option>
              <option value="High">High Risk</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Alert Status Filter</label>
            <select
              className="select"
              value={alertStatus}
              onChange={(e) => setAlertStatus(e.target.value)}
            >
              <option value="All">All Statuses</option>
              <option value="Open">Open</option>
              <option value="Acknowledged">Acknowledged</option>
              <option value="Resolved">Resolved</option>
            </select>
          </div>
        </div>
      </div>

      <div className="grid-3">
        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 16 }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
              <FileSpreadsheet size={22} color="#22C55E" />
              <h3>Transaction History (CSV)</h3>
            </div>
            <p style={{ fontSize: "0.86rem", color: "#94A3B8", lineHeight: 1.5 }}>
              Export collected transaction features, satoshi amounts, fee rates, AI predictions, and risk scores for spreadsheet or Python analysis.
            </p>
          </div>
          <button
            className="btn btn-primary"
            disabled={downloading === "tx_csv"}
            onClick={() => handleDownload("tx_csv")}
          >
            {downloading === "tx_csv" ? "Generating CSV..." : "Download CSV Report"}
          </button>
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 16 }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
              <FileText size={22} color="#F7931A" />
              <h3>Risk Analysis Report (PDF)</h3>
            </div>
            <p style={{ fontSize: "0.86rem", color: "#94A3B8", lineHeight: 1.5 }}>
              Generate a presentation-ready PDF containing summary metrics, anomaly counts, and filtered Bitcoin transaction tables.
            </p>
          </div>
          <button
            className="btn btn-btc"
            disabled={downloading === "tx_pdf"}
            onClick={() => handleDownload("tx_pdf")}
          >
            {downloading === "tx_pdf" ? "Generating PDF..." : "Download Transaction PDF"}
          </button>
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 16 }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
              <FileText size={22} color="#EF4444" />
              <h3>Alert Audit Report (PDF)</h3>
            </div>
            <p style={{ fontSize: "0.86rem", color: "#94A3B8", lineHeight: 1.5 }}>
              Export generated anomaly alerts, detection explanations, risk scores, and analyst triage status for academic review.
            </p>
          </div>
          <button
            className="btn btn-secondary"
            disabled={downloading === "alert_pdf"}
            onClick={() => handleDownload("alert_pdf")}
          >
            {downloading === "alert_pdf" ? "Generating PDF..." : "Download Alerts PDF"}
          </button>
        </div>
      </div>
    </>
  );
}

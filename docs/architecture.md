# System Architecture & Diagrams – BitGuard AI

## 1. High-Level System Architecture

```mermaid
flowchart LR
    User["Analyst Browser (React + Vite)"] -->|HTTPS / JWT| API["FastAPI REST Backend"]
    API -->|Auth & Queries| DB[("MongoDB Atlas / Local")]
    API -->|Public REST + Backoff| Mempool["Mempool.space Public API"]
    API --> Pre["Data Preprocessor (Module 4)"]
    Pre --> ML["Isolation Forest (Joblib Pipeline)"]
    ML --> Risk["Risk Scoring Engine (Module 6)"]
    Risk --> Alerts["Alert Generator (Module 8)"]
    Alerts --> DB
    API --> Reports["CSV / ReportLab PDF Generator"]
```

## 2. UML Use-Case Diagram

```mermaid
flowchart LR
    Analyst(["Security Analyst / Admin"])
    MempoolSys(["Mempool.space API"])

    Analyst --> UC1["Register & Sign In (JWT)"]
    Analyst --> UC2["Collect & Monitor Live Transactions"]
    Analyst --> UC3["Inspect Transaction Details"]
    Analyst --> UC4["Train & Evaluate Isolation Forest"]
    Analyst --> UC5["Analyze Public Wallet Address"]
    Analyst --> UC6["Triage Alerts (Acknowledge / Resolve)"]
    Analyst --> UC7["Download CSV & PDF Reports"]
    Analyst --> UC8["Configure Risk Thresholds"]

    UC2 --> MempoolSys
    UC3 --> MempoolSys
    UC5 --> MempoolSys
```

## 3. Transaction Ingestion Activity Diagram

```mermaid
flowchart TD
    Start(["Trigger Collection"]) --> Fetch["GET /mempool/recent from Mempool.space"]
    Fetch --> CheckDup{"TXID already in MongoDB?"}
    CheckDup -- Yes --> Skip["Increment Duplicate Counter"]
    CheckDup -- No --> Enrich["GET /tx/{txid} & Normalize Satoshis"]
    Enrich --> Extract["Extract & Validate 9 Features"]
    Extract --> Predict["Isolation Forest (or Fallback Heuristic)"]
    Predict --> Risk["Compute Explainable Risk Score (0-100)"]
    Risk --> SaveTx["Insert into transactions collection"]
    SaveTx --> CheckAlert{"Risk >= Threshold OR Anomaly?"}
    CheckAlert -- Yes --> SaveAlert["Insert Unique Alert into alerts"]
    CheckAlert -- No --> Done(["Log Run in collection_logs"])
    SaveAlert --> Done
    Skip --> Done
```

## 4. Data-Flow Diagram (Level 1)

```mermaid
flowchart TD
    ExtAPI["Mempool.space Public REST API"] -->|"Raw JSON (vin, vout, fee, vsize)"| P1["1.0 Collector & Normalizer"]
    P1 -->|"Integer Satoshis & Metadata"| P2["2.0 Feature Preprocessor"]
    P2 -->|"Imputed & Scaled Vector"| P3["3.0 Isolation Forest + Risk Engine"]
    P3 -->|"Scored Document"| D1[("transactions")]
    P3 -->|"Flagged Event"| P4["4.0 Alert Manager"]
    P4 --> D2[("alerts")]
    D1 --> P5["5.0 Analytics & Report Generator"]
    D2 --> P5
    P5 -->|"Charts, CSV, PDF"| UI["React Analytics Dashboard"]
```

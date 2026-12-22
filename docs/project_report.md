# BitGuard AI – Complete B.Tech Information Technology Mini-Project Documentation

---

## 1. Title Page

**BITGUARD AI – AI-POWERED MONITORING AND ANALYSIS OF BITCOIN TRANSACTION TRAFFIC**

A Mini-Project Report Submitted in Partial Fulfillment of the Requirements for the Degree of **Bachelor of Technology in Information Technology**

- **Submitted By:** `[Student Name(s) & Roll Number(s)]`
- **Under the Guidance of:** `[Guide Name & Designation]`
- **Department:** Department of Information Technology
- **Institution:** `[College / University Name]`
- **Academic Year:** `[2026–2027]`

---

## 2. Certificate (Placeholder)

> *Insert signed institutional project completion certificate here.*
>
> This is to certify that the mini-project entitled **"BitGuard AI – AI-Powered Monitoring and Analysis of Bitcoin Transaction Traffic"** is a bona fide record of work carried out by `[Student Name(s)]` under the supervision of `[Guide Name]` in the Department of Information Technology.

---

## 3. Declaration (Placeholder)

> *Insert signed student declaration here.*
>
> I/We hereby declare that the project work entitled **"BitGuard AI – AI-Powered Monitoring and Analysis of Bitcoin Transaction Traffic"** is an original work carried out for academic evaluation. All external public APIs and open-source libraries are duly acknowledged.

---

## 4. Acknowledgement

I/We express sincere gratitude to our project guide, Head of Department, faculty members of the Department of Information Technology, and peers for their technical guidance and encouragement throughout the development of **BitGuard AI**.

---

## 5. Abstract

Public Bitcoin blockchain ledgers process hundreds of thousands of transactions daily, creating vast volumes of transparent yet complex UTXO (Unspent Transaction Output) traffic. Manual inspection of mempool streams is impractical for identifying unusual fee spikes, heavy UTXO consolidations, or high-fan-out batching events. **BitGuard AI** is a web-based educational monitoring and analytics platform built with **React.js**, **FastAPI**, **MongoDB**, and **Scikit-learn (Isolation Forest)**. The system ingests public mempool transactions from the **Mempool.space REST API**, extracts and validates transaction features using integer satoshis as the precision source of truth, detects statistical outliers with a Joblib-persisted Isolation Forest pipeline, computes an explainable 0–100 risk score, supports public wallet inspection, manages deduplicated alerts, and generates downloadable CSV and PDF reports. Importantly, BitGuard AI operates strictly as an educational anomaly-monitoring system and never claims that statistical anomalies represent verified fraud or criminal activity.

---

## 6. Introduction

Bitcoin operates as a decentralized public ledger where transaction metadata—inputs, outputs, virtual size (vBytes), fees, and confirmation status—is openly verifiable. While transparency enables public auditing, raw hexadecimal transactions and high-velocity mempool feeds are difficult to interpret manually. BitGuard AI bridges this gap by combining automated public API collection, statistical machine learning, explainable risk scoring, and an interactive dark-themed analytics dashboard.

---

## 7. Problem Statement

Analysts and students studying blockchain traffic lack a unified, beginner-friendly, end-to-end tool that:
1. Collects live public Bitcoin mempool data reliably with rate-limit and timeout protection.
2. Stores historical transaction metrics without floating-point rounding errors or duplicate entries.
3. Applies unsupervised anomaly detection (when labelled fraud datasets are unavailable) with explainable scoring rather than opaque black-box outputs.
4. Prevents false-positive labeling of large legitimate transfers solely based on BTC amount.

---

## 8. Existing System

Existing public block explorers (e.g., Mempool.space web interface, Blockchain.com explorer) excel at inspecting individual blocks or transactions one at a time, but they do not provide:
- Automated local/cloud historical archiving with custom anomaly detection.
- Configurable multi-factor risk scoring with analyst triage workflows.
- Downloadable academic/audit PDF and CSV reporting for filtered time windows.

---

## 9. Proposed System

BitGuard AI provides a modular 10-module web platform:
1. **Authentication:** JWT-protected API & React routes with `bcrypt` password hashing.
2. **Bitcoin Data Collection:** Mempool.space REST integration with retries, backoff, rate-limit handling, and duplicate checks.
3. **Transaction Monitoring:** Live feed polling, TXID search, filtering, and pagination.
4. **Data Preprocessing:** Integer-satoshi normalization, feature validation, missing-value preservation, and scaling.
5. **AI Anomaly Detection:** Scikit-learn `IsolationForest` with Joblib persistence, held-out evaluation, and deterministic fallback.
6. **Risk Scoring:** Configurable 0–100 multi-factor scoring with human-readable explanations.
7. **Wallet Analysis:** Base58Check/Bech32/Bech32m address validation and public ledger activity visualization.
8. **Alert Management:** Deduplicated alerts with Open/Acknowledged/Resolved audit tracking.
9. **Analytics Dashboard:** Live MongoDB-backed KPIs and interactive Chart.js visualizations.
10. **Report Generation:** Filtered CSV and ReportLab PDF exports.

---

## 10. Objectives

- Collect and persist public Bitcoin transaction metrics from Mempool.space safely.
- Engineer reliable numerical features without assuming missing blockchain attributes are zero.
- Train and evaluate an unsupervised Isolation Forest anomaly detector with strict train/test separation.
- Provide explainable risk scoring and public wallet inspection without compromising user privacy or requesting keys.
- Deliver a responsive dark-mode dashboard and exportable reports suitable for B.Tech demonstration.

---

## 11. Scope

- Covers public Bitcoin **mainnet** transaction and address statistics available via Mempool.space.
- Intended for educational monitoring, research, and mini-project evaluation.
- Explicitly **excludes** real-world identity attribution, private key handling, wallet custody, or legal/criminal classification.

---

## 12. Hardware Requirements

- **Processor:** Intel Core i3 / AMD Ryzen 3 or higher (Dual-core 2.0 GHz+)
- **RAM:** 8 GB minimum (16 GB recommended)
- **Storage:** 2 GB free disk space
- **Network:** Active internet connection for Mempool.space REST API & MongoDB Atlas

---

## 13. Software Requirements

- **OS:** Windows 10 / Windows 11
- **Backend Runtime:** Python 3.12+ (tested on Python 3.14.3)
- **Frontend Runtime:** Node.js 18+ & npm (tested on Node v24.16.0)
- **Database:** MongoDB Atlas or local MongoDB Community Server
- **IDE:** Visual Studio Code / Cursor AI
- **Browser:** Chrome, Edge, or Firefox

---

## 14. System Architecture
*(See [architecture.md](architecture.md) for rendered Mermaid architecture diagram.)*

---

## 15. UML Use-Case Diagram
*(See [architecture.md](architecture.md) Section 2.)*

---

## 16. Activity Diagram
*(See [architecture.md](architecture.md) Section 3.)*

---

## 17. Data-Flow Diagram
*(See [architecture.md](architecture.md) Section 4.)*

---

## 18. Database Design
*(See [database_design.md](database_design.md) for all 7 MongoDB collections, unique indexes, and satoshi schema details.)*

---

## 19. Module Descriptions

1. **Module 1 (User Authentication):** Implemented in `app/routes/auth.py`, `app/services/auth_service.py`, and `app/utils/security.py`. Uses `bcrypt` (12 salt rounds) and HS256 JWT tokens.
2. **Module 2 (Bitcoin Data Collection):** Implemented in `app/services/mempool_service.py` and `collector_service.py`. Handles timeouts, HTTP 429 `Retry-After`, exponential backoff, and unique `txid` deduplication.
3. **Module 3 (Transaction Monitoring):** Implemented in `app/routes/transactions.py` and `TransactionsPage.jsx` / `TransactionDetailPage.jsx`.
4. **Module 4 (Data Preprocessing):** Implemented in `app/ml/preprocessor.py`. Extracts 9 numerical features, validates bounds, preserves missing optional metadata as `None`/`NaN`, and scales with `StandardScaler`.
5. **Module 5 (AI Anomaly Detection):** Implemented in `app/ml/detector.py` and `dataset.py`. Trains `IsolationForest` inside a Scikit-learn `Pipeline` (`SimpleImputer` + `StandardScaler` + `IsolationForest`) and persists via `joblib`.
6. **Module 6 (Risk Scoring):** Implemented in `app/services/risk_service.py`. Combines AI anomaly score (0–45 pts), fee rate (0–20 pts), UTXO structural I/O complexity (0–20 pts), capped BTC value context (0–12 pts), and address activity (0–10 pts).
7. **Module 7 (Wallet Analysis):** Implemented in `app/services/wallet_service.py` and `app/utils/btc_validators.py`. Verifies Base58Check double-SHA256 and Bech32/Bech32m polymod checksums.
8. **Module 8 (Alert Management):** Implemented in `app/services/alert_service.py` with unique `txid` index on `alerts`.
9. **Module 9 (Analytics Dashboard):** Implemented in `app/services/analytics_service.py` and `DashboardPage.jsx` using Chart.js.
10. **Module 10 (Report Generation):** Implemented in `app/services/report_service.py` generating CSV streams and ReportLab PDFs.

---

## 20. Algorithm Explanation – Isolation Forest

Isolation Forest (`sklearn.ensemble.IsolationForest`) is an unsupervised tree-based anomaly detection algorithm. Instead of profiling normal points using distance or density, it isolates observations by randomly selecting a feature and a split threshold between its minimum and maximum values.
- **Core Intuition:** Statistical outliers are few and distinct in feature space, so they require **shorter average path lengths** from the root of an isolation tree to a leaf node.
- **Anomaly Score:** Computed from the average normalized path length across `n_estimators` trees (`150` by default). In BitGuard AI, `decision_function` values are normalized into `[0, 1]` and combined with multi-factor heuristics.
- **Fallback Mechanism:** If fewer than `30` samples are available or no trained Joblib artifact exists, BitGuard AI automatically switches to a transparent rule-based fallback and labels predictions accordingly (`used_fallback: true`).

---

## 21. Implementation

The project follows a decoupled client-server architecture:
- **Backend:** Modular FastAPI application (`BitGuardAI/backend/app/`) with lifespan management for MongoDB startup/shutdown and optional background collection.
- **Frontend:** Single-Page Application (`BitGuardAI/frontend/src/`) built with Vite + React Router featuring 10 dedicated pages and a dark cybersecurity UI palette (`#080D18`, `#0E1625`, `#111C2D`, `#3B82F6`, `#F7931A`).

---

## 22. Screenshots (Placeholders)

- **[Screenshot 1 Placeholder]:** Login & Registration Pages
- **[Screenshot 2 Placeholder]:** Main Analytics Dashboard (KPI Cards, Activity Line Chart, Risk Doughnut)
- **[Screenshot 3 Placeholder]:** Live Bitcoin Transactions & Transaction Details Page
- **[Screenshot 4 Placeholder]:** AI Anomaly Detection Training, Confusion Matrix & Simulator
- **[Screenshot 5 Placeholder]:** Public Wallet Analysis & Explainable Indicators
- **[Screenshot 6 Placeholder]:** Alerts Triage, Reports Download & Settings Pages

---

## 23. Testing
*(See [testing_report.md](testing_report.md) for all 13 executed Pytest test cases and Vite build verification.)*

---

## 24. Results

- All **13 backend Pytest tests** passed against an isolated `mongomock` database and mocked Mempool.space failure/success responses.
- Production frontend build (`npm run build`) succeeded cleanly via Vite (`5.01s`).
- Standalone ML pipeline training on 900 benchmark training samples evaluated on 300 strictly separated test samples achieved Precision `1.0`, Recall `1.0`, F1-score `1.0`, and Confusion Matrix `[[276, 0], [0, 24]]` on the synthetic benchmark distribution.

---

## 25. Advantages

- Uses real public Bitcoin blockchain data (Mempool.space) with zero paid API keys.
- Stores integer satoshis for financial precision.
- Explains every risk score and alert reason transparently.
- Handles API timeouts, rate limits, empty databases, and insufficient training data gracefully.

---

## 26. Limitations

- Unsupervised Isolation Forest flags statistical deviations, not confirmed illicit behavior.
- Real-world ground-truth fraud labels are absent in public mempool streams, so precision/recall metrics rely on synthetic or user-supplied labelled datasets.
- Mempool.space enforces public API rate limits; polling intervals must remain reasonable.

---

## 27. Future Enhancements

- WebSocket streaming from Mempool.space for sub-second updates.
- Clustering / UTXO graph visualization using D3.js or Cytoscape.js.
- Role-based multi-tenant teams and email/webhook alert notifications.

---

## 28. Conclusion

BitGuard AI demonstrates how modern full-stack web engineering, MongoDB indexing, public blockchain REST APIs, and unsupervised machine learning can work together in a secure, responsive, and educational cryptocurrency traffic-monitoring platform.

---

## 29. References

1. Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). *Isolation Forest*. IEEE International Conference on Data Mining (ICDM).
2. Mempool.space Public REST API Documentation: https://mempool.space/docs/api/rest
3. FastAPI Documentation: https://fastapi.tiangolo.com/
4. Scikit-learn IsolationForest Documentation: https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html
5. PyMongo Documentation: https://pymongo.readthedocs.io/

---

# Project Synopsis (Quick Submission)

- **Title:** BitGuard AI – AI-Powered Monitoring and Analysis of Bitcoin Transaction Traffic
- **Domain:** Blockchain Analytics, Cybersecurity, Machine Learning
- **Summary:** BitGuard AI collects public Bitcoin mempool transactions via Mempool.space, extracts 9 validated transaction features, runs an Isolation Forest pipeline to detect statistical anomalies, assigns configurable 0–100 risk scores with human-readable explanations, analyzes public wallet addresses, manages deduplicated alerts, and generates CSV/PDF reports inside a React + FastAPI + MongoDB application.

---

# Presentation (PPT) Slide Outline (12 Slides)

1. **Title Slide:** BitGuard AI – AI-Powered Monitoring & Analysis of Bitcoin Traffic
2. **Introduction & Motivation:** Why public Bitcoin mempool monitoring matters
3. **Problem Statement & Limitations of Existing Explorers**
4. **Objectives & Scope (including Educational Disclaimer)**
5. **System Architecture & Tech Stack**
6. **Data Collection & Preprocessing Pipeline (Integer Satoshis & Missing Data)**
7. **AI Engine: Isolation Forest & Held-Out Evaluation**
8. **Configurable Multi-Factor Risk Scoring Engine**
9. **Database Design (7 MongoDB Collections & Indexes)**
10. **Live UI Walkthrough (10 Pages & Charts)**
11. **Testing & Verification Results (13 Pytest Cases + Vite Build)**
12. **Conclusion, Limitations & Future Scope**

---

# Viva Questions & Answers

**Q1. Why did you choose Isolation Forest instead of a supervised classifier like Random Forest?**
> Public Bitcoin mempool transactions do not come with verified ground-truth fraud labels. Isolation Forest is unsupervised and learns normal statistical boundaries without needing labelled criminal data, while still isolating unusual fee, value, or UTXO fan-in/fan-out patterns.

**Q2. Does BitGuard AI prove that a flagged transaction is fraud or money laundering?**
> No. BitGuard AI is an educational anomaly-monitoring system. High risk scores and anomaly predictions indicate statistical deviations that merit analyst review—never legal proof of fraud.

**Q3. Why do you store transaction amounts and fees in integer satoshis in MongoDB?**
> Floating-point BTC arithmetic can introduce rounding errors (e.g., `0.1 + 0.2 != 0.3`). Storing exact integer satoshis (`1 BTC = 100,000,000 satoshis`) preserves precision across aggregations and reports.

**Q4. How do you prevent duplicate transactions and duplicate alerts?**
> Both `transactions.txid` and `alerts.txid` have MongoDB unique indexes, and the collector checks existing records before enriching with `/tx/{txid}` and handles `DuplicateKeyError`.

**Q5. How do you handle missing blockchain attributes such as `tx_age_seconds`?**
> Unconfirmed mempool transactions lack a block confirmation timestamp. Rather than wrongly assuming `tx_age_seconds = 0`, the preprocessor preserves missing values as `None`/`NaN` and imputes them using the training-set median inside the Scikit-learn `Pipeline`.

**Q6. What happens if the Isolation Forest model has not been trained yet?**
> The detector automatically engages a deterministic statistical threshold fallback and clearly sets `used_fallback: true` in API responses and the UI.

**Q7. Why doesn't a large BTC amount alone trigger a High Risk score?**
> Large institutional or cold-storage transfers are normal on Bitcoin. In `risk_service.py`, amount contribution is capped at 12 points (out of 100) so High risk requires corroborating factors such as extreme fee rates, heavy UTXO fan-in/fan-out, or an AI anomaly flag.

**Q8. How does BitGuard AI validate Bitcoin wallet addresses?**
> Using `btc_validators.py`, Legacy (`1...`) and P2SH (`3...`) addresses are verified via Base58Check double-SHA256 checksums, while SegWit (`bc1q...`) and Taproot (`bc1p...`) addresses are verified using Bech32/Bech32m polymod checksums.

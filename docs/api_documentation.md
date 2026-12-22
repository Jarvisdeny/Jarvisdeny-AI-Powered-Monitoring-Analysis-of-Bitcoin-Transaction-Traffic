# REST API Documentation – BitGuard AI

Base URL: `http://localhost:8000`

All `/api/*` endpoints except `/api/auth/register` and `/api/auth/login` require an `Authorization: Bearer <JWT_TOKEN>` header.

## Health Check
- `GET /health` — Returns service health, MongoDB connection status, ML model load state, and Mempool.space connectivity status.

## 1. Authentication (`/api/auth`)
- `POST /api/auth/register` — Register a new user (`username`, `email`, `full_name`, `password` min 8 chars). Returns `201 Created`. Password is hashed with `bcrypt`.
- `POST /api/auth/login` — Authenticate with `email` and `password`. Returns `access_token` (JWT) and user profile.
- `GET /api/auth/me` — Returns authenticated user profile.

## 2. Transactions (`/api/transactions`)
- `GET /api/transactions/live?limit=10` — Collects recent transactions from Mempool.space, enriches via `/tx/{txid}`, runs preprocessing + ML + risk scoring, prevents duplicates, and persists to MongoDB.
- `GET /api/transactions/history?page=1&page_size=15&risk_level=All&prediction=All&search=` — Paginated historical transaction query.
- `GET /api/transactions/statistics` — Returns stored aggregate statistics and live Mempool stats.
- `GET /api/transactions/{txid}` — Validates 64-hex `txid`, checks MongoDB first, falls back to Mempool.space `/tx/{txid}`, scores, and returns full transaction details.

## 3. AI Anomaly Detection (`/api/ai`)
- `POST /api/ai/train` — Trains `IsolationForest` pipeline (`dataset_source`: `hybrid`, `benchmark`, or `database`), saves model via `joblib`, and evaluates on held-out test split.
- `POST /api/ai/predict` — Runs preprocessing, Isolation Forest prediction (or deterministic fallback if untrained), and explainable risk scoring on custom transaction parameters.
- `GET /api/ai/status` — Returns model load state, training sample count, hyperparameters, and last training timestamp.
- `GET /api/ai/metrics` — Returns precision, recall, F1-score, accuracy, and confusion matrix from the latest held-out split.

## 4. Wallet Analysis (`/api/wallet`)
- `GET /api/wallet/{address}` — Validates P2PKH (`1...`), P2SH (`3...`), Bech32 (`bc1q...`), or Bech32m (`bc1p...`) address checksums, fetches public stats and recent txs from Mempool.space, calculates explainable indicators, and logs analysis.
- `GET /api/wallet/{address}/transactions` — Returns formatted recent transactions for a valid public address.

## 5. Alert Management (`/api/alerts`)
- `GET /api/alerts?status=All&risk_level=All&search=&page=1&page_size=20` — Lists alerts with filtering and pagination.
- `GET /api/alerts/{alert_id}` — Returns details for a specific alert.
- `PATCH /api/alerts/{alert_id}/status` — Updates alert status to `Open`, `Acknowledged`, or `Resolved`, recording the acting analyst's username.

## 6. Analytics (`/api/analytics`)
- `GET /api/analytics/summary` — Live KPI totals, volume in BTC, risk counts, recent feed, recent alerts, and API status.
- `GET /api/analytics/activity?buckets=24` — Chronological time-series counts (Normal vs Anomaly) and BTC volume.
- `GET /api/analytics/risk-distribution` — Low/Medium/High and Normal/Anomaly counts.

## 7. Reports (`/api/reports`)
- `GET /api/reports/transactions/csv?start_date=&end_date=&risk_level=` — Downloads filtered CSV report.
- `GET /api/reports/transactions/pdf?start_date=&end_date=&risk_level=` — Downloads formatted PDF risk analysis report.
- `GET /api/reports/alerts/pdf?start_date=&end_date=&status=` — Downloads formatted PDF alert audit report.

## 8. Settings (`/api/settings`)
- `GET /api/settings/thresholds` — Retrieves configurable risk scoring thresholds.
- `PUT /api/settings/thresholds` — Updates and persists risk thresholds to MongoDB.

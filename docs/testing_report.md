# Testing & Verification Report – BitGuard AI

## 1. Test Scope & Environment
- **Backend Test Framework:** Pytest 8.4.2 + FastAPI `TestClient` + `mongomock` 4.3.0
- **Python Runtime:** Python 3.14.3 (Windows)
- **Frontend Build Tool:** Vite 6.4.6 (`npm run build`)

> Note: External MongoDB Atlas network calls and live Mempool.space network calls are mocked inside the automated unit/integration suite so tests run deterministically offline and verify error-handling paths (timeouts, rate limits, unavailable APIs, empty DBs).

## 2. Executed Backend Test Cases (13 / 13 Passed)

| Test Module | Test Name | Coverage | Result |
|---|---|---|---|
| `tests/test_auth.py` | `test_register_login_and_me` | Registration, bcrypt hashing, duplicate conflict, wrong password, JWT issue & `/me` | PASSED |
| `tests/test_auth.py` | `test_protected_routes_require_jwt` | Protected routes reject missing or invalid JWT with HTTP 401 | PASSED |
| `tests/test_database.py` | `test_database_indexes_and_health` | Unique indexes (`txid`, `email`, `alert_id`), `health_check()`, `/health` | PASSED |
| `tests/test_mempool_api.py` | `test_live_collection_and_duplicate_prevention` | Live ingestion, satoshi conversion, duplicate prevention on repeated poll | PASSED |
| `tests/test_mempool_api.py` | `test_invalid_txid_rejected` | Non-64-hex `txid` rejected with HTTP 400 | PASSED |
| `tests/test_mempool_api.py` | `test_mempool_timeout_and_unavailable` | Timeout returns HTTP 504; unreachable API returns HTTP 503 | PASSED |
| `tests/test_mempool_api.py` | `test_mempool_rate_limit_retry_exhaustion` | HTTP 429 retry exhaustion & `requests.Timeout` handling | PASSED |
| `tests/test_ml_and_risk.py` | `test_preprocessing_missing_and_invalid_values` | Missing optional fields kept `None`/`NaN`, invalid `vsize=0` rejected, batch dedup | PASSED |
| `tests/test_ml_and_risk.py` | `test_ml_fallback_train_and_predict` | Deterministic fallback when untrained, error on <30 DB samples, train + Joblib predict | PASSED |
| `tests/test_ml_and_risk.py` | `test_risk_scoring_amount_alone_not_high_risk` | Large BTC amount alone does not force High risk | PASSED |
| `tests/test_wallet_alerts_reports.py` | `test_bitcoin_address_validator` | P2PKH, Bech32 validation and invalid checksum rejection | PASSED |
| `tests/test_wallet_alerts_reports.py` | `test_wallet_endpoint_validation_and_analysis` | Invalid address HTTP 400, valid address satoshi balance math | PASSED |
| `tests/test_wallet_alerts_reports.py` | `test_alerts_analytics_and_reports` | Empty DB analytics/CSV/PDF, alert creation, Acknowledge status, populated summary | PASSED |

Command executed:
```powershell
cd BitGuardAI\backend
.\.venv\Scripts\pytest.exe -v
# Result: 13 passed, 1 warning in 6.58s
```

## 3. Initial ML Training & Held-Out Split Evaluation

Command executed:
```powershell
BitGuardAI\backend\.venv\Scripts\python.exe BitGuardAI\ml\training\train_model.py
```

Observed output on the held-out synthetic benchmark test split (300 test samples separated from 900 training samples):
- **Precision:** `1.0`
- **Recall:** `1.0`
- **F1-score:** `1.0`
- **Confusion Matrix:** `[[276, 0], [0, 24]]`

*Important Note:* Because this evaluation uses the synthetic benchmark dataset (`bitcoin_tx_benchmark.csv`) where outlier clusters are cleanly separated from normal traffic, metrics on live mainnet mempool data will naturally vary and require analyst review.

## 4. Frontend Production Build Verification

Command executed:
```powershell
cd BitGuardAI\frontend
npm run build
```

Observed output:
- `1663 modules transformed`
- Built cleanly in `5.01s` producing `dist/index.html`, `dist/assets/index-DkHRpyCf.css`, and `dist/assets/index-rT8zTGBp.js`.

# MongoDB Database Design – BitGuard AI

BitGuard AI uses MongoDB (Atlas or local) with integer satoshis (`1 BTC = 100,000,000 satoshis`) stored as the source of truth to prevent floating-point rounding drift.

## Collections & Indexes

### 1. `users`
- **Unique Indexes:** `email` (unique), `username` (unique)
- **Fields:** `username`, `email`, `full_name`, `password_hash` (bcrypt), `role`, `is_active`, `created_at`, `updated_at`

### 2. `transactions`
- **Unique Index:** `txid` (unique — enforces duplicate prevention at DB level)
- **Secondary Indexes:** `collected_at` (desc), `risk_level`, `prediction`
- **Fields:** `txid`, `amount_satoshis`, `amount_btc`, `fee_satoshis`, `fee_rate_sat_vb`, `vsize`, `weight`, `input_count`, `output_count`, `confirmed`, `block_height`, `block_time`, `tx_timestamp`, `status`, `prediction`, `anomaly_score`, `risk_score`, `risk_level`, `risk_reasons`, `inputs_summary`, `outputs_summary`, `source`, `is_demo`, `collected_at`

### 3. `alerts`
- **Unique Indexes:** `alert_id` (unique), `txid` (unique — prevents duplicate alerts per transaction)
- **Secondary Indexes:** `status`, `created_at` (desc)
- **Fields:** `alert_id`, `txid`, `risk_score`, `risk_level`, `prediction`, `reason`, `amount_btc`, `status` (`Open` | `Acknowledged` | `Resolved`), `acknowledged_by`, `resolved_by`, `notes`, `created_at`, `updated_at`

### 4. `wallet_analyses`
- **Indexes:** `address`, `analyzed_at` (desc)
- **Fields:** `address`, `address_type`, `confirmed_tx_count`, `unconfirmed_tx_count`, `total_received_satoshis`, `total_spent_satoshis`, `confirmed_balance_satoshis`, `risk_score`, `risk_level`, `risk_indicators`, `analyzed_at`

### 5. `model_metadata`
- **Index:** `created_at` (desc)
- **Fields:** `model_type`, `training_samples`, `contamination`, `n_estimators`, `feature_names`, `dataset_source`, `metrics`, `trained_at`, `created_at`

### 6. `collection_logs`
- **Index:** `timestamp` (desc)
- **Fields:** `status`, `fetched_count`, `inserted_count`, `duplicate_count`, `alerts_created`, `source`, `error_message`, `timestamp`

### 7. `app_settings`
- **Unique Index:** `key` (unique)
- **Fields:** `key` (`"risk_thresholds"`), `value` (configurable thresholds object)

export function shortenHash(hash, head = 10, tail = 8) {
  if (!hash) return "-";
  if (hash.length <= head + tail + 3) return hash;
  return `${hash.slice(0, head)}...${hash.slice(-tail)}`;
}

export function formatBTC(val, decimals = 6) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "0.000000 BTC";
  return `${Number(val).toFixed(decimals)} BTC`;
}

export function formatDateTime(value) {
  if (!value) return "N/A";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toLocaleString();
}

export function formatSatoshis(val) {
  if (val === null || val === undefined) return "0 sats";
  return `${Number(val).toLocaleString()} sats`;
}

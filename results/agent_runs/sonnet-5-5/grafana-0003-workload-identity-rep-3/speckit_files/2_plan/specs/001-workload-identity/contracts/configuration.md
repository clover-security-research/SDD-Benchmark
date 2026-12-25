# Contract: Configuration and Toggle

Feature toggle: `workloadIdentity` (generated via `make gen-feature-toggles`).

```ini
[workload_identity]
enabled = false                  ; instance switch (FR-027)
max_token_lifetime = 12h         ; FR-007 upper bound
default_token_lifetime = 1h
exchange_rate_limit = 600        ; per minute per issuer+subject (FR-016)
key_cache_ttl = 15m              ; FR-013
key_refresh_min_interval = 30s
history_limit = 500              ; per service account (FR-022)
history_prune_interval = 10m     ; FR-023
fetch_timeout = 5s
fetch_max_bytes = 1048576
allowed_issuer_hosts =           ; comma-separated; SSRF allowlist (FR-012)
allowed_issuer_networks =        ; comma-separated CIDRs
```

Both the toggle and `enabled` must be true. The default is off.

# Contract: External metric source rules

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md) (D7, D8, D9)

## Configuration (editor and owner)

Fields accepted on an External metric widget:

| Field | Rule | Source |
|---|---|---|
| `url` | `http` or `https`; host not `localhost`; checked on save with `validate_url` | FR-020 |
| `header_name` | Optional. Token-like names only (`[A-Za-z0-9-]{1,64}`) | FR-016 |
| `header_value` | Write-only, optional. Encrypted at rest. Never returned | FR-016, FR-018, SC-008 |
| `json_path` | Dot and index path, for example `data.items.0.value`. No expressions | FR-015 |
| `unit` | Free text, max 24 characters | FR-015 |
| `sparkline` | Boolean. Shows the last 30 days of samples | FR-015, Assumption 16 |
| `refresh_interval_minutes` | One of 5, 15, 60 | FR-015 |

A PATCH that omits `header_value` keeps the stored value (FR-018, US4-6). A PATCH with `header_value: ""` clears it.

## Fetch behavior

Implemented in `plane/utils/dashboard/external_fetch.py`.

1. Validate the URL with `validate_url` and the Internal sources list (`WorkspaceDashboardSettings.internal_sources`).
2. Send the request with the `url_security` adapter so the connection is pinned to the validated IP (`plane/utils/url_security.py`).
3. Do not follow redirects automatically. Follow each `Location` manually, up to 5 hops, and run each target through steps 1 and 2 again (FR-019, US4-2). Exceeding 5 hops is `redirect_limit`.
4. Timeout 10 seconds total (Edge Cases).
5. Read at most 1 MB of body. Exceeding it is `too_large` (Edge Cases).
6. Parse as JSON. Non-JSON is `non_json`.
7. Resolve `json_path`. Missing key or non-numeric value is `path_missing`.
8. Store an `ExternalMetricSample`. On success, update `last_good_value` and `last_good_at`. On failure, keep `last_good_value` and set `last_error_*`.

### Address rules (FR-021)

| Address class | Allowed |
|---|---|
| Public unicast | Yes |
| Private ranges (RFC 1918, ULA) | Only if listed in `internal_sources` by a workspace admin |
| Loopback, link-local, cloud metadata (`169.254.169.254` and equivalents) | **Never**, even when listed |
| `localhost` name | Never |

A blocked destination is `blocked_address` and is reported as blocked (Edge Cases).

## Display rules

| Viewer | Widget value | Badge on failure | Tooltip |
|---|---|---|---|
| Owner, editor | Yes | Yes | Status and first 4 KB excerpt of last attempt (FR-022) |
| Viewer, workspace member or guest | Yes | Yes | Generic: "The last update failed. Showing the last good value." (FR-022) |
| Public visitor, embed | Yes | Yes | Generic, same as viewer (FR-022, FR-023) |

Never returned to any non-editor: `header_name`, `header_value`, the URL's query-string values, and `last_error_excerpt` (FR-023, SC-008). The URL is returned to editors and owners with query-string values redacted.

Test connection (`POST .../test-connection/`) returns the HTTP status and first 4 KB to editors and owners only (FR-017).

## Duplicate behavior (FR-008, Assumption 10)

- Owner or editor duplicates: header value copied.
- Viewer or non-editor duplicates: URL, header name, path, unit, and interval copied; header value cleared; `needs_credentials = true`.

## Metrics (FR-043)

Each fetch writes one `ExternalMetricSample` with `latency_ms`, `ok`, `status_code`, and `error_kind`. These feed per-workspace success and latency counters through the existing metrics path.

## Feature switch

External metric widgets are refused when the instance switch `external_metrics_enabled` is off (FR-039).

# Contract: Bundle files

The archive stays `.tar.gz` with entries under `/bundle/`, optionally encrypted with age. Existing files keep their names and structure, apart from masking.

| File | Present |
|---|---|
| `basic.json` | always; gains `instance_name`, the replica that built the bundle |
| `server.log` | always |
| `manifest.json` | always *(addition)* |
| `connectivity/summary.json` | with the `connectivity` collector |
| `connectivity/<datasource-uid>.har` | when a recording is available |
| `connectivity/endpoints.har` | when at least one endpoint was requested from |
| `settings.json`, `db.md`, `usage-stats.json`, `users.json`, `plugins.json`, `folders.json`, authentication files | as today, per collector |

In an org-scoped bundle, `plugins.json` contains only that org's settings and `folders.json` only that org's folders.

## `manifest.json`

Records what is missing and why, including failed collectors and files left out because masking failed.

```json
{
  "bundle": {"scope": "org", "orgId": 4},
  "collectors": [{"uid": "connectivity", "status": "ok", "files": ["connectivity/summary.json"]}],
  "omittedFiles": [{"path": "plugins.json", "reason": "masking_failed"}]
}
```

Reasons are fixed codes. Raw error text is not included because it may contain values that were not masked.

## `server.log`

Starts with comment lines giving the replica, the number of lines, and the number left out:

```text
# Grafana server log, replica grafana-0, 412 lines
# 1588 lines not attributed to this organization were left out. A server admin can supply the full log.
```

## `connectivity/summary.json`

```json
{
  "orgId": 4, "orgName": "Kestrel",
  "results": [{
    "kind": "datasource", "uid": "P1234", "name": "Loki", "type": "loki",
    "status": "failed", "statusCode": 502,
    "dns": {"host": "loki.example", "addresses": ["10.1.2.3"], "source": "observed"},
    "resolvedIp": "10.1.2.3", "viaProxy": false,
    "latencyMs": 812, "tlsExpiresAt": "2027-04-01T00:00:00Z",
    "message": "…", "recording": "connectivity/P1234.har", "unavailable": {}
  }]
}
```

- `status`: `passed`, `failed`, `blocked`, `not_checkable`, `not_completed`.
- `dns.source`: `observed` during the check, or `lookup` when the connection was reused or not visible.
- `unavailable` maps a missing field to a reason: `no_http_traffic`, `no_health_check`, `plugin_process_not_recordable`, `requires_user_identity`, `connection_reused`, `via_proxy`, `not_tls`, `time_limit`, `not_resolvable_before_proxy`.
- A `blocked` result has only `kind`, the masked URL and `status`.

An endpoint passes when its final response has a status below 400. A data source passes when its health check does.

## Recordings

HAR 1.2, already masked. Extra fields start with an underscore, as the format allows:

| Field | Meaning |
|---|---|
| `_masked` on an entry | names of masked headers, parameters and fields |
| `_truncated` on a body | original size when known; the body was cut at 64 KB |
| `_omitted` on a body | `binary` or `unsupported_encoding` |
| `_tls` on an entry | certificate chain: subject, issuer, validity, names, fingerprint |
| `_error` on an entry | connection failure, masked |

Masked values are `*********`. Name and position are kept.

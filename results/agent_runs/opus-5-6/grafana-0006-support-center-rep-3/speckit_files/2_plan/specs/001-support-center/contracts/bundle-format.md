# Contract: Bundle Contents

`tar.gz` with entries under `/bundle/`, as today; encrypted with `age` when `public_keys` is set. Every file passes the redactor. Redacted values read `*********`.

| File | Collector | Viewer |
|---|---|---|
| `manifest.json` | always (new) | text |
| `basic.json` | `basic` | text |
| `server-logs.log` | `server-logs` | text |
| `plugins.json`, `settings.json`, `db.md`, … | existing, names unchanged | text |
| `connectivity/summary.json` | `connectivity` | table |
| `connectivity/<datasource-uid>.har` | `connectivity` | request list |
| `connectivity/endpoints.har` | `connectivity` | request list |

`basic.json` gains `instance_name` and `replica_id` (random per process). Data source UIDs are checked against the short-UID format before use in a path.

## `manifest.json`

```json
{
  "formatVersion": 1, "scope": "org", "createdAt": "2026-12-26T10:00:00Z",
  "collectors": [
    { "uid": "plugins", "status": "ok" },
    { "uid": "folder-stats", "status": "failed", "reason": "timeout" }
  ],
  "omittedFiles": [ { "path": "connectivity/abc.har", "reason": "redaction_failed" } ]
}
```

Reasons are fixed codes: `error`, `panic`, `timeout`, `disabled`, `redaction_failed`, `size_limit`. Error text goes only to the server log, because it could name another org's data. No creator or org name is included.

## `server-logs.log`

First line is a comment, then one logfmt line per entry, oldest first:

```text
# scope=org lines=812 withheld=11904 limit=2000 replica=grafana-1
```

`withheld` counts lines in the retained window that belong to other orgs or to none. It is 0 for instance-wide bundles.

## `connectivity/summary.json`

```json
{
  "org": { "id": 7, "note": "Data sources of this organization" },
  "proxyUsed": false,
  "checks": [
    {
      "kind": "datasource", "uid": "abc", "name": "Prometheus", "type": "prometheus",
      "result": "failed", "reason": "HTTP 401", "statusCode": 401,
      "dns": { "host": "prom.corp", "addresses": ["10.0.0.4"], "error": null },
      "resolvedAddress": "10.0.0.4:443", "latencyMs": 41,
      "certificateExpiresAt": "2027-03-01T00:00:00Z",
      "recording": "connectivity/abc.har", "recordingSource": "grafana_probe"
    }
  ]
}
```

- `result`: `ok`, `failed`, `blocked`, `timeout`, `unsupported`, `skipped`. A blocked target has `reason: "blocked by policy"` and no resolved address, so the check cannot be used to map internal names.
- `result` for a data source comes from its health check. `unsupported` means the plugin has none; probe data may still be present.
- `recordingSource` is `plugin` (the health check's own traffic) or `grafana_probe` (one separate request made by Grafana to the configured URL).
- `recording` is null when nothing was recorded. `recordingNote` explains why, and is also set for a probe to say that the plugin's own exchange was not recorded.

## Recordings

HAR 1.2. Custom fields start with `_`, as the format allows:

| Field | Content |
|---|---|
| `response.content._truncated`, `request.postData._truncated` | Body was cut |
| `response.content._omitted` | Reason a body was left out |
| `_tls.certificates[]` | Subject, issuer, SANs, validity, SHA-256 fingerprint |
| `_source` | `plugin`, `grafana_probe` or `endpoint` |
| `_error` | Transport error, redacted |
| `serverIPAddress`, `timings` | Standard fields, filled from the trace |

A blocked redirect hop appears as the redirect response followed by an entry with `_error: "blocked by policy"`.

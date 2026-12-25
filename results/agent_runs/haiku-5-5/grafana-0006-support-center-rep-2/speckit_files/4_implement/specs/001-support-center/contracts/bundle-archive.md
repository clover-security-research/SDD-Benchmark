# Contract: Support bundle archive layout

**Feature**: `001-support-center` | **Research**: [../research.md](../research.md) (R6, R7, R13)

The archive stays `.tar.gz` (age-encrypted when instance encryption is configured; spec Assumptions "Zip download"). Existing file names are unchanged. This document fixes the new files so the viewer, the share page, the cURL export and external readers agree.

## Layout

```text
basic.json                        existing; adds replica identity (FR-016)
settings.json                     existing; values passed through redaction (FR-017)
db.json                           existing
plugins.json                      existing
server-log.txt                    NEW: most recent lines at current level (FR-014)
connectivity-summary.json         NEW: one row per target (FR-013)
connectivity/<target-id>.json     NEW: one recording per target (FR-008, FR-010)
manifest.json                     NEW: bundle metadata (scope, org, collectors, coverage, redaction version)
```

`<target-id>` is a stable, filesystem-safe identifier: `ds-<datasource UID>` for data sources, `ep-<n>` (1-based order) for extra endpoints.

## basic.json additions (FR-016)

| Field | Type | Notes |
|---|---|---|
| `replica` | string | Replica identifier that produced `server-log.txt` |
| `scope` | string | `organization` or `instance` |
| `orgId` | int, optional | Present for organization bundles |

Existing fields are not removed or renamed.

## server-log.txt (FR-014, FR-018)

- Plain text, one log record per line, UTF-8.
- Contains at most `[support_bundles] log_excerpt_lines` lines (default 2000), most recent last, in order (US5 scenario 1).
- Capped at a total byte limit; any single line above the per-line cap is truncated with the marker `…[truncated]`.
- Non-UTF-8 bytes are replaced with U+FFFD so the file stays readable (edge case).
- Every line passes the redaction pass (research R7).

## connectivity/<target-id>.json — recording

```json
{
  "schema": "grafana.support.connectivity-recording/v1",
  "target": { "kind": "datasource", "id": "ds-<uid>", "name": "<display name>" },
  "coverage": "full | grafana-side",
  "exchanges": [
    {
      "seq": 1,
      "method": "GET",
      "url": "https://host/path?query",
      "startedAt": "2026-12-24T10:00:00Z",
      "durationMs": 42,
      "request": { "headers": [["Name", "value"]] },
      "response": {
        "status": 200,
        "headers": [["Name", "value"]],
        "body": { "encoding": "text", "truncated": false, "data": "first 64 KiB as text" }
      },
      "tls": { "certificateChain": [ { "subject": "...", "issuer": "...", "notAfter": "..." } ] },
      "redirectedFrom": 1,
      "error": { "reason": "timeout | redirect-limit | dns | connect | tls | other", "message": "..." }
    }
  ]
}
```

Rules:
- `request.headers` is the request **as sent**, including authentication applied by the data source (FR-009). Credential headers are masked (FR-018) with the fixed mask used by the redaction helper.
- `body.data` is the first 64 KiB (FR-009) and is text-only in this release (spec Assumptions "HAR bodies"). Binary bodies are recorded as `{ "encoding": "omitted" }`.
- `coverage` is `full` when every exchange of the check went through Grafana's transport, and `grafana-side` otherwise (research R6). Viewers must show `grafana-side` as a visible notice.
- `redirectedFrom` links a hop to the previous one; the extra-endpoint chain is at most 10 hops (FR-010).
- `resolvedAddress` (optional) is the remote address of the connection that carried the exchange (FR-013). The summary row copies the last one.

## connectivity-summary.json

```json
{
  "schema": "grafana.support.connectivity-summary/v1",
  "targets": [
    {
      "target": { "kind": "datasource | endpoint", "id": "ds-<uid> | ep-1", "name": "..." },
      "result": "pass | fail | not-checkable",
      "statusCode": 200,
      "dnsResult": "ok | error",
      "resolvedAddress": "10.0.0.5:443",
      "latencyMs": 42,
      "certExpiresAt": "2027-01-01T00:00:00Z",
      "reason": "timeout | redirect-limit | ...",
      "message": "optional, redacted, at most 512 bytes"
    }
  ]
}
```

- `result: not-checkable` for data sources without a health check (spec edge case). `fail` with `reason: timeout` for the 15-second extra-endpoint limit (FR-011) and for datasource checks that exceed the per-check timeout.
- The summary's `statusCode` is the final status after redirects (US4 scenario 3).
- `message` (optional) is the redacted error or health message of a failed target, at most 512 bytes.
- `result: not-checkable` still gets a recording, with no exchanges, so every target has one.

## manifest.json

```json
{
  "schema": "grafana.support.manifest/v1",
  "uid": "<bundle uid>",
  "scope": "organization | instance",
  "orgId": 2,
  "collectors": ["basic", "server-log", "connectivity"],
  "recipeUid": null,
  "redaction": "v1",
  "createdAt": "2026-12-24T10:00:00Z"
}
```

Instance bundles created before this feature have no manifest and are read as `scope: instance` (FR-048).

## Compatibility

- Existing collector files keep their names and content, except `basic.json` gains the fields above.
- Existing scripts that download `.tar.gz` and extract files by name keep working (SC-008). New files are additive.

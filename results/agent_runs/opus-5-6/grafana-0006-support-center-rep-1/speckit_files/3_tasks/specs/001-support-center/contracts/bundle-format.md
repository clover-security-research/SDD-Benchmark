# Contract: Bundle files

A bundle is a gzipped tar with entries under `/bundle/`, as today. When `public_keys` is set, the whole archive is age-encrypted. Existing file names (`basic.json`, `settings.json`, `db.md`, `plugins.json`, `folders.json` and so on) do not change. Masked values are `*********`.

New files:

| Path | Present |
|---|---|
| `manifest.json` | always |
| `logs/server.log`, `logs/meta.json` | always |
| `connectivity/summary.json` | with the connectivity collector |
| `connectivity/<datasource-uid>.har` | when exchanges were recorded |
| `connectivity/endpoints.har` | when endpoints were requested |

Data source UIDs containing characters outside `[A-Za-z0-9_-]` are percent-encoded in file names.

## manifest.json

```json
{
  "version": 1, "uid": "…", "scope": "org", "orgId": 3,
  "replica": "grafana-7f9c", "grafanaVersion": "13.5.0",
  "startedAt": "…", "finishedAt": "…",
  "collectors": [ { "uid": "plugins", "status": "ok" },
                  { "uid": "folder-stats", "status": "failed", "reason": "collection_error" } ],
  "omittedFiles": [ { "path": "folders.json", "reason": "redaction_failed" } ],
  "truncatedFiles": [ "connectivity/abc.har" ]
}
```

`reason` is a fixed code (`collection_error`, `panic`, `timeout`, `redaction_failed`, `size_limit`). Error text goes to the server log only, because it can contain data from outside the org.

## logs/server.log

One JSON object per line, oldest first: `t`, `level`, `logger`, `msg` and the entry's other fields. At most `server_log_lines` lines of up to 4 KiB each. A cut line has `"_truncated": true` and is still valid JSON.

`logs/meta.json`: `replica`, `lines`, `from`, `to`, `orgFiltered`, `note` and `knownLoggers`. When `orgFiltered` is true, `note` states that entries of other orgs and entries without an org were left out. It gives no count, since that would reveal activity elsewhere on the server.

## connectivity/summary.json

```json
{
  "version": 1, "orgId": 3, "truncated": false,
  "dataSources": [
    { "uid": "abc", "name": "Prod Loki", "type": "loki",
      "status": "failed", "message": "…",
      "statusCode": 502, "latencyMs": 131,
      "dns": { "ok": true, "source": "probe" },
      "resolvedIp": "192.0.2.10", "tlsExpiresAt": "2027-02-01T00:00:00Z",
      "recording": "not_recorded", "recordingFile": null } ],
  "endpoints": [
    { "url": "https://idp.example.com/", "status": "blocked",
      "message": "blocked by server policy" } ]
}
```

- `status`: `ok`, `failed`, `blocked`, `needs_user`, `not_run` (time limit reached).
- `recording`: `recorded`, `not_recorded`, `not_applicable`, `truncated`.
- `dns.source`: `exchange` (seen in the recorded request) or `probe` (separate connection test).
- Unknown values are `null`, never zero or an empty success.
- A `blocked` endpoint has only the fields shown. A redirect to a blocked address reports `blocked`, without the redirect target. The HAR keeps the earlier permitted exchanges, with the `Location` value masked on the last one.
- `message` and `url` pass through the same masking as recordings.

## HAR files

HAR 1.2, using the types already used by `harcapture`. Additions follow the HAR rule of prefixing custom fields with `_`:

| Field | Meaning |
|---|---|
| entry `_tls` | `version` and `certificates[]` (`subject`, `issuer`, `notBefore`, `notAfter`, `sha256`, `dnsNames`) |
| entry `_error` | transport error, masked |
| `content._truncated`, `postData._truncated` | body cut at 64 KiB; the size field keeps the original size if known, otherwise -1 |
| `content._omitted` | reason the body was left out, e.g. `undecodable`, `short_secret` |

Every redirect hop is a separate entry. A certificate that fails validation is still recorded, and the check is reported as failed.

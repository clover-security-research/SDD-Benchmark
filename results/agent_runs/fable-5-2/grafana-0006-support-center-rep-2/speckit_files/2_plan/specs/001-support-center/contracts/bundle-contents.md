# Contract: Bundle contents

What a support engineer finds inside an archive. The archive stays a gzip-compressed tar with files
under `/bundle/`, encrypted with `age` when the operator has configured keys.

## Files

| File | Collector | Scope | In org bundles | In instance-wide bundles |
|------|-----------|-------|----------------|--------------------------|
| `manifest.json` | (service) | n/a | Always | Always |
| `basic.json` | `basic` | Instance | Always | Always |
| `server.log` | `serverlog` | Instance | Only with `org_admin_instance_diagnostics` | Always |
| `settings.json` | `settings` | Instance | Never | Default |
| `db.md` | `db` | Instance | Never | Default |
| usage statistics | usage stats | Instance | Never | Default |
| users, LDAP, OAuth files | their collectors | Instance | Never | Optional |
| `plugins.json` | `plugins` | Org | Default, this org's plugin settings only | Default, output as today |
| folder statistics | folder stats | Org | Default, this org only | Default, output as today |
| `connectivity/summary.json` | `connectivity` | Org | Default | Not offered (it needs an org) |
| `connectivity/<datasource-uid>.har` | `connectivity` | Org | One per data source with recorded exchanges | n/a |
| `connectivity/endpoints.har` | `connectivity` | Org | When extra endpoints were given | n/a |

A collector registered without a scope is treated as instance-scoped.

## manifest.json

```json
{
  "bundleUid": "0b1e…",
  "scope": "org",
  "orgId": 3,
  "createdAt": "2026-12-25T10:00:00Z",
  "grafanaVersion": "13.5.0",
  "files": [{ "name": "basic.json", "size": 812, "kind": "json", "collector": "basic" }],
  "failedCollectors": [{ "uid": "folder-stats", "reason": "timed out" }]
}
```

## server.log

First line is a header, then the most recent lines, oldest first, in logfmt:

```text
# replica=grafana-2 level=info lines=2000 truncated_line_length=4096
```

## connectivity/summary.json

```json
{
  "checkedAt": "2026-12-25T10:00:03Z",
  "results": [
    {
      "kind": "datasource",
      "uid": "P1809F7CD0C75ACF3",
      "name": "Loki prod",
      "type": "loki",
      "target": "https://loki.internal.example.com",
      "outcome": "fail",
      "reason": "HTTP 502",
      "statusCode": 502,
      "dns": "ok",
      "resolvedAddress": "10.20.4.17:443",
      "latencyMs": 148,
      "certificateExpiry": "2027-03-01T00:00:00Z",
      "exchangeRecord": "connectivity/P1809F7CD0C75ACF3.har",
      "healthMessage": "Unable to connect with Loki"
    }
  ]
}
```

| Field | Values |
|-------|--------|
| `kind` | `datasource`, `endpoint` |
| `outcome` | `pass`, `fail`, `blocked by policy`, `not checked` |
| `dns` | `ok`, `failed: <reason>`, or empty when not applicable |
| `exchangeRecord` | File name, or empty with `exchangeRecordNote` (`"not available for this plugin type"`, `"data source does not use HTTP"`) |

A `blocked by policy` row has no status code, address, latency, certificate or exchange record.

## Exchange records (`*.har`)

HAR 1.2, one entry per HTTP exchange, redirects included as separate entries. Beyond the standard
fields each entry carries:

```json
"_grafana": {
  "resolvedAddress": "10.20.4.17:443",
  "certificates": [
    { "subject": "CN=loki.internal.example.com", "issuer": "CN=Example CA", "notBefore": "…", "notAfter": "…", "dnsNames": ["loki.internal.example.com"] }
  ],
  "bodyTruncated": true,
  "masked": [
    { "location": "request.header", "name": "Authorization", "kind": "bearer" },
    { "location": "request.query", "name": "api_key", "kind": "api-key" }
  ]
}
```

- `timings` holds `dns`, `connect`, `ssl`, `wait`, `receive`.
- Response bodies are text, at most 64 KiB; `bodyTruncated` says when more was sent.
- Every masked value is the literal `*********`. `masked` lists where, under what name and what
  kind of credential (`basic`, `bearer`, `api-key`, `cookie`, `signature`, `url-userinfo`,
  `secret-header`, `body-field`), which is what Copy as cURL turns into placeholders such as
  `<AUTHORIZATION_BEARER_TOKEN>`.

## Guarantees

- No file in an org bundle holds another org's data or, on a default-configured instance, the
  output of an instance-scoped collector other than `basic` (SC-005).
- No credential value appears in any file (SC-006). Every file passes the redaction pipeline
  before it is archived.
- Exchange records contain only the requests made by that bundle's own checks (FR-015).

# Contract: Bundle archive contents

**Feature**: `001-support-center` | **Date**: 2026-12-26

A bundle is a `.tar.gz` (or `.tar.gz.age` when `public_keys` is set) whose entries are under `/bundle/`, as today. Files produced by existing collectors keep their names and formats. This document covers what the feature adds.

Every file passes through the bundle-wide redaction step before it is archived (FR-018): in JSON and HAR files, any string value whose key contains `password`, `secret`, `token` or `key` is `*********`; in text files the same applies to `key=value` and `key: value` pairs.

## Layout

```text
bundle/
├── basic.json                       always
├── server.log                       always
├── connectivity/
│   ├── summary.json                 when the connectivity collector ran
│   ├── <datasource-uid>.har         one per data source checked
│   └── endpoints.har                when additional endpoints were given
├── plugins.json                     existing collectors, unchanged names
├── folder-stats.json  …
└── settings.json, db.md, …          instance-wide bundles only
```

## `basic.json`

Existing fields unchanged. Added:

| Field | Type | Meaning |
|-------|------|---------|
| `built_by` | string | name of the server that built the bundle |
| `bundle_scope` | `org` \| `instance` | |
| `bundle_org_id` | number | `0` for instance-wide |

## `server.log`

Plain text, one log line per line, oldest first, in logfmt as the server writes it.

- Instance-wide bundle: the server's most recent lines (up to `server_log_lines`), at the level it was logging at.
- Org-scoped bundle: only lines attributed to the bundle's org. The first line is a comment:

```text
# Filtered excerpt: lines attributed to organization 4 only. 1873 of the last 2000 lines were left out. Built by grafana-2.
```

Share-link paths appear as `/support/shared/<redacted>`.

## `connectivity/summary.json`

```json
{
  "generatedAt": "2026-12-26T10:15:04Z",
  "builtBy": "grafana-2",
  "datasources": [
    {
      "uid": "P8E80F9AEF21F6940",
      "name": "Loki prod",
      "type": "loki",
      "result": "fail",
      "healthStatus": "ERROR",
      "healthMessage": "Unable to connect with Loki. Please check the server logs for more details.",
      "captured": "full",
      "url": "https://loki.internal.example/loki/api/v1/labels",
      "statusCode": 502,
      "nameResolution": "ok",
      "resolvedAddress": "10.20.4.17:443",
      "latencyMs": 412,
      "certificateExpires": "2027-03-01T12:00:00Z",
      "error": "",
      "recording": "connectivity/P8E80F9AEF21F6940.har"
    }
  ],
  "endpoints": [
    {
      "url": "https://proxy.corp.example:3128/",
      "result": "pass",
      "statusCode": 200,
      "redirects": 0,
      "nameResolution": "ok",
      "resolvedAddress": "10.1.0.9:3128",
      "latencyMs": 38,
      "certificateExpires": "2027-08-14T00:00:00Z",
      "error": "",
      "recording": "connectivity/endpoints.har"
    }
  ]
}
```

| Field | Values |
|-------|--------|
| `result` | `pass` \| `fail`. A data source passes when its health check reports OK. An endpoint passes when the final response has a status below 400 |
| `captured` | `full` (every exchange of the health check), `probe` (health result plus one transport probe; out-of-process plugin), `none` |
| `nameResolution` | `ok` \| `failed` \| `not-needed` (literal address) \| `via-proxy` |
| `error` | empty, or one of `timeout`, `blocked-destination`, `too-many-redirects`, `connection-refused`, `tls-error`, `dns-error`, or the transport error text with credentials masked |
| `url`, `statusCode`, `resolvedAddress`, `latencyMs`, `certificateExpires` | of the last exchange; `url` has user information and sensitive query values masked; absent values are omitted |

An org with no data sources and no endpoints produces `"datasources": []` and `"endpoints": []`.

## `connectivity/<datasource-uid>.har` and `connectivity/endpoints.har`

HAR 1.2 (`log.version = "1.2"`, `log.creator.name = "Grafana"`). One entry per HTTP exchange; for endpoints, one entry per redirect hop, in order.

Standard fields used: `startedDateTime`, `time`, `request` (`method`, `url`, `httpVersion`, `headers`, `queryString`, `cookies`, `postData`), `response` (`status`, `statusText`, `httpVersion`, `headers`, `cookies`, `redirectURL`, `content`), `timings` (`dns`, `connect`, `ssl`, `send`, `wait`, `receive`), `serverIPAddress`.

Grafana extension, on each entry:

```json
"_grafana": {
  "masked": ["request.headers.Authorization", "request.queryString.api_token", "response.content"],
  "bodyTruncated": true,
  "blocked": "",
  "error": "",
  "tls": {
    "version": "TLS 1.3",
    "certificates": [
      { "subject": "CN=loki.internal.example", "issuer": "CN=Corp Issuing CA", "notBefore": "2026-03-01T12:00:00Z", "notAfter": "2027-03-01T12:00:00Z", "dnsNames": ["loki.internal.example"] }
    ]
  }
}
```

Rules:

- **Credentials** (FR-013): a masked value is `*********`. `masked` lists every place a value was masked. The name of a masked header or parameter is kept; only the value is replaced. Nothing in a recording is a usable credential.
- **Bodies**: `response.content.text` holds at most the first 64 KB; `bodyTruncated` says whether more existed and `content.size` is the size read. Content that is not valid UTF-8 has `content.encoding = "base64"` and is shown by the viewer as "binary content", not as text. Request bodies follow the same limit.
- **Blocked hops**: when a destination is refused, the entry has no response (`status = 0`) and `blocked` holds the reason (`loopback`, `link-local`, `unspecified`, `local-interface`, `operator-rule`). No request was sent for that entry.
- **Transport failures**: `status = 0` and `error` holds the reason.
- A data source recording with `captured = probe` contains one entry with no body.

## Copy as cURL (viewer behaviour)

Built in the browser from one HAR entry:

```text
curl -X GET 'https://loki.internal.example/loki/api/v1/labels' \
  -H 'Accept: application/json' \
  -H 'X-Scope-OrgID: tenant-a' \
  -H 'Authorization: <REDACTED: Authorization header>'
```

- Method, URL, non-masked headers and body are reproduced; every argument is single-quoted with embedded quotes escaped.
- Each entry of `masked` becomes a placeholder of the form `<REDACTED: …>` in the place the value belongs.
- Hop-by-hop and computed headers (`Content-Length`, `Host`, `Connection`) are left out.

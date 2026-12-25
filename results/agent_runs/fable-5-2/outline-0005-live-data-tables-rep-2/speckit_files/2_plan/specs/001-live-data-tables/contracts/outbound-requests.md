# Outbound Request Contract: Live Data Tables

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R8 to R12)

This is the contract between the product and the sources it reads: what is sent, where, under which limits, and what is recorded. `server/utils/dataTables/DataTableFetcher.ts` is the only code allowed to make these requests.

## 1. Request

| Aspect | Rule |
|---|---|
| Method | `GET` only. |
| Schemes | `http:` and `https:`. Anything else is refused before any network activity. |
| Address, connection table | `baseUrl` + `/` + `path`, accepted only when the parsed result has the base's scheme, host and port and a path equal to or below the base path. See R9 for the rejected path forms. |
| Address, quick table | The link as given. Embedded credentials are refused. |
| Address, Sheets table | `https://sheets.googleapis.com/v4/spreadsheets/{spreadsheetId}/values/{range}` with both parts percent-encoded. |
| Fixed headers | `User-Agent` (existing Outline agent string), `Accept: application/json, text/csv;q=0.9, */*;q=0.1`. |
| Cookies | Never sent, never stored. |

### Credentials

| `authType` | Sent as |
|---|---|
| `none` | nothing |
| `bearer` | `Authorization: Bearer <secret>` |
| `header` | `<authParamName>: <secret>` |
| `query` | `?<authParamName>=<secret>` appended per request; a parameter of the same name in the path is refused |
| `basic` | `Authorization: Basic base64(<username>:<secret>)` |
| Sheets | `Authorization: Bearer <author's access token>` |

### Reader identity (connections with **Send reader identity**)

```text
X-Outline-User-Email: <reader's email>
X-Outline-User-Id: <reader's user id>
```

### Where credentials and identity may go

They are attached to a request only when its address is inside the connection's base address (same scheme, host and port, path at or below the base path). This is evaluated for the first request, every redirect and every next-page link. Quick tables never carry credentials, cookies or identity. Sheets tokens go only to `sheets.googleapis.com`; a redirect there is an error.

## 2. Limits

| Limit | Value | Enforced |
|---|---|---|
| Time per request | 15 s | Abort signal covering connect and body read. |
| Size per request | 10 MB of decompressed body | Counted while streaming; the read is aborted at the limit. |
| Redirects | 5 hops | Manual redirect loop. |
| Pages | 20 | Next-page loop; a repeated address ends it. |
| Rows | 5,000 | Parsing stops; result marked `truncated`. |
| Overall per fetch | 60 s and 10 MB across pages | Fetch loop. |
| Preview | first page only, 50 rows returned | |
| Columns, cell length | 200, 2,000 characters | Parser. |

## 3. Network policy

Decided on the address actually connected to, at DNS lookup, for every connection including redirects and next pages (existing request-filtering agent). `allowPrivateIPAddress` is never enabled.

| Kind | Additional addresses allowed beyond public unicast |
|---|---|
| Quick table | Operator's `ALLOWED_PRIVATE_IP_ADDRESSES`. |
| Sheets table | None. |
| Connection table, **Reach internal services** off or cloud hosted | Operator's `ALLOWED_PRIVATE_IP_ADDRESSES`. |
| Connection table, **Reach internal services** on | Operator's list plus `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`. |

Always blocked unless the operator's list names them: loopback, link-local (including `169.254.169.254`), IPv6 unique local (including `fd00:ec2::254`), carrier-grade NAT, IPv4-mapped IPv6, unspecified, multicast and reserved ranges.

A refusal produces the error code `address_not_allowed` and a message that names the host but not the resolved address.

## 4. Pagination and formats

- Next page, first match wins: `Link` header with `rel="next"`; top-level `next` (string); `links.next` (string). Relative values resolve against the current address.
- JSON: rows come from the array at `rowsPath` (dot path, empty for the root).
- CSV: the first record is the header row.
- Other content: error `unsupported_format`.

## 5. Inspection record

Built by `DataTableInspection.build` and masked **before** it is stored or returned.

```json
{
  "request": {
    "method": "GET",
    "url": "https://inventory.example.com/api/v2/items?status=open&api_key=<SECRET>",
    "headers": { "Authorization": "Bearer <SECRET>", "Accept": "…", "User-Agent": "…" }
  },
  "hops": [
    { "url": "…", "status": 302, "credentialsSent": true },
    { "url": "…", "status": 200, "credentialsSent": false }
  ],
  "response": {
    "status": 200,
    "statusText": "OK",
    "durationMs": 184,
    "bytes": 18234,
    "headers": { "content-type": "application/json" },
    "bodyExcerpt": "first 64 KB as text",
    "bodyTruncated": false
  },
  "parse": { "format": "json", "rowsPath": "data", "rowCount": 120, "columns": ["sku", "on_hand"], "error": null },
  "pages": 1,
  "truncated": false
}
```

Masking rules:

1. By position: the credential header value, the key query parameter value, the basic password (the whole Base64 value), and the Google bearer token become `<SECRET>`.
2. By value: any literal occurrence of the secret, its percent-encoded form, or the Base64 `username:secret` form, anywhere in any address, request header, response header or the body excerpt, becomes `<SECRET>`.
3. `Set-Cookie` response header values are replaced with `<REDACTED>`.
4. Reader identity headers are shown, because the record belongs to that reader (FR-053).

**Copy as cURL** is generated on the server from the masked record:

```text
curl -X GET 'https://inventory.example.com/api/v2/items?status=open' -H 'X-Api-Key: <SECRET>' -H 'Accept: application/json'
```

## 6. Error codes

`refused_path`, `address_not_allowed`, `timeout`, `too_large`, `too_many_redirects`, `http_error` (with status), `unsupported_format`, `rows_not_found`, `parse_error`, `google_unauthorized`, `google_not_found`, `network_error`.

Messages are full sentences for editors. Readers and visitors receive only the state, never the code or message.

## 7. Operational record and metrics

One log entry per fetch: table id (or `preview`), workspace id, kind, outcome code, HTTP status, duration, bytes, row count, pages, `stored` (`hit` \| `stale` \| `miss`), origin of the address. Never logged: paths, query strings, header values, tokens, response content. The shared `fetch` wrapper is called with `silent: true` so its own logging of addresses and headers is skipped.

Metrics: `datatables.fetch` (count; tags `kind`, `outcome`), `datatables.fetch.duration` (timing; tag `kind`), `datatables.load` (count; tag `stored`).

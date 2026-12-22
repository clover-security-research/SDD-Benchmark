# Contract: Outbound Requests to Data Sources

Defines what Outline sends to a data source and which network rules apply. This is the contract that source owners and security reviewers rely on. It is implemented in `server/utils/DataTables/DataTableFetcher.ts` on top of `server/utils/fetch.ts`.

## Request

| Aspect | Rule |
|--------|------|
| Method | `GET` only. |
| URL (connection) | `buildConnectionUrl(baseUrl, path)`. The URL keeps the base scheme, host and port and stays under the base path. Otherwise the request is rejected (FR-013). |
| URL (link) | The editor's `http(s)` URL. |
| URL (Sheets) | `https://sheets.googleapis.com/v4/spreadsheets/{spreadsheetId}/values/{range}?valueRenderOption=FORMATTED_VALUE` |
| Headers | `User-Agent: Outline-/<version>`, `Accept: application/json, text/csv;q=0.9, */*;q=0.1` |
| Auth: bearer | `Authorization: Bearer <secret>` |
| Auth: header | `<authName>: <secret>` |
| Auth: query | `?<authName>=<secret>` appended to the URL |
| Auth: basic | `Authorization: Basic base64(username:secret)` |
| Reader identity | `X-Outline-User-Email: <email>`, `X-Outline-User-Id: <uuid>` of the viewing user. Only for connections with `sendReaderIdentity` (FR-006). Only sent to the connection's origin. |
| Timeout | 15 s for the whole exchange, including the body (FR-016). |
| Body limit | Reading stops at 10 MB (the stream is aborted) (FR-016). |

## Redirects and pagination

| Next hop | Followed? | Credentials and identity sent? |
|----------|-----------|--------------------------|
| Same origin as the connection base | Yes (≤ 5 redirects, ≤ 20 pages, ≤ 5,000 rows) | Yes |
| Different origin (connection) | **No**. Stop and set notice `crossOriginStopped` | — |
| Link table redirect to a public address | Yes (≤ 5) | No credentials exist |
| Any redirect to an internal address (link) | No. The request fails | — |

Next-page discovery, in order: `Link` header with `rel="next"`, top-level `next`, top-level `links.next`. Relative next URLs are resolved against the current URL, then checked against the rules above.

## Network policy (per hop)

| Request kind | Private / loopback / internal | Link-local and metadata (`169.254.0.0/16`, `fe80::/10`, `fd00:ec2::254`, `100.100.100.200`) | Instance `ALLOWED_PRIVATE_IP_ADDRESSES` |
|--------------|-------------------------------|------------------------------------------------|----------------------------------------|
| Link table | Refused | Refused | Not applied |
| Sheets | Refused | Refused | Not applied |
| Connection, host = base host, Reach internal services **on** | Allowed | Refused | Not applied (the deny list must win) |
| Connection, Reach internal services **off** | Refused | Refused | Not applied |
| Rest of Outline | unchanged | unchanged | unchanged (FR-022) |

Every connected address is checked, including after DNS resolution on each socket, so DNS answers that change between requests cannot bypass the checks.

## Logging (FR-046)

One `Logger.info("dataTables", "fetch", {...})` entry per fetch with `tableId`, `teamId`, `source`, `status`, `durationMs`, `bytes`, `rows`, `cacheHit` and `host`. Paths and query strings are never logged, and neither are credentials or identity values.

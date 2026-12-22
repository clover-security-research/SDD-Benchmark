# Contract: Outbound Requests to Sources

**Feature**: `001-live-data-tables` | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R12–R16, R23

This is the interface Outline presents to external sources (customer APIs, public files, Google Sheets). Implemented by `server/utils/dataTables/DataTableFetcher.ts` on top of `server/utils/fetch.ts`.

## Request shape

| Item | Value |
|---|---|
| Method | `GET` |
| `User-Agent` | `outlineUserAgent` |
| `Accept` | `application/json, text/csv;q=0.9, */*;q=0.1` |
| Redirects | handled manually, max 5 hops |
| Timeout | 15 s per request (each redirect and page) |
| Body limit | 10 MB total per refresh, enforced while streaming |
| Pages | max 20, max 5,000 rows total |

## Sign-in methods (connection tables)

| `authType` | Sent | Shown in inspector / cURL |
|---|---|---|
| `none` | — | — |
| `bearer` | `Authorization: Bearer <secret>` | `Authorization: Bearer <redacted: connection secret>` |
| `header` | `<authName>: <secret>` | `<authName>: <redacted: connection secret>` |
| `query` | `?<authName>=<secret>` appended | `?<authName>=<redacted: connection secret>` |
| `basic` | `Authorization: Basic base64(user:secret)` | `Authorization: Basic <redacted: connection secret>` |
| Sheets | `Authorization: Bearer <google token>` | `Authorization: Bearer <redacted: Google access token>` |

## Reader identity

When `sendReaderIdentity` is on and a signed-in reader triggers the request: `X-Outline-User-Email: <email>` and `X-Outline-User-Id: <uuid>`. Never sent by background refresh, shares or exports. Never written to logs.

## Following redirects and next links

- Next link sources: `Link: <…>; rel="next"` header, top-level `next`, or `links.next` (string URL).
- Connection tables: a hop is followed only if scheme, host and port equal the base address; otherwise stop, keep rows read so far, record notice `crossOriginRedirect` / `crossOriginNextLink`. Credentials and identity headers are sent only on same-origin hops.
- Quick tables: each hop's URL must be `http(s)` and resolve to public addresses; otherwise the whole refresh fails with the public-addresses message.

## Network policy

| Source | Private addresses | Instance allowlist | Link-local / metadata / unspecified |
|---|---|---|---|
| Connection, Reach internal services **on** | allowed | honored | always refused |
| Connection, Reach internal services **off** | refused | honored | always refused |
| Quick link | refused | ignored | always refused |
| Google Sheets | refused | ignored | always refused |

## Response handling

- `2xx` → parse; other statuses → `status: error` with the status in the snapshot; previous rows kept.
- JSON: rows from `rowsPath`; CSV: first row is headers; HTML or unknown → parse error.
- Over 5,000 rows → cut, `truncated: true`.

## Logging (FR-049)

One `Logger.info("dataTables", "fetch", …)` per refresh with `{ tableId, sourceType, status, durationMs, bytes, rows, cache: "hit" | "miss" }`. URLs are not logged; no secrets, tokens or reader identity.

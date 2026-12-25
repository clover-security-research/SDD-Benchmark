# Contract: Fetch pipeline and sharing key

## Sharing key

`sharingKey = sha256(JSON.stringify([teamId, kind, ...parts]))`, where:

- connection: `["connection", connectionId, finalRequestUrl, format]`, plus `viewerId` when `sendReaderIdentity`
- link: `["link", finalRequestUrl, format]`
- sheets: `["sheets", spreadsheetId, range, authorId]`

`finalRequestUrl` is the base address plus path and query, normalized (lowercase host, default ports dropped, query unsorted) and never contains credentials. Credentials supplied through a query-string API key are excluded from the key and from every log and snapshot.

## Pipeline

1. Authorize caller, resolve document, find table in the document.
2. Check instance flag, connection (same team, not deleted), Sheets claim and author eligibility.
3. Compute key. Return the stored result when `expiresAt` is in the future (cache hit).
4. Otherwise take the Redis lock for the key and re-check. Fetch with `DataTableFetcher`. Persist atomically in one upsert. Release the lock.
5. On failure keep the previous rows, store the redacted inspection and short error code.
6. Emit one structured log line: `tableId`, `sourceType`, `status`, `durationMs`, `bytes`, `rows`, `cache: hit|miss`. No URLs with query strings, no secrets.

## Fetcher limits and rules

| Rule | Value |
|---|---|
| Timeout | 15 s per request |
| Body | 10 MB, enforced while streaming |
| Redirects | at most 5, each hop re-validated |
| Pages | at most 20, via `Link: rel="next"` or top-level `next` / `links.next` |
| Rows | at most 5,000, `truncated` flag |
| Origin | credentials and identity headers only to the connection's origin; cross-origin next or redirect refused for connection tables |
| Addresses | loopback, link-local, metadata always denied; private only for admin connections with the preference on, and subject to operator allowances; quick links never private |
| Inspector body | first 64 KB |

## Refresh job (`RefreshDataTablesTask`, every 5 minutes)

Selects results where `expiresAt < now`, `viewerId IS NULL`, `lastViewedAt` within 7 days, `minIntervalMs` not null, bounded by a per-run limit and ordered by oldest expiry. Sheets rows are skipped when the claim owner is not `connected` and active. Each fetch uses the same pipeline.

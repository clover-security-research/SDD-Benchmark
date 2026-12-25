# Contract: Source Requests

Rules for everything Outline sends to a source, including Test and preview. Implemented in `server/utils/dataSources/`.

## Building the URL

1. Reject a path that contains a scheme, host, backslash, control character, fragment, or leading `//`.
2. Decode percent-encoding repeatedly until it stops changing (at most 5 times; reject if it still changes). Reject any `.` or `..` segment found at any step, split on `/` and `\`. Other encoded characters, such as `%2F`, are allowed and sent as written.
3. Join to the base URL, parse, and check that the origin is equal and that the path equals the base path or starts with it plus `/`.
4. Reject a path that already has the connection's API-key query parameter.

## Requests

- `GET` only. `Accept: application/json, text/csv;q=0.9, */*;q=0.1`. No cookies are stored or sent.
- With Send reader identity: `X-Outline-User-Email` and `X-Outline-User-Id`, from the authenticated user, only to the connection's own origin beneath its base path.

## Credentials by hop

| Hop | Secret and identity | Private addresses |
| --- | --- | --- |
| Connection origin, beneath the base path | Sent | If permitted below |
| Same origin, outside the base path | Request refused | — |
| Redirect to another origin | Not sent; API-key parameter removed | Never |
| Next link to another origin or outside the path | Not followed | — |
| Quick link, any hop | None exist | Never |
| Google | Bearer token to `sheets.googleapis.com` only; redirects refused | Never |

A redirect that returns to the connection's origin is treated by the first two rows. A change from `https` to `http` is another origin.

## Addresses

Checked on the address used for the connection, for every request, page and redirect, in this order:

1. **Permitted internal connection only**: an address in `ALLOWED_PRIVATE_IP_ADDRESSES` is allowed.
2. Loopback, link-local, unspecified, multicast and metadata addresses are refused, including `169.254.169.254`, `fd00:ec2::254` and `100.100.100.200`, and their IPv4-mapped forms.
3. **Permitted internal connection, self-hosted only**: `10/8`, `172.16/12`, `192.168/16`, `100.64/10` and `fc00::/7` are allowed.
4. Any other address that is not public unicast is refused.

A connection is a *permitted internal connection* when Reach internal services is on **and** an admin has confirmed it. If either is missing, only public addresses are allowed, even those the operator has listed.

If a host resolves to several addresses, one refused address refuses the request.

## Limits

| Limit | Value | Effect |
| --- | --- | --- |
| One request, including its redirects and body | 15 s | Refresh fails |
| One refresh, all pages | 60 s | Refresh fails |
| Decompressed data, all pages | 10 MB | Reading stops, refresh fails |
| Redirects per request | 5 | Refresh fails |
| Pages | 20 | Rows kept, notice shown |
| Rows | 5,000 | Rows cut, notice shown |
| Preview | First page, 50 rows | |

## Pagination

Order of use: `Link: rel="next"`, then a root `next`, then `links.next`. A body value counts only if it is a string that is an absolute HTTP URL or starts with `/` or `?`. The API-key parameter is removed from it and added again when sending. A URL already fetched ends pagination normally. Rows are counted for each row list that a table uses; fetching continues while any of them is below 5,000.

## Before each request

The fetcher checks again, from the database: the feature is on, the connection exists with the same `settingsVersion`, the team preference, and for Sheets the grant, author and link.

## After a failure

- Automatic attempts wait for the longer of the table's interval and `Retry-After`.
- `google_reconnect` and `google_no_access` stop automatic attempts and set `unavailableAt`. Refresh now, or connecting the account again, tries once more; success clears `unavailableAt`.

## Error codes

| Code | Meaning |
| --- | --- |
| `blocked_address` | Not a permitted address. The message never includes the resolved IP |
| `path_not_allowed` | Outside the base URL |
| `timeout`, `too_large`, `too_many_redirects` | Limits |
| `connection_failed`, `tls_failed` | Network |
| `http_error` | Status outside 200–299, with the status |
| `rate_limited` | 429, with the wait time |
| `not_supported`, `parse_failed`, `row_path_missing` | Content |
| `google_reconnect`, `google_no_access`, `range_missing` | Sheets |

Only the code, status and fixed text are stored, logged or shown. Original error messages are discarded because they can contain URLs.

## Request record

```ts
interface DataTableRequestRecord {
  method: "GET";
  url: string;
  requestHeaders: [string, string][];
  status: number | null;
  durationMs: number;
  responseHeaders: [string, string][];
  /** Redacted first, then cut to 64 KB. */
  body: string;
  bodyTruncated: boolean;
  /** Later redirects and pages, without bodies. */
  hops: { url: string; status: number | null; durationMs: number }[];
  parse: { format: "json" | "csv" | "sheet"; rows: number; columns: number } | { errorCode: string };
}
```

The body shown is from the failing request, or the first page on success. Placeholders are `{{TOKEN}}`, `{{API_KEY}}`, `{{USERNAME}}`, `{{PASSWORD}}`, `{{GOOGLE_ACCESS_TOKEN}}` and `{{COOKIE}}`.

Copy as cURL is built in the client from this record. Every argument is single-quoted, with `'` written as `'\''`, and line breaks in values are refused.

## Logs and metrics

Each fetch logs the document and table ids, source type, status, error code, duration, bytes, row count and whether a stored result was used. Metrics: `data_tables.load` (tags: source type, served from), `data_tables.fetch` (source type, outcome) and `data_tables.fetch.duration`.

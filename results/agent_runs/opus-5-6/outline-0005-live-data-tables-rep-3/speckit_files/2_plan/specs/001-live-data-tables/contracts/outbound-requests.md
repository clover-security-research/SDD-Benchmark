# Contract: Outbound Requests to Sources

What a source can expect, and what `DataTableClient` must refuse. Numbers in parentheses are requirements.

## Request

`GET` only (FR-015), no body.

| Header | Value |
|---|---|
| `Accept` | `application/json, text/csv;q=0.9, */*;q=0.1` |
| `User-Agent` | Existing `outlineUserAgent` |
| `Authorization` | Bearer or Basic, for those sign-in methods |
| `<authName>` | For an API key in a header |
| `X-Outline-User-Email`, `X-Outline-User-Id` | Only with **Send reader identity**, from the session (FR-038) |

Google Sheets: `GET https://sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}` with formatted values.

## Building a connection URL (FR-014)

1. Split the editor's path at the first `?`.
2. Refuse control characters, backslash, `#`, a scheme, a leading `//`, and `@` before the first `/`.
3. Decode the path part repeatedly until it stops changing. Refuse it if any stage has a `.` or `..` segment, a backslash, or an encoded slash.
4. Append it to the base path with exactly one `/`.
5. Parse the result. The origin must equal the connection's, and the path must equal the base path or start with it plus `/`.
6. Refuse a query parameter with the same name as the connection's key parameter.
7. Add the key parameter, if used.

| Base | Path | Result |
|---|---|---|
| `https://a.co/v1` | `/stock?w=RTM` | `https://a.co/v1/stock?w=RTM` |
| `https://a.co/v1` | `stock` | `https://a.co/v1/stock` |
| `https://a.co/v1` | `/../admin`, `/%2e%2e/admin`, `/%252e%252e/admin` | Refused |
| `https://a.co/v1` | `//b.co/x`, `https://b.co`, `@b.co/x`, `/a%2f..%2fb` | Refused |

## Redirects (FR-018)

- At most 5 per request, each a new `GET` with a new address check.
- Same origin: credentials and identity are sent.
- Other origin: neither is sent, for that hop and all later hops. The redirect is refused if its URL contains a secret or identity value in any encoded form.
- Internal addresses stay limited to the connection's own origin.

## Pages (FR-017)

- Next page from `Link: rel="next"`, then top-level `next`, then `links.next` (a string or `{ "href" }`).
- Must be on the origin of the first request, and under the base path for connections. Otherwise stop with a notice.
- Stop at 20 pages, at a page already visited, or when every row location in use has 5,000 rows.

## Limits (FR-019)

| Limit | Value | Result |
|---|---|---|
| Each request, including its body | 15 seconds | `timeout` |
| Whole load | 5 minutes | `timeout` |
| Decompressed bytes, all pages | 10 MB | Stop reading, `too_large` |
| Rows | 5,000 | Cut, with a notice |

If any page fails, the whole load fails and the last good result stays.

## Addresses (FR-025 to FR-030)

Checked on the address being connected to, for every request, redirect and page. Policy table in [research R9](../research.md#r9-outbound-requests). A refusal returns `blocked_address` with no response content. Editors are told whether the internal-access setting is the cause; the resolved address is not shown.

## What is recorded

- **Inspection**: masked before storage. Header names and positions are kept.
- **Log**: table id, source type, status, duration, size, row count, whether a stored result was used. Never URLs with queries, headers, emails, rows or raw error messages.

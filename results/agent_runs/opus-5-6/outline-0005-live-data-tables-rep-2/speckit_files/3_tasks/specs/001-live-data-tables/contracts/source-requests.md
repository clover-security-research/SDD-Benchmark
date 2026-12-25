# Contract: Requests to Sources

What a source receives, and the limits Outline applies. Implemented by `DataSourceClient`; address rules are in [research R13](../research.md#r13-address-rules).

## Request

```http
GET /v1/stock?warehouse=RTM HTTP/1.1
Host: inventory.example
Accept: application/json, text/csv;q=0.9, */*;q=0.1
User-Agent: Outline-…
Authorization: Bearer …              ← sign-in method
X-Outline-User-Email: ada@example.com   ← only with Send reader identity
X-Outline-User-Id: 0b6c…
```

- Only `GET`. No cookies are sent or kept between requests.
- Identity values come from the authenticated member. Characters not allowed in headers are percent-encoded.

## Building the address

1. Reject a path that starts with a scheme, `//` or `@`, or contains a backslash, control characters or a fragment.
2. Remove one leading `/` and append the path to the base URL. Resolve with the WHATWG `URL` parser.
3. Require the same scheme, host and port, no username or password, and a path that starts with the base path.
4. Repeat check 3 after percent-decoding until the value stops changing, to catch `%2e%2e` and `%252e`.
5. For query-key sign-in, reject a path that already contains the parameter, compared after decoding and ignoring case. Then add the key.

Example: with base `https://inventory.example/v1/`, the paths `../admin`, `%2e%2e/admin`, `//other.example` and `@other.example` are all refused and nothing is sent. `@other.example` would resolve safely to `/v1/@other.example`, but spec US1 scenario 7 requires refusing it.

## Credentials

Decided again for every request in a load, including redirects and pages:

| Target | Secret and identity | Private addresses |
|---|---|---|
| Exact site of the base URL | Sent | If internal reach is on |
| Any other site | Not sent | Never |

- The same host with another port, or `http` instead of `https`, is another site.
- When leaving the site, the sign-in parameter and any copy of the secret are removed from the redirect address.

## Redirects and pages

- Up to 5 redirects per request; `301`, `302`, `303`, `307`, `308`. Only `http` and `https`.
- The next page is taken from `Link: rel="next"`, then a top-level `next`, then `links.next`. Text values only.
- A next page must be on the same site as the page that supplied it. If not, loading stops and the result is marked partial (`other_site`).
- An address already visited in this load ends it (`loop`).
- Stops at 20 pages (`page_limit`) or 5,000 rows (`row_limit`).
- If a later page fails, the whole load fails and the last good result stays.

## Limits

| Limit | Value | Counted |
|---|---|---|
| One request | 15 seconds | DNS, headers and body. Each redirect or page is a request of its own |
| One load | 60 seconds | All pages |
| One load | 10 MB | Decompressed bytes, while receiving |

Reaching a limit aborts the connection. Nothing partly received is stored.

## Response

- Success is any `2xx` with a readable body. `204` gives no rows.
- JSON if the content type or first character says so; otherwise CSV. HTML is refused with a clear message.
- Character set from the content type, else UTF-8.

## Google Sheets

`GET https://sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}` with the holder's token. The host is fixed, redirects are refused and the same limits apply. The first row holds the headers.

`401`, or `invalid_grant` when refreshing the token, marks the account as needing reconnection. `403` and `404` are ordinary failures.

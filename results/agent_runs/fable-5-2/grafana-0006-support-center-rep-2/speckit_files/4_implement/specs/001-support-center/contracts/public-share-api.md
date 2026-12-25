# Contract: Share page and public API

The only part of the feature reachable without signing in (FR-060).

## Link

```text
<root_url>/support/share#gsb_<43 base64url characters>
```

- The secret is the URL fragment. Browsers do not send fragments to servers, so it is absent from
  request paths, queries, access logs and `Referer`.
- 32 random bytes; the server stores only the SHA-256.

## Page

`GET /support/share` serves the application shell to anyone (frontend route with
`allowAnonymous: true`, no navigation chrome). The page reads the fragment and calls the API below.
It shows: the bundle's creation time and expiry, the file list, the viewer, Copy as cURL and
Download. For an encrypted bundle: creation time, expiry and Download only.

## API

Every request carries the token in a header:

```text
X-Grafana-Support-Share-Token: gsb_…
```

| Method and path | Returns |
|-----------------|---------|
| `GET /api/public/support/share` | `{ createdAt, expiresAt, encrypted, sizeBytes, files: [{name, size, kind}] }` (`files` absent when encrypted) |
| `GET /api/public/support/share/files?name=` | One file as inert text, same headers and rules as the signed-in file route |
| `GET /api/public/support/share/download` | The archive (`application/gzip`, or the encrypted form), `Content-Disposition: attachment` |

Nothing else is returned: no bundle identifier, org, creator, label, other links or settings
(FR-037).

Command-line use by a support engineer:

```bash
curl -H "X-Grafana-Support-Share-Token: gsb_…" -o bundle.tar.gz \
  https://grafana.example.com/api/public/support/share/download
```

## Responses

| Status | When | Body |
|--------|------|------|
| `200` | Link active, bundle complete | As above |
| `404` | Header missing or malformed; token unknown; link expired; link revoked; bundle deleted; share links switched off; feature off; file name not in the manifest; file requested on an encrypted bundle | Always `{"message": "Not found"}` |
| `429` | Source over the rate limit | `{"message": "Too many requests"}` with `Retry-After` |

All 404s are byte-identical and take the same code path up to the response (FR-036).

Headers on the page and on every API response:

```text
Cache-Control: no-store
X-Robots-Tag: noindex, nofollow
Referrer-Policy: no-referrer
X-Content-Type-Options: nosniff
```

## Behaviour

- Each request checks the link and bundle in the database; there is no cache. Revocation, bundle
  deletion and expiry apply to the next request on any replica. A download already streaming may
  finish.
- `expiresAt` never changes after creation. `download` increments `download_count` and sets
  `last_download_at`; the metadata and file routes do not.
- Rate limit: 60 requests per minute per source IP, burst 20, counted over all three routes,
  successful or not.
- Each download writes one informational log line with the bundle identifier, org and link label.
  The token and its hash are never logged.

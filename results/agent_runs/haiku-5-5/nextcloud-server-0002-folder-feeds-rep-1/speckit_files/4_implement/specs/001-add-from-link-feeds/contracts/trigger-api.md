# Contract: Trigger Endpoint (public, no session)

**Purpose**: Lets a build pipeline or instrument start a run of a "when triggered" feed without a Nextcloud account (spec User Story 4, FR-027).

## Request

```http
POST /index.php/apps/files_feeds/trigger/{token} HTTP/1.1
Host: cloud.example.com
Content-Type: application/json
X-Files-Feeds-Signature: sha256=<hex HMAC-SHA256 of the raw body>

{"url": "https://ci.example.com/artifacts/build-4711.zip", "fileName": "build-4711.zip"}
```

- `{token}`: the feed's trigger token, shown to folder members as the trigger address (FR-025). It is 256-bit random and identifies the feed. For feeds without a signing secret it is the only protection (see Security properties).
- Body: optional. Empty body means "fetch the feed's saved address with its saved file name" (spec US4 scenario 1).
  - `url` (optional string): an address to fetch for this run only. Checked with the same address rules as a feed (FR-029). The saved address is not changed.
  - `fileName` (optional string): the file name for this run only (FR-028). The saved file name is not changed (spec US4 scenario 3).
  - Any other key is ignored.
- `X-Files-Feeds-Signature`: required when the feed has a signing secret (FR-030). The value is `sha256=` followed by the lowercase hex HMAC-SHA256 of the exact raw body bytes, using the feed's signing secret as the key. The header name and prefix are the contract; a request with no signature when one is required is refused.
- No Nextcloud session, CSRF token or login is needed (FR-027). The endpoint is marked as a public page with CSRF checks off.

## Responses

| Status | Body | When | Run started |
|---|---|---|---|
| `202 Accepted` | `{"status": "queued"}` or `{"status": "pending"}` | Valid request. `pending` means a run of this feed is already queued or running and this request only set the pending flag (spec Edge Cases, FR-018) | Yes, or merged into the queued run |
| `400 Bad Request` | `{"error": "address_refused", "message": "This address can't be reached from Nextcloud"}`, or `{"error": "scheme_not_allowed"}`, or `{"error": "invalid_body"}`, or `{"error": "invalid_file_name"}` | The body's `url` or `fileName` is not allowed, or the body is not valid JSON (spec US4 scenario 7, FR-029) | No |
| `401 Unauthorized` | `{"error": "signature_invalid"}` | Signature missing or wrong (FR-031, FR-030) | No |
| `404 Not Found` | `{"error": "not_found"}` | No feed with this token, or the feed is paused (FR-031, spec US4 scenario 5) | No |
| `429 Too Many Requests` | `{"error": "rate_limited"}` | More than 30 requests in the current minute for this feed (FR-032). The `Retry-After` header is set to the seconds left in the window | No, and the request does not add a run |

Order of checks: feed lookup (404), rate window (429), signature (401), body (400), queue (202). The rate window counts every request to the feed, including unsigned ones (plan.md D9, Open Point 3).

## Notes for callers

- A run started by a trigger is written to the admin audit log with the caller's address (FR-061).
- The response does not say whether the download succeeded. Results are visible in the Feeds tab and the notifications of the feed's creator and members (spec US4 Independent Test).
- Requests to a trigger address are not retried by Nextcloud; the caller decides whether to retry a `429` after `Retry-After`.

## Example (signed request)

Shell, for the feed owner's own verification only. The secret is the feed's signing secret; never commit it.

```sh
BODY='{"url":"https://ci.example.com/artifacts/build-4711.zip"}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$FEED_SIGNING_SECRET" | sed 's/^.* //')
curl --silent --show-error --write-out '\n%{http_code}\n' \
  --request POST \
  --header 'Content-Type: application/json' \
  --header "X-Files-Feeds-Signature: sha256=$SIG" \
  --data-binary "$BODY" \
  "https://cloud.example.com/index.php/apps/files_feeds/trigger/$FEED_TOKEN"
```

Expected: `202` with `{"status":"queued"}`. Without the header on a signed feed: `401`.

## Security properties

- The token alone does not authorise a run of a feed that has a signing secret. The signature is required (FR-030).
- For a feed without a secret, the token is the only protection, so it is treated as sensitive (spec Assumptions "Unsigned triggers").
- A `url` override never sends the feed's saved sign-in details to a different host (spec Assumptions "Sign-in host binding", plan.md D8).
- The `url` override is checked with the feed's address rules, so an unauthenticated caller cannot reach internal hosts that the feed itself could not reach (spec Assumptions "Address rules for trigger overrides").

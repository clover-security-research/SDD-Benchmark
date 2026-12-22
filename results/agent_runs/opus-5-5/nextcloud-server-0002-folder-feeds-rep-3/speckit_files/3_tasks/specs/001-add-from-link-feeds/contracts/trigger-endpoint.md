# Contract: Feed trigger endpoint (unauthenticated)

User-facing interface for build systems (US4, FR-022…FR-026). Implemented by
`apps/files/lib/Controller/FeedTriggerController.php`.

```
POST /ocs/v2.php/apps/files/api/v1/feeds/trigger/{token}
OCS-APIRequest: true
Content-Type: application/json            (optional; empty body allowed)
X-Nextcloud-Signature: sha256=<hex>       (required iff the feed has a signing secret)
```

Attributes: `#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection(action: 'files_feed_trigger')]`,
`#[OpenAPI(scope: OpenAPI::SCOPE_DEFAULT)]`. No session, no cookies used.

## Body (optional, JSON object)

| Field | Type | Rules |
|---|---|---|
| `url` | string | Normalised like an interactive URL. **No secret**: origin must equal the saved URL's origin, else 400 `url_not_allowed`. **Valid signature**: any origin, but must pass the address check before anything is fetched; saved credentials are sent only if origin equals `credentials_origin` |
| `name` | string | Plain file name: `IFilenameValidator::validateFilename()` must pass, no `/` `\`, not `.`/`..`, not hidden; must not equal another existing node in the folder (other than the feed's file) → 400 `invalid_name` / 409 `name_conflict` |

Unknown fields are ignored. Body > 16 KiB → 400. Non-JSON non-empty body → 400.

## Processing order

1. Feature switches off → **404**.
2. `sha256(token)` lookup; not found / paused / `schedule_type != trigger` → **404** (identical body, brute-force
   attempt registered).
3. Per-feed rate limit 30/min → **429**.
4. Secret set: header missing / malformed / `!hash_equals(hmac_sha256(rawBody, secret), hex)` → **401**,
   nothing queued.
5. Body validation (`url`, `name`) → **400/409**.
6. Queue or coalesce run (`origin=trigger`, client IP from `IRequest::getRemoteAddress()`) → **202**.

The creator access check (FR-040) and the run-time address check (FR-031) happen in the run, not here; their
failure is reported via the feed's last run, notifications and audit, never in the trigger response.

## Responses (OCS envelope)

| HTTP | `ocs.data` |
|---|---|
| 202 | `{ "status": "queued" }` (also when coalesced into a pending run) |
| 400 | `{ "error": "invalid_body" \| "url_not_allowed" \| "invalid_url" \| "address_not_allowed" \| "invalid_name" }` |
| 401 | `{ "error": "invalid_signature" }` |
| 404 | `{}` |
| 409 | `{ "error": "name_conflict" }` |
| 429 | `{}` |

## Examples

```sh
# Saved URL
curl -fsS -X POST -H 'OCS-APIRequest: true' "$TRIGGER_URL"

# Per-build artefact on the same site, custom name
curl -fsS -X POST -H 'OCS-APIRequest: true' -H 'Content-Type: application/json' \
  -d '{"url":"https://ci.nordwind.example/job/nightly/123/artifact/report.pdf","name":"report-123.pdf"}' "$TRIGGER_URL"

# Signed
BODY='{"url":"https://artefacts.example.net/x.pdf"}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
curl -fsS -X POST -H 'OCS-APIRequest: true' -H "X-Nextcloud-Signature: sha256=$SIG" -d "$BODY" "$TRIGGER_URL"
```

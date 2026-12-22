# Contract: Embed Codes, Public Links and Unsubscribe Tokens

## Public link (FR-043, FR-048)

- **Format**: `{SPACE_BASE_URL}/dashboards/{anchor}`.
- **anchor**: `DeployBoard.anchor` for the dashboard, a `uuid4().hex` of 32 hex characters, so it cannot be guessed. The `apps/space` loader validates it with `/^[a-f0-9]{32}$/`.
- **Rotate**: writes a new `anchor`. The old anchor then matches no `DeployBoard` row and gets the uniform 404 on its next request, with no caching delay. `WorkspaceDashboard.publication_generation += 1`.

## Embed code (FR-044, FR-048, FR-049)

- **Issued by**: `POST /api/workspaces/{slug}/dashboards/{id}/public/embed-code/`, for owners and editors while public access is on.
- **Token**: `django.core.signing.TimestampSigner(salt="plane.dashboards.embed").sign_object({"d": "<dashboard uuid>", "g": <int generation>}, compress=True)`. It is URL-safe base64 with an embedded timestamp and an HMAC-SHA256 signature keyed by `SECRET_KEY`.
- **URL**: `{SPACE_BASE_URL}/dashboards/embed/{token}`.
- **Snippet**: `<iframe src="{url}" width="100%" height="600" frameborder="0" loading="lazy" referrerpolicy="no-referrer" title="{escaped dashboard name}"></iframe>`.
- **Lifetime**: `unsign_object(token, max_age=365*24*3600)`. `expires_at` is returned at issue time.
- **Validity** (checked in this order; any failure gives the uniform 404):
  1. The signature is valid and the token has not expired.
  2. `get_public_status(d)` (Redis `dash:pub:{d}`, TTL 60 s, rebuilt from the database on a miss) has `live == true`.
  3. `g == status.generation`.
- **Revocation latency**:
  - Rotate, public off, delete, ownership transfer, owner removed or deactivated, workspace feature flag off, workspace public switch off, and instance public switch off all delete `dash:pub:*` on commit.
  - The workspace-wide and instance-wide switches delete by scanning the dashboard IDs of the affected workspaces with `is_public = true`. For the instance switch, every workspace is affected; the status also reads the instance value each time it is rebuilt.
  - If a delete is missed, entries still expire within 60 s, so links stop within 1 minute (SC-010).
- **Signing-key rotation**: changing `SECRET_KEY` invalidates every embed code. This is documented operator behaviour.

## Unsubscribe token (FR-039)

- **Format**: `{recipient_id}.{mac}`.
  - `mac = base64url(HMAC-SHA256(k, f"{recipient_id}:{unsubscribe_nonce}"))`, unpadded.
  - `k = HKDF-SHA256(SECRET_KEY, info=b"plane.dashboards.unsubscribe")`.
- **Link**: `{SPACE_BASE_URL}/dashboards/unsubscribe/{token}`. The page auto-POSTs to `/api/public/dashboards/unsubscribe/`.
- **Header**: `List-Unsubscribe: <{API_BASE_URL}/api/public/dashboards/unsubscribe/?token={token}>, <{link}>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`. The one-click form sends the token as a query parameter and accepts POST only.
- **Verification**: parse `recipient_id`, load the row (not deleted), recompute the MAC, and compare with `hmac.compare_digest`. On success, set `unsubscribed_at = now()` if it is unset.
- **Scope**: only that recipient row, which is one address on one digest. Forwarding the link can only unsubscribe that address.
- **Invalidation**: deleting the recipient row or regenerating `unsubscribe_nonce` invalidates the token.

## Secrets at rest (FR-024)

- **Header value**: `Fernet(base64url(HKDF-SHA256(SECRET_KEY, info=b"plane.dashboards.external-header", length=32)))`.
- **Strict helper**: `utils/dashboards/secret_box.py` exposes `seal(str) -> str` and `open(str) -> str`, and raises `SecretUnavailable` on failure. A widget whose secret cannot be decrypted (for example after `SECRET_KEY` rotation) behaves as `credentials_needed`.

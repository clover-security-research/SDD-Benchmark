# Connected Apps API Contract

This proposed contract covers the app-to-Zulip request and claim flow and the signed rotation callback. Browser management endpoints use the signed-in Zulip session and remain in Zulip's JSON view layer; they are not an alternate app authentication API. Publish the external operations in `zerver/openapi/zulip.yaml` and document them in `api_docs/` during implementation.

## Authentication and organization boundary

- App request operations are sent to the organization's Zulip base URL, which selects the realm. They do not require a pre-existing Zulip API credential.
- The request creation response contains a random private claim credential. App update, status, and claim operations require it as `Authorization: Bearer <claim_credential>`. Store only its digest; do not log it.
- After approval, issued Zulip API credentials use the existing supported credential inputs. The app uses the credential owner's email as the Basic-auth username and the token secret as the password, or an existing equivalent API credential input where supported. Channel and scope restrictions apply identically across those inputs.
- Approval URLs open in a browser and require a signed-in user in the selected organization. App request and claim credentials do not authorize browser approval.

## Start an app request

`POST /api/v1/connected-apps/requests`

Example request:

```json
{
  "app_name": "Build notifier",
  "permissions": ["messages:send", "channels:read"],
  "stream_ids": [12, 19],
  "expires_at": "2027-03-22T00:00:00Z",
  "rotation_interval_days": 30,
  "rotation_destination": "https://integrator.example/zulip/rotate"
}
```

`stream_ids`, `expires_at`, rotation settings, and destination are optional. The permission list must contain valid catalog entries. If expiry is omitted, the issued connection defaults to 90 days after approval; an organization maximum may shorten it. The user cannot approve an expiry beyond that maximum. Validate request destinations as HTTPS; final approval still requires the proposed scope and channels to be grantable by the selected token owner.

Successful response (`201 Created`):

```json
{
  "request_id": "opaque-request-id",
  "approval_url": "https://example.zulipchat.com/connected-apps/approve/opaque-request-id",
  "claim_credential": "one-time-returned-private-value",
  "expires_at": "2026-12-23T00:00:00Z",
  "request_version": 1
}
```

The private claim credential is shown only in this response. The app must retain it securely. The approval page shows the complete current request and whether any requested access requires an authorized approver.

## Update a pending request

`PATCH /api/v1/connected-apps/requests/{request_id}`

Authentication: claim credential.

The app may update the name, permissions, channels, expiry, or rotation destination while the request is awaiting user or administrator action. The server validates the full replacement request, increments `request_version`, and makes the latest request visible to the requester and approvers. It does not create a partial grant. Once the initial request is approved or declined, updates are rejected; an already-connected app uses a separate access-upgrade request.

Successful response (`200 OK`):

```json
{
  "request_id": "opaque-request-id",
  "status": "pending",
  "request_version": 2,
  "expires_at": "2026-12-23T00:00:00Z"
}
```

## Read request status

`GET /api/v1/connected-apps/requests/{request_id}`

Authentication: claim credential.

Returns one of `pending`, `approved_unclaimed`, `claimed`, `declined`, or `expired`, plus the current request version and expiry. It never returns an API token secret. Pending requests expire 24 hours after creation. A claim attempt after expiry cannot issue a credential.

## Claim an approved connection

`POST /api/v1/connected-apps/requests/{request_id}/claim`

Authentication: claim credential.

When the request is approved and has not already been claimed, the server atomically marks it claimed and returns the approved credential once (`200 OK`):

```json
{
  "status": "connected",
  "claimed": true,
  "credentials": {
    "email": "token-owner@example.com",
    "api_key": "one-time-returned-token-secret",
    "site": "https://example.zulipchat.com",
    "expires_at": "2027-03-22T00:00:00Z"
  }
}
```

Before approval the operation returns `202 Accepted` with `{"status":"pending"}`. A repeated claim returns `409 Conflict` with `{"status":"already_claimed"}` and no secret. Declined requests return `403 Forbidden`; expired requests return `410 Gone`. For an access-upgrade request, a successful claim/status response confirms the approved upgrade but never returns a replacement secret because the existing app credential remains in use.

Claim is deliberately one-time: if an app loses the successful response, it must ask the requester/token owner to rotate the connected-app credential. The API never offers a recovery read of a secret.

## Signed rotation callback

Zulip sends an HTTPS `POST` to the configured destination after an automatic replacement credential is ready. The payload is JSON and includes event type, app/token name, credential-owner email, new API secret, expiry, and rotation time. It must not extend the pre-existing expiry or organization maximum lifetime.

Headers:

- `X-Zulip-Timestamp`: Unix timestamp in seconds.
- `X-Zulip-Signature`: `sha256=<hex HMAC-SHA256>` over `<timestamp>.<raw request body>`, using the signing secret shown once when rotation is enabled.

Only a 2xx response confirms delivery. Redirects are rejected and are not followed. Requests use bounded connection/read timeouts. Resolve and validate the destination address at configuration and delivery time; reject loopback, private, link-local, and other non-public destination addresses. Retry the same pending secret up to five attempts over two hours. After a successful response, atomically activate the new credential and retain the previous secret for 24 hours. Failed final delivery leaves the old secret active if it has not otherwise expired and notifies its owner.

An explicit test delivery uses the same HTTPS, signature, redirect, timeout, and destination checks, but carries no live API credential. Its response status and a bounded, sanitized response body are shown only to the authorized token owner.

## Scope and channel contract

The scope names and action meanings are exactly those in the feature spec's Scope Catalog. A scoped token grants only its listed permissions and the current access of its token owner. If the token has an allowed-channel list, it cannot read or send message content outside it, receive out-of-scope live message events, access direct messages, or send to a different channel. Channel metadata returned to a restricted token is limited to allowed channels where relevant. Upload creation requires `messages:send`; a later message send must target an allowed channel. Downloading an existing uploaded file requires `uploads:read` and the owner's normal file access.

Every authenticated API action, including event registration, file upload/download, and incoming webhooks, is mapped to catalog permissions. A scoped credential is denied by default on an action that has not been explicitly mapped. The existing Full access key retains the existing behavior and does not use the scoped-token mapping.

## Error behavior

Use Zulip's standard JSON error envelope and HTTP status conventions. Invalid claim credentials return `401 Unauthorized`; malformed or out-of-catalog requests return `400 Bad Request`; request-version conflicts return `409 Conflict`; expired requests return `410 Gone`; rate limits return `429 Too Many Requests`. Errors must not disclose whether a guessed request identifier exists unless a valid claim credential was presented.

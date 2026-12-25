# Contract: Connection requests (unauthenticated start, update, poll; consent page)

**Covers**: FR-016 to FR-025, FR-027, FR-055, User Stories 3, 4 and 7.
**Used by**: third-party apps (start, update, poll) and users in the browser (consent page).

These endpoints are plain Django views, not `rest_path` operations, because `rest_dispatch` refuses `/api` requests without credentials (research F4, D8). All JSON endpoints use the `"result"` envelope.

## Common rules

- The organization is identified by the subdomain of the request, as for all `/api` requests.
- Rate limits (research D19): creation is limited to 20 per organization per hour; polling and updates to 60 per request per hour. Exceeding a limit returns `429` with the existing rate-limit error.
- The poll secret is sent in the `X-Zulip-Poll-Secret` header on every call that uses it. It is never accepted in a URL or body on GET.
- Secrets and poll secrets are returned exactly once, in the response that creates them (the poll secret at start). Hashes are stored; plaintext is never logged.

## `POST /api/v1/app_connection_requests`

Starts a request. No sign-in required (FR-016).

- Body (JSON):
  - `app_name` (string, required, ≤ 60 characters; longer is refused, edge case)
  - `scopes` (array of the nine beta scopes; required unless `channel_ids` is non-empty; empty with no channels is refused)
  - `channel_ids` (array of integers, optional)
  - `expires_in_days` (7, 30, 90, 365) or `expires_at` (ISO 8601, must be in the future; past is refused)
  - `rotation` (optional): `interval_days` (1 to 90) and `hook_url` (https only, FR-031)
- Response `200`:

```json
{
  "result": "success",
  "request_id": "UUID",
  "poll_secret": "…",
  "connect_url": "https://<org>/connect/<request_id>",
  "expires_at": "…"
}
```

- Status after creation: `pending`. No user is known yet, so access cannot be judged at this point. The consent page marks each item `Needs approval` for the signed-in user (FR-019), and the request moves to `needs_approval` when that user chooses **Ask an administrator**. Pending requests expire 24 hours after creation (FR-017).

## `PATCH /api/v1/app_connection_requests/{request_id}`

Updates a request that is still `pending` or `needs_approval` (FR-018, User Story 7 scenario 1).

- Header: `X-Zulip-Poll-Secret` (required; wrong value is refused, FR-023).
- Body: any of `scopes`, `channel_ids`, `expires_at`, `rotation`, `app_name`.
- Refused with `409` when the status is anything else (User Story 7 scenario 2).
- The consent page and the Requests tab show the latest version (FR-027).

## `GET /api/v1/app_connection_requests/{request_id}` (poll and claim)

Returns the status. When the status is `approved`, the same response carries the secret once and moves the request to `claimed` in one conditional update (research D2, FR-023).

- Header: `X-Zulip-Poll-Secret` (required).
- Response while waiting: `{ "result": "success", "status": "pending" | "needs_approval" }`.
- Response on approval (first claim): `{ "result": "success", "status": "approved", "token": { "id", "secret": "zt_…", "expires_at", "rotation_signing_secret"?: "…" } }`. The `rotation_signing_secret` is included only when the connection has rotation set, and only on this first claim.
- Response on a later claim: `{ "result": "success", "status": "claimed" }`, with no token (User Story 3 scenario 4).
- Response when declined: `{ "result": "success", "status": "declined" }`, no token.
- Response when expired: `{ "result": "success", "status": "expired" }`, no token, also when the poll arrives after 24 hours (User Story 3 scenario 5).
- For connections that add access to an existing token (FR-025): after approval, the response is `status: "approved"` with the existing token's `id` and no new secret; the secret is unchanged.

## `GET /connect/{request_id}` (consent page, browser)

- Signed-out users are sent to sign in with the existing login redirect (`zulip_redirect_to_login` in `zerver/decorator.py`), then returned here (User Story 3 scenario 2).
- Shows: app name, requested scopes in plain language, channels, expiry, and the rotation hook destination if any (FR-019, FR-027).
- Items the user cannot grant are marked **Needs approval**. The primary button reads **Connect** when every item is grantable, and **Ask an administrator** otherwise (FR-019, FR-020, User Story 4 scenario 1).
- Shows an error page for an unknown, expired, declined or claimed request, without revealing details of other requests.

## `POST /connect/{request_id}/connect`

Approves as the requester when every item is within the requester's access (FR-020). CSRF-protected.

- Refused if any item needs approval (returns the page with the **Ask an administrator** button).
- On success: token is issued through the approval action (research D7), the request is `approved`, the app's next claim receives it, and the connection appears in the requester's Connected apps list (User Story 3 scenario 3).

## `POST /connect/{request_id}/ask`

Records a request for approval. CSRF-protected.

- Request moves to `needs_approval` (if still `pending`). Every approver receives a Notification Bot direct message naming the requester, the app and linking to the Requests tab (FR-024, FR-054).
- The requester sees the outcome on the consent page and receives a direct message when approved or declined (FR-024).

## Approval and decline (session, see api-tokens-management.md)

- Approvers approve from the Requests tab via `POST /json/app_connection_requests/{id}/decision`.
- Approval by someone other than the requester issues the token as the approver (FR-022). The approver's access is checked against each requested scope and channel; an item the approver cannot grant is refused with a message and no token is created.
- Approval after the owner was deactivated is refused (edge case).
- Two decisions at once: the first is recorded; the second returns `409` and shows the decision already made (edge case).

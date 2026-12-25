# Contract: Connection requests and the connect screen

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

An app starts a connection request, shows its user a link, and polls for the token. The user
approves on the connect screen. Approval is one click when no access needs approval (SC-003).

## 1. App-side API (no authentication)

These endpoints are called by the app, not by a signed-in user. The app authenticates only with
the poll secret it receives.

### Start a request

`POST /api/v1/connection_requests` (proposed path)

Request fields:

| Field | Required | Rule |
|---|---|---|
| `app_name` | yes | At most 60 characters; longer is refused (Edge Cases). |
| `scopes` | yes | Non-empty list from the catalog (FR-002). |
| `channels` | no | Channel names or IDs. Checked against the approver's and requester's access at approval time. |
| `expires_at` | no | Optional. Capped by the organization maximum (FR-051). |
| `rotation_interval_days` | no | 1 to 90 (FR-033). |
| `rotation_hook_url` | no | `https` only (FR-034). |

Response (returned once):

```json
{
  "result": "success",
  "request_id": 123,
  "poll_secret": "<shown only in this response>",
  "connect_url": "https://<org>/connect/123"
}
```

- `connect_url` is the link the app shows its user (FR-020).
- `poll_secret` is known only to the app. Only its hash is stored (data-model.md).
- The request expires 24 hours after creation if it is not approved, declined or claimed (FR-024).

### Update a pending request

`PATCH /api/v1/connection_requests/<request_id>` with `poll_secret` (proposed).

- Replaces scopes, channels, expiry or rotation hook (FR-025).
- Refused in `APPROVED` or `CLAIMED` state, with a message telling the app to submit a new request
  for the existing connection (US7 scenario 2, FR-027).

### Poll for the token

`POST /api/v1/connection_requests/<request_id>/poll` with `poll_secret` (proposed).

| State returned | Response |
|---|---|
| `PENDING` or `NEEDS_APPROVAL` | `{"status": "pending"}`, no token (US3 scenario 5) |
| `APPROVED` (first poll after approval) | `{"status": "approved", "api_token": {"name": ..., "secret": "zt_...", "expires_at": ...}}`, with the secret returned once. For a request that added access to an existing connection (FR-027), `{"status": "approved"}` with no token, because the connection keeps its secret |
| `CLAIMED` | `{"status": "claimed"}`, no token (US3 scenario 6) |
| `DECLINED` | `{"status": "declined"}`, no token (US4 scenario 5) |
| `EXPIRED` | `{"status": "expired"}`, no token (US3 scenario 4) |

The secret is returned in the same transaction that moves the request to `CLAIMED` (data-model.md).
A second poll cannot obtain it again.

## 2. Connect screen (signed-in web page)

Route: `GET /connect/<request_id>` (proposed), a web-session page, not an `/api` path.

- Signed out: the user is asked to sign in, then returned to the same screen (US3 scenario 3).
- Shows, before any approval (FR-021): the app name, each scope in plain words, the channels, and
  the expiry.
- Items beyond the user's current access are marked **Needs approval** and the button reads
  **Ask an administrator** (FR-023, US4 scenario 1).
- Otherwise the button reads **Connect** (FR-022).
- Reflects the latest request contents while pending (FR-025, US7 scenario 1).
- Refuses to show a request that has expired, with a clear status (US4 Edge Cases).

### Actions

| Action | Who | Effect |
|---|---|---|
| Connect | Signed-in user with full access to the request | Moves to `APPROVED`, creates the `CONNECTION` token with the user as owner and requester (FR-022, FR-028) |
| Ask an administrator | Signed-in user lacking some access | Moves to `NEEDS_APPROVAL`, sends a direct message to every approver (FR-031) |
| Approve | Approver (`can_approve_app_connections_group`), on the Requests tab | Moves to `APPROVED`, token owner is the approver (FR-028) |
| Decline | Approver | Moves to `DECLINED`, direct message to requester (FR-031) |

An approver approving their own request is allowed when they hold the required access (Edge
Cases). Approval of an `EXPIRED`, `DECLINED` or `CLAIMED` request is refused (FR-032).

## 3. Approver surfaces

- **Requests tab** (organization settings): lists `NEEDS_APPROVAL` requests with the app name,
  requester, every scope and channel, and the expiry, with Approve and Decline (FR-029, US4
  scenario 3). Non-approvers are refused, both on the tab and on its data (US4 scenario 6).
- **Direct message** from Notification Bot to every approver when approval is needed (FR-031),
  naming the app and requester, with a link to the Requests tab.
- **Requester's Connected apps list**: the connection appears after approval, shown as "approved
  by" the approver where applicable (US4 scenario 4).

## 4. Receipt email

Each new token and approved connection sends a receipt to the token owner listing the name,
scopes, channels, expiry and a ready-to-paste zuliprc (FR-053). The zuliprc contains the secret.
This is a blocking security review item (research.md, R6).

## 5. Disconnect

Disconnecting a connected app revokes its token and removes the connection from every list
(FR-043). Disconnected connections are removed after disconnect (FR-050).

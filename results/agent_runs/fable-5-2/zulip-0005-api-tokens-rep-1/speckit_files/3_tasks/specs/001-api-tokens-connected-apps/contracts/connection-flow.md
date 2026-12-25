# Contract: Connecting an App

The app-facing half of the connection flow (FR-020–FR-035). These endpoints take **no Zulip
credentials**; they are identified by the organization's URL and protected by the poll secret and
by per-IP rate limits. The user-facing half is in [rest-api.md](./rest-api.md).

## Sequence

```text
App                               Zulip                                   User / Approver
 │ POST connection_requests ──────►│
 │◄───── request_id, poll_secret,  │
 │       connect_url               │
 │  (shows connect_url to the user)│◄──────────── opens /connect/<request_id>, signs in
 │                                 │──── connection screen (version N) ──►│
 │ POST …/claim ──────────────────►│                                      │
 │◄───── {"status": "pending"}     │◄──── Connect (version N) ────────────│
 │ POST …/claim ──────────────────►│
 │◄───── {"status": "approved", secret, email, …}      (exactly once)
 │ POST …/claim ──────────────────►│
 │◄───── {"status": "claimed"}
```

When the user cannot grant everything, **Connect** is replaced by **Ask an administrator**; the
request waits in `needs_approval` until an approver approves or declines it, and the app keeps
receiving `pending`.

## `POST /api/v1/api_tokens/connection_requests`

| Parameter | Notes |
|-----------|-------|
| `app_name` | 1–60 characters, one line, no control characters. Shown to users as unverified text. |
| `scopes` | Non-empty list from the catalog. |
| `channel_ids` | Optional list of integers. Not checked against existing channels. |
| `expires_in_days` | Optional, 1–365. Default 90, capped by the organization maximum at approval. |
| `rotation_hook_url` | Optional; `https` only. Shown to whoever approves. |
| `rotation_interval_days` | Optional, 1–90; requires `rotation_hook_url`. |

Response:

```json
{
  "request_id": "k3J…32 characters",
  "poll_secret": "…40 characters",
  "connect_url": "https://example.zulipchat.com/connect/k3J…",
  "expires_at": 1791072000
}
```

- The response is the same whether or not any named channel exists.
- The request expires 24 hours after creation; updating it does not extend that.
- Rate limit domain `api_token_connection_request_create_by_ip`.
- Refused when the feature is turned off for the server.

## `PATCH /api/v1/api_tokens/connection_requests/<request_id>`

Parameters: `poll_secret` (required), and any of `scopes`, `channel_ids`, `rotation_hook_url`,
`rotation_interval_days`.

- Allowed only while the request is `pending` or `needs_approval`.
- Increments `version`. A request that was `needs_approval` returns to `pending`: the requester
  must confirm the new version before approvers can act, and approvers are not notified again.
- Returns `{"version": N}`.

## `POST /api/v1/api_tokens/connection_requests/<request_id>/claim`

Parameter: `poll_secret` (required).

| `status` | Other fields | Meaning |
|----------|--------------|---------|
| `pending` | — | Not approved yet (covers both `pending` and `needs_approval`). |
| `approved` | `secret`, `email`, `user_id`, `site`, `api_token_id`, `scopes`, `channel_ids`, `expires_at` | Returned to exactly one claim, even if several arrive together. |
| `approved` (expansion request) | `api_token_id`, `scopes`, `channel_ids` — **no secret** | The existing token now has the added access. |
| `claimed` | — | The secret was already handed out. |
| `declined` | — | No further detail. |
| `expired` | — | No further detail. |

`email` and `user_id` identify the token's user, which is the approver when an administrator
approved the request.

Rate limit domain `api_token_connection_request_poll_by_ip`.

## Unknown or unauthorised callers

A wrong `poll_secret`, an unknown `request_id`, and a request belonging to another organization all
return the same error (`BAD_REQUEST`, "Invalid connection request"), with no other information.
The poll secret is compared in constant time against its stored hash.

## The connection screen: `GET /connect/<request_id>`

- Requires a signed-in user; otherwise redirects to sign-in and returns afterwards.
- Sent with `X-Frame-Options: DENY` and `Content-Security-Policy: frame-ancestors 'none'`.
- Shows: the app name as plain text labelled as self-declared and unverified; advice to connect
  only apps the user set out to connect; each scope in plain words; the channels the viewer can
  see by name and the rest as a count; the expiry; the rotation hook's destination if any.
- Items the viewer cannot grant are marked **Needs approval**.
- The primary button is **Connect** or **Ask an administrator**; guests and users outside the
  token-creating group see neither.
- Buttons post the `version` the page was rendered with. If the app has changed the request, the
  action is refused and the page reloads to show the new version.
- For an approver opening a `needs_approval` request, the same page is the review screen: it also
  shows the requester, the statement that the app will act as the approver and that its messages
  and changes will appear as theirs, and a highlighted warning on `users:manage` and
  `organization:manage`.
- For an expansion request it shows the connection's existing access and, separately, exactly
  what would be added.

## Notifications

| Event | Recipient | Channel |
|-------|-----------|---------|
| **Ask an administrator** submitted | Every member of the approving group | Notification Bot direct message with a link to the request |
| Approved or declined | Requester | Notification Bot direct message |
| Token issued | Token's user | Connection receipt email (no secret) |
| Connection revoked because the other party was deactivated or changed password | The remaining requester or token's user | Notification Bot direct message |

The app name is embedded in these messages inside a code span, so it cannot add formatting, links
or mentions.

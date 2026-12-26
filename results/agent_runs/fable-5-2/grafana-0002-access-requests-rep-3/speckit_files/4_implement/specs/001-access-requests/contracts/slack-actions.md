# Contract: Slack messages and incoming actions

**Feature**: `001-access-requests` | See [research.md](../research.md) R-21, R-22, R-23.

## Outgoing message

Posted once per request to the policy's contact point (FR-039, acceptance 5.1) with the contact
point's token and recipient.

Content (FR-043 — nothing else leaves Grafana): requester display name, access requested (level and
kind), resource kind and title, duration, justification, link to the request page.

- All user-supplied text is sent as `plain_text` with `&`, `<`, `>` escaped; no mrkdwn, no mentions.
- **With buttons** (a valid Slack binding exists for the contact point): an actions block with
  `Approve` and `Deny`. Each button's `value` is the request UID only. `block_id` is
  `access_request`.
- **Without buttons** (no binding, binding no longer valid, or webhook-URL contact point): the
  message carries the link to the request page only (acceptance 5.5).
- The channel id and message timestamp returned by Slack are stored on the request.
- A failure to post is logged and recorded on the request; the request proceeds (edge case).

After any decision, cancel, lapse, revoke or expiry through any channel the message is updated
(`chat.update`): buttons removed, outcome line added, e.g. `Approved by Jonas Berg · 4h`
(FR-042). Failures to update are logged and do not affect the request.

## Incoming actions

`POST /api/access-requests/slack/actions/:publicId`

- No Grafana session, no CSRF token: this route is authenticated **only** by the Slack signature.
- `Content-Type: application/x-www-form-urlencoded`, field `payload` (Slack `block_actions`).
- Body limit 64 KiB; the raw body is read once and used for the signature.

### Verification order (all must pass; first failure stops processing)

| # | Check | On failure |
|---|---|---|
| 1 | Feature gates on; binding `:publicId` exists and is valid (fingerprint matches contact point) | `404` |
| 2 | `X-Slack-Request-Timestamp` present, numeric, within ±5 minutes | `401` |
| 3 | `X-Slack-Signature` equals `v0=` + HMAC-SHA256(signing secret, `v0:<ts>:<raw body>`), constant-time compare | `401` |
| 4 | Payload parses; exactly one action with `block_id = access_request` and a known `action_id` | `400` |
| 5 | Request (button `value`) exists, belongs to the binding's org, was announced through **this** binding, and payload channel id and message ts equal the stored ones | `200` + ephemeral "This request can't be decided from here" |
| 6 | Email of the clicking Slack user obtained with `users.info` using the contact point's token (never from the payload); the Slack user is not a bot/guest without email | `200` + ephemeral reason |
| 7 | Email matches exactly one user of the org whose email is verified or IdP-asserted | `200` + ephemeral reason |
| 8 | That user passes `Eligibility.canDecide` (not the requester, currently eligible, standing role for elevation, not grant-derived authority) | `200` + ephemeral reason |
| 9 | Decision transaction (same as web) | already decided → `200` + ephemeral with the existing outcome |

Steps 1–4 never reveal whether a request exists. Steps 5–9 answer `200` because Slack requires it;
the explanation goes to the clicking user only. Every rejection is logged with the step that failed
(FR-048) and **no decision is recorded** (FR-040, SC-006).

Accepted decisions are recorded as the matched Grafana user with channel `slack`, then the message
is updated as above.

### Not accepted as proof of anything

The request UID, channel id, message timestamp, user id, user name, team id and any email inside the
payload. They are used only as lookup keys after the signature has been verified.

## Slack app requirements (documented for operators)

- Interactivity request URL: the `requestUrl` shown for the binding.
- Bot token scopes: `chat:write`, `users:read`, `users:read.email`.
- The app's signing secret is entered by an org admin for the contact point.

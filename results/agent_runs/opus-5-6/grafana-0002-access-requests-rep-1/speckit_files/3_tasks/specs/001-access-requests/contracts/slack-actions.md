# Contract: Slack messages and actions

Reasons are in [research R10](../research.md#r10-slack).

## Outgoing message

Blocks built with `plain_text` elements for all user-written text, so markup, links and mentions aren't interpreted. The fallback `text` escapes `&`, `<` and `>`.

Content: requester display name, target title and kind, level or role, duration, justification, and **Open in Grafana**. Nothing else (FR-039).

When buttons are allowed, two more: `action_id` `access_request_approve` and `access_request_deny`. Both carry the same `value`: a random 256-bit token, stored only as a SHA-256 hash in `access_request_delivery`. It contains no request ID.

| Contact point | Message | Updated with outcome |
|---|---|---|
| Token, standard endpoint, signing secret (own or app) | Buttons and link | `chat.update` |
| Token, no signing secret | Link | `chat.update` |
| Token with custom endpoint | Link | No |
| Incoming webhook | Link | No. A webhook can't edit messages; a new message with the outcome is posted |
| Fingerprint changed since confirmation | Link | No |

Updated text: `Approved by Jonas Berg · 4h`, `Denied by …`, `Approved by On-call schedule · 2h`, `Cancelled`, `Expired`. Buttons are removed.

## POST /api/access-requests/slack/actions

Unauthenticated route; the signature is the authentication. `Content-Type: application/x-www-form-urlencoded` with a `payload` field. Customers set this as the Interactivity URL of their Slack app.

The endpoint answers within Slack's three seconds. Follow-up to the user goes to `response_url` as an ephemeral message, only if its host is `hooks.slack.com` over HTTPS.

Checks, in order. Nothing changes until all pass.

| # | Check | On failure |
|---|---|---|
| 1 | Body ≤ 64 KB, per-IP rate limit | `413`, `429` |
| 2 | Both Slack headers present, timestamp within 5 minutes either way | `401` |
| 3 | `payload` parses as `block_actions` with one known action | `401` |
| 4 | Token hash matches a sent delivery with buttons | `401` |
| 5 | HMAC-SHA256 of `v0:<timestamp>:<raw body>` matches, in constant time, using the secret bound to that delivery | `401` |
| 6 | Contact point still exists and its fingerprint equals both the delivery's and the policy's confirmed one | `200`, "Decide in Grafana" |
| 7 | Slack team, channel and message timestamp equal the delivery's | `401` |
| 8 | `users.info` returns an email for the clicking user, who is not a bot or a guest from another workspace | `200`, "Decide in Grafana" |
| 9 | The email matches exactly one enabled Grafana user in the org with a trusted email | `200`, "Decide in Grafana" |
| 10 | The ordinary decision rules, with channel `slack` | `200` with the reason or existing outcome |

All `401` responses are identical. Every rejection is logged with the reason and Slack IDs, never the signature, token or body.

`users.info` is called only on `https://slack.com`, with the contact point's own token. For messages through the Grafana Slack app, step 5 uses `[access_requests] slack_app_signing_secret`.

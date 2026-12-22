# Contract: Slack messages and interactivity

Covers FR-026..FR-029 and FR-031. Design rationale: [research.md R12](../research.md).

## Prerequisites on the contact point

| Contact point (alerting Slack integration) | Message posted |
|---|---|
| bot `token` **and** new secure `signing_secret` | interactive (Approve/Deny buttons), updated on every decision |
| bot `token`, no `signing_secret` | informational + "Open request" link button (URL button, no action), updated on decisions |
| webhook `url` only | informational + link. Not updated (webhooks can't edit) |

Required Slack bot scopes: `chat:write`, `users:read`, `users:read.email`. The Slack app's
*Interactivity Request URL* must be `https://<grafana root_url>/api/access-requests/slack/actions`.

## Outbound: new request message

`chat.postMessage` to the contact point's `recipient` channel, one message per request (FR-026).
Block Kit content:

- header: `Access request: <Kind> <level|role> on <target title>`
- fields: requester display name, duration, justification (truncated to 300 chars), required approvals,
  folder path (titles only)
- actions (interactive only): `approve` (style primary) and `deny` (style danger) buttons.
  `value` = `<namespace>/<requestName>`, `action_id` = `accessrequests_approve` / `accessrequests_deny`
- context: link to `<root_url>/access-requests/<name>?orgId=<id>`

**Never included**: data source URL/database/user, approver/admin emails, requester email (FR-031).

The resulting `channel` and `ts` are stored in `AccessRequest.status.announcement`.

## Outbound: update

`chat.update` with the same blocks, buttons removed once the request is terminal, and a status line:
`Approved by <display name> · <duration>` / `Denied by …` / `Approved by On-call schedule` /
`1 of 2 approvals (Jonas Berg)` / `Cancelled` / `Expired` / `Revoked by …`.

## Inbound: `POST /api/access-requests/slack/actions`

- Unauthenticated (no session). `Content-Type: application/x-www-form-urlencoded`, field `payload`.
- Body limit 64 KiB. Headers `X-Slack-Request-Timestamp`, `X-Slack-Signature`.
- Registered in `pkg/api/api.go` only when the toggle and instance `enabled` are on. Otherwise 404.

Processing order (any failure stops, nothing is written):

| # | Check | On failure |
|---|---|---|
| 1 | timestamp within ±5 min (past) / +1 min (future) | 401, metric reason `stale` |
| 2 | `payload.actions[0].value` parses to `<namespace>/<name>`. The request exists and has an `announcement` with `interactive=true` | 401, `mismatch` |
| 3 | announced contact point still exists, is Slack, same UID **and** version as at posting, has `signing_secret` | 401, `mismatch` |
| 4 | `v0=` + hex(HMAC-SHA256(secret, `v0:{ts}:{rawBody}`)) equals `X-Slack-Signature` (constant time) | 401, `signature` |
| 5 | signature not seen before (remotecache SETNX, TTL 10 min) | 401, `replay` |
| 6 | `payload.container.channel_id` and `.message_ts` equal the announcement | 401, `mismatch` |
| 7 | `users.info(payload.user.id)` with bot token → `profile.email` → exactly one org member | 200 ephemeral "We couldn't match your Slack account to a single Grafana user in this org.", `unmapped` |
| 8 | mapped user passes the decider check (FR-008, FR-010) | 200 ephemeral "You can't decide this request.", `not_approver` |
| 9 | request still `pending` | 200 ephemeral "This request was already <state>." |
| 10 | decision recorded, channel `slack` | 200 ephemeral "Recorded: approved". Message updated asynchronously |

Only `payload.user.id`, `actions[].value`, `actions[].action_id`, `container.*` and `response_url` are
read from the payload. `user.name` and any email fields in the payload are ignored (FR-029).
`response_url` is used only when its host is `hooks.slack.com`.

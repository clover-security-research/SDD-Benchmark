# Contract: Slack interactions and on-call sources

**Feature**: `001-access-requests` | background in [research.md](../research.md) R10 – R12.

## 1. Slack message (outbound)

Posted once per routed request to the channel of the policy's contact point, using that contact point's credentials. Calls go only to `https://slack.com/api/chat.postMessage` / `chat.update` (bot token) or the receiver's own incoming-webhook URL.

Content (all user-supplied text in `plain_text` objects — never mrkdwn):

- requester display name, "outside this organisation" marker if applicable
- kind, target title, level / role, duration
- justification
- **Interactive receivers only** (bot token + registered signing secret): buttons `Approve` / `Deny` with `action_id` `ar_approve` / `ar_deny` and `value` = request UID.
- **All other receivers**: one link button "Open in Grafana" → `/access-requests/:uid`.

Not included: requester e-mail/login, approver identities, data source details, folder contents.

After a final state (any channel) the message is replaced by an outcome line — e.g. `Approved by <name> · 2h` — with no action buttons.

## 2. Slack interaction endpoint (inbound)

`POST /api/access-requests/slack/interactions/:integrationUID` — `application/x-www-form-urlencoded`, field `payload` (JSON). No Grafana session; not subject to cookie-based CSRF handling because no cookie identity is used.

Processing order — a step that fails ends processing with the stated response and **no state change**:

| Step | Check | On failure |
|---|---|---|
| 1 | Body ≤ 64 KiB, read raw before parsing | 413 |
| 2 | Integration exists, has a signing secret, feature enabled for its org | 401 (same body as step 3/4) |
| 3 | `X-Slack-Request-Timestamp` within ± 5 minutes of server time | 401 |
| 4 | `X-Slack-Signature` equals `v0=` + hex(HMAC-SHA256(secret, `v0:` + ts + `:` + rawBody)), constant-time compare | 401 |
| 5 | Signature not seen in the last 10 minutes (replay store) | 200, ignored |
| 6 | `payload.type == block_actions`, exactly one known `action_id`, `payload.team.id` == integration's workspace | 200, ignored |
| 7 | Request (button value) exists in the integration's org, is pending, and was announced through this integration's receiver with this `channel.id` / `message.ts` | ephemeral "no longer available" |
| 8 | Clicker → Grafana user: Slack `users.info` (receiver's bot token) for `payload.user.id` → workspace e-mail → exactly one enabled human Grafana user in the org with that **trusted** e-mail (R11) | ephemeral "could not match your Slack account to a Grafana user" |
| 9 | `decisions.Decide(request, user, verdict, channel=slack)` — identical rules to the HTTP API, including requester ≠ approver and decision-time eligibility | ephemeral reason (not eligible / own request / already decided) |
| 10 | Message updated; `200` | — |

Guarantees:

- Nothing in the payload other than the signed Slack user ID, team ID, channel/message IDs and the button value is trusted; e-mail addresses, names or "approver" fields in a payload are ignored.
- Possession of a request UID, channel ID, integration UID or interaction URL does not allow a decision without the signing secret (FR-048).
- Ephemeral replies are sent to `payload.response_url` only if its host is `hooks.slack.com`.
- Failures in steps 2–4 are indistinguishable from each other to the caller and are counted in a metric (`reason` label) and logged without the body.

## 3. On-call sources (outbound)

| Type | Destination | Admin-supplied | Secret |
|---|---|---|---|
| `pagerduty` | `https://api.pagerduty.com` (fixed) | schedule ID | API key |
| `opsgenie_us` / `opsgenie_eu` | `https://api.opsgenie.com` / `https://api.eu.opsgenie.com` (fixed) | schedule ID | API key |
| `grafana_irm` | admin-supplied stack API URL (guarded) | schedule ID | API token |
| `custom` | admin-supplied URL (guarded) | header name, JMESPath expression selecting a list of e-mail strings | header value |

**Guarded destinations** (`grafana_irm`, `custom`) — enforced on every call, including "Test source":

- `custom` usable only if `[access_requests] oncall_custom_enabled = true`.
- `https` and port 443 only, unless the exact `host[:port]` is listed in `oncall_custom_allowed_hosts` (which may also permit `http`).
- The IP actually connected to must not be loopback, link-local (incl. cloud metadata), private (RFC 1918, RFC 4193), CGNAT, unspecified, multicast or broadcast — unless the host is on the allow-list. Checked at connect time, after name resolution.
- Redirects are not followed (a 3xx is an unusable answer). No environment proxy. No credentials in URLs.
- `GET` only; fixed `User-Agent: Grafana`; only the one configured header is added.
- Total time 3 s; response ≤ 64 KiB; `Content-Type` must be JSON.

**Result**: a set of lower-cased e-mail addresses (≤ 200). The requester is on call iff their **trusted** e-mail (R11) is in the set. Every other outcome — error, timeout, non-2xx, oversize, wrong shape, no trusted e-mail, requester can manage the policy/rule naming the source — is "not on call": the request takes the human path, an `oncall_check_failed` event is recorded where it was a failure, and `grafana_access_requests_oncall_lookup_errors_total{source}` is incremented.

**Test source** — `POST …/oncall/test` (policy or elevation-rule managers only; 5/min per user). Uses stored secrets if the body carries none and the destination is unchanged; otherwise requires them in the body.

```jsonc
// 200
{ "ok": true, "status": 200, "body": "<first 4096 bytes, as text>", "truncated": false, "matchedAddresses": 3 }
// blocked destination
{ "ok": false, "error": "destination_not_allowed" }
```

Never returned: request headers, stored secrets, resolved IP addresses, redirect targets, low-level network error text (only a fixed error code: `destination_not_allowed`, `timeout`, `too_large`, `bad_status`, `unusable_answer`, `unreachable`).

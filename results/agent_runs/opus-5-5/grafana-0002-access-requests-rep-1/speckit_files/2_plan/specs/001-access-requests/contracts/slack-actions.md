# Contract: Slack messages and interactive actions

**Covers**: FR-036–FR-043, Story 4, SC-005 · **Code**: `pkg/services/accessrequests/slack/` · **Research**: [../research.md](../research.md) R11

## Outbound message (on request creation)

Posted once per request to the Slack integration of the policy's contact point (`contactPointUid`).

| Contact point has | Post with | Later updates |
|---|---|---|
| bot `token` + `recipient` | `chat.postMessage` (store `channel`, `ts`) | `chat.update` |
| webhook `url` only | POST webhook | Slack-originated decision: `response_url` (`replace_original: true`); other decisions: follow-up message to the webhook |

Blocks (all user-supplied text in `plain_text` objects; where `mrkdwn` is needed, `&`, `<`, `>` are escaped and `@channel`, `@here`, `@everyone`, `<!…>` are neutralised — FR-037):

1. Header: `Access request: {kind} on {title}` (plain text)
2. Section fields: requester display name, level, duration, folder path, justification
3. Actions:
   - **Verified** contact point (signing secret available): `approve` and `deny` buttons, `value = "{requestUid}"`, `action_id = "accessrequests_approve" | "accessrequests_deny"`, plus an *Open in Grafana* URL button.
   - **Unverified**: only *Open in Grafana* URL button → `{appUrl}/access-requests/{uid}` (FR-040).

After a decision the message is replaced by: `Approved by {displayName} · {duration}` / `Denied by {displayName}` / `Cancelled` / `Expired`, no buttons.

## Signing secret resolution

1. Slack integration secure setting `signingSecret` (new optional field on the Slack contact point; requires the `grafana/alerting` schema change — see research R11).
2. `[access_requests] slack_app_signing_secret` (Grafana Slack app; applies to contact points whose webhook belongs to that app).
3. None → *Open in Grafana* only.

## Inbound: `POST /api/access-requests/slack/actions`

- **Auth**: none (no session, no CSRF token); authenticity comes only from the Slack signature.
- **Content-Type**: `application/x-www-form-urlencoded` with `payload=<json>` (Slack `block_actions`).
- **Headers**: `X-Slack-Signature: v0=<hex>`, `X-Slack-Request-Timestamp: <unix seconds>`.
- **Limits**: body ≤ 64 KB (else `413`); rate limit per source IP 10/s burst 20 and global 100/s (`429`, FR-043).

### Processing order (no side effects until step 4 passes)

1. Read raw body (bounded). Parse `payload` JSON; extract `actions[0].action_id`, `actions[0].value` (request UID), `channel.id`, `message.ts`, `user.id`, `response_url`.
2. Load the request by UID (any org). Unknown → `401` (same as bad signature).
3. Resolve its signing secret from the request's stored `contact_point_uid` (see above). None → `401`.
4. Verify: `abs(now − timestamp) ≤ 300s` and `hmac.Equal("v0=" + hex(HMAC_SHA256(secret, "v0:" + ts + ":" + rawBody)), header)`. Fail → `401`.
5. Check `channel.id == request.slack_channel_id` and `message.ts == request.slack_message_ts`. Mismatch → `200` with ephemeral "This message does not match the request." and no decision.
6. Resolve the Slack user's email via `users.info` (bot token, `users:read.email`). No token, no email, or not exactly one Grafana user with that email → ephemeral "Couldn't match your Slack account to a Grafana user — decide in Grafana: {link}" (FR-041).
7. Apply the same decision path as the web (`service.Decide(ctx, requestUID, userID, outcome, channel=slack)`), which re-checks eligibility (FR-013), excludes the requester (FR-020), and enforces exactly-one outcome (FR-021). Refusals → ephemeral explanation, message unchanged.
8. On success, update the message (see above) and respond `200` with empty body.

### Responses

| Case | HTTP | Slack sees | Logged / counted (`reason`) |
|---|---|---|---|
| Accepted decision | 200 | updated message | `info` decision |
| Bad / missing signature, stale timestamp, unknown request, no secret | 401 | nothing | `warn` + `slack_actions_rejected_total{reason="signature"\|"timestamp"\|"unknown_request"}` |
| Channel/message mismatch | 200 | ephemeral | `mismatch` |
| No user match | 200 | ephemeral | `no_user_match` |
| Not eligible / already decided / feature disabled for org | 200 | ephemeral | `not_eligible` |
| Rate limited | 429 | nothing | `rate_limited` |

Logs never include the signing secret, bot token, or full payload.

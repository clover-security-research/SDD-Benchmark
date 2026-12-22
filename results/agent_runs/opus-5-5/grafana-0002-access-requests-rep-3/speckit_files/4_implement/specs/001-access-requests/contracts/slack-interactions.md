# Contract: Slack Messages and Interactivity Callback

**Feature**: `001-access-requests` | Related: FR-036 – FR-040, US2, [research.md R14](../research.md)

## Contact point extension (alerting)

The Slack integration schema (`github.com/grafana/alerting` → `receivers/slack`, schema v1) gets one new optional field:

| Field | Key | Secure | Description |
|-------|-----|--------|-------------|
| Signing secret | `signingSecret` | yes | Slack app signing secret. Enables Approve/Deny buttons for access requests. The alert notifier ignores it. |

As with every secure field, it is stored encrypted, returned only as "configured", and editable in the existing contact point form. Existing contact points keep working without changes.

**Interactive** contact point = it has a bot `token` **and** a `signingSecret`. All other Slack contact points get link-only messages.

## Outbound messages (Grafana → Slack)

- **Interactive**: `chat.postMessage` to the integration's `recipient`. The returned `channel` and `ts` are stored in `access_request.slack_ref`.
- **Bot token without signing secret**: same as above but without buttons. Updates still work.
- **Webhook URL only**: a single POST with a link-only message. No updates (`slack_ref.updatable=false`).

Block Kit layout (approver card, FR-040). Only approver-level fields are included, never secrets or emails:
```text
header:   "Access request: <Level> on <Title>"            (role elevation: "Role elevation: <Role> in <Org>")
section:  Requester: <name> · Duration: <1h> · Kind · Folder path · Justification (truncated 300 chars, mrkdwn-escaped)
context:  "Needs 2 approvals · Requested 10:42 UTC"
actions:  [Approve (style=primary, action_id=ar_approve, value=<requestUID>)]
          [Deny    (style=danger,  action_id=ar_deny,    value=<requestUID>)]
          [Open in Grafana (url=<appUrl>/access-requests/<uid>?orgId=<org>)]
```
Non-interactive messages contain only the *Open in Grafana* button. All user-provided text is escaped for Slack mrkdwn (`&`, `<`, `>`) to prevent link and mention injection.

After a state change, `chat.update` replaces the actions block with a status line: `Approved by <name> · <duration>`, `Denied by <name>`, `Cancelled by requester`, `Approved by On-call schedule`, `Revoked by <name>`, `Expired`.

## Inbound callback (Slack → Grafana)

`POST /api/access-requests/slack/interactions/{orgId}/{contactPointUid}`
- Content-Type `application/x-www-form-urlencoded` with a `payload` field (Slack's block_actions format).
- No session, no CSRF. The route is excluded from session auth and authenticated **only** by the Slack signature.
- Operators set this exact URL as the Slack app's *Interactivity Request URL*. The access-request policy editor shows it when an interactive contact point is selected. A Slack app has one Interactivity URL, so each interactive contact point needs its own Slack app (documented limitation for v1). This keeps the rule that the request's `slack_ref.contactPointUid` must equal the path's `contactPointUid`.

### Processing order (each step rejects on failure)

1. Feature gates are on for `orgId`. Otherwise `404`.
2. Read the raw body (≤ 64 KiB).
3. Load contact point `contactPointUid` in `orgId` and decrypt `signingSecret`. If it is missing, respond `401` (unsigned contact points never accept callbacks, FR-038).
4. `|now − X-Slack-Request-Timestamp| ≤ 300 s`. Otherwise `401` (US2-4).
5. Compute `v0=` + hex(HMAC-SHA256(secret, "v0:" + ts + ":" + rawBody)) and compare with `X-Slack-Signature` in constant time. If they differ, respond `401`.
6. Replay guard: if the signature value was seen within the last 10 minutes (local cache), respond `200` with no action. The decision layer is also idempotent per `(request, actor)`.
7. Parse the payload. Only `type=block_actions` and `action_id ∈ {ar_approve, ar_deny}` are accepted. `value` = request UID, which must exist in `orgId` with `slack_ref.contactPointUid == contactPointUid`.
8. Resolve the clicker: call `users.info(user=payload.user.id)` with the contact point's bot token and read `profile.email` (needs the `users:read.email` scope). Look up the Grafana user by email (case-insensitive). They must be a member of `orgId`, enabled, and not a service account.
9. Authorize with FR-017 (live approver check, requester excluded).
10. Record the decision with `channel=slack`, then `chat.update` the message.

### Responses

| Situation | HTTP | Slack-visible effect |
|-----------|------|----------------------|
| Bad, missing or old signature, unknown contact point, no secret | 401 | none, nothing recorded (US2-4, SC-004) |
| Clicker unmapped or not an approver (incl. requester) | 200 | Ephemeral via `response_url`: "You are not an approver for this request." (US2-6) |
| Already decided | 200 | Ephemeral: "Already approved by <name>." (US2-7) and the message is refreshed |
| Decision recorded | 200 | Message updated in place (US2-3) |
| Internal error | 200 | Ephemeral: "Could not record your decision, open it in Grafana: <link>" |

The handler replies within Slack's 3-second budget: steps 1–7 run inline, and steps 8–10 run asynchronously with a 10 s deadline, after which the reply comes via `response_url`.

## Metrics and logs

`grafana_access_requests_decision_duration_seconds{channel="slack"}` is observed on a recorded decision. Rejected callbacks are logged at Info as `Rejected Slack interaction` with `reason ∈ {signature, timestamp, replay, unknown_contact_point, not_approver, unmapped_user}`. Payload bodies and tokens are never logged.

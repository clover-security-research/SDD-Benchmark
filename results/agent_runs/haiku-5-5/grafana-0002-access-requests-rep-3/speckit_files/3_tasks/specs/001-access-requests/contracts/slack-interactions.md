# Contract: Slack Interactions

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R-7

Endpoint: `POST /api/access-requests/slack/interactions`. Receives Slack block-action payloads from the Slack app's Interactivity Request URL. Content type `application/x-www-form-urlencoded` with a `payload` field holding JSON.

## Posted message

Posted once per request when the policy has a Slack contact point (FR-036). Via `chat.postMessage` for bot-token contact points, or the incoming webhook for webhook contact points (FR-039).

- Text: plain request summary. The justification is shown as plain text and escaped for Slack mrkdwn (FR-055).
- Buttons: `action_id` is `access_request_approve` or `access_request_deny`. `value` is the request UID only. No secrets, no tokens, no user data beyond the UID.
- Block IDs carry the request UID so a click can be matched to the posted message (FR-041).
- The posted message's `channel` and `ts` are stored on the request (`slack_channel_id`, `slack_message_ts`).

## Verification

1. **Signing secret set on contact point** (FR-040):
   - Require `X-Slack-Signature` and `X-Slack-Request-Timestamp`.
   - Reject if timestamp is more than 5 minutes from now (replay protection).
   - Compute `v0=HMAC-SHA256(secret, "v0:" + timestamp + ":" + rawBody)` and compare in constant time.
   - Missing or invalid → 401, no state change (US4 scenario 2).
2. **No signing secret** (FR-041, legacy contact points):
   - Accept only if the click's `message.ts` and `channel.id` equal the stored `slack_message_ts` and `slack_channel_id` for the request UID.
   - Resolve the Slack user to a Grafana user (below). The user must be a resolved approver for that request, or an org admin who is not the requester.
   - Otherwise do nothing. Respond with an ephemeral message: "You cannot decide this request in Grafana." (US4 scenario 4).
   - This is the deliberate trade-off noted in spec Assumptions; security reviewers must confirm it.

## Identity mapping (FR-042)

1. Use `user.email` from the payload when present.
2. Otherwise call Slack `users.info` with the contact point's bot token and read `profile.email`.
3. Match case-insensitively to a Grafana user email in the request's org. No match → "cannot decide" (US4 scenario 4).

## Decision (FR-043)

- Calls the same service path as the web decision with `channel = slack`.
- Duplicate clicks on a decided request are no-ops and return the current state (edge case; FR-015).
- Target SC-007: reflected in Grafana and in the Slack message within 5 seconds in 95% of cases.

## Message update (US4 scenario 5)

- Replace the message with "Approved by <name> · <time since request>" or "Denied by <name> · <time since request>".
- Use `chat.update` with the stored `channel` and `ts` (bot token), or the `response_url` from the payload (webhook).
- If the message was deleted or the channel renamed, the update fails. The decision still stands and the failure is logged (edge case). The button response tells the user the request is no longer open.

## Responses

| Case | HTTP | Body |
|---|---|---|
| Accepted and decided | 200 | Empty, or `response_action` replacing the message |
| Invalid or missing signature | 401 | Empty |
| Identity not resolved or not an approver | 200 | Ephemeral: "You cannot decide this request in Grafana." |
| Request already decided | 200 | Ephemeral with current outcome |
| Unknown request UID | 200 | Ephemeral: "This request is no longer open." (no existence leak) |
| Malformed payload | 400 | Empty; logged without payload contents |

## Logging

Log the request UID, Slack team ID, channel ID, outcome and result code. Never log the raw payload, tokens, or signing secret (FR-030).

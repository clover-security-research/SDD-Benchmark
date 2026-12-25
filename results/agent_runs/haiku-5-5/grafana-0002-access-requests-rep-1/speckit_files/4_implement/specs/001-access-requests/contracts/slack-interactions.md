# Contract: Slack Approval Messages and Interactions

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R-06)

## Outbound: request message

Posted once per new request to the policy's Slack contact point (FR-026). Uses the Slack Web API `chat.postMessage` with the contact point's token. Updated with `chat.update` on decision, expiry, revoke or cancel.

Message structure (Block Kit, illustrative):

- Section: requester login, kind, target title (escaped), level, duration, justification (escaped and length-limited).
- Link to the request page in Grafana (the approval email also links here, FR-010).
- Actions block with two buttons:
  - **Approve**: `action_id` `access_request_approve`, `value` = request `uid`.
  - **Deny**: `action_id` `access_request_deny`, `value` = request `uid`.

Constraints:
- The `value` carries only the request `uid`. It must not carry tokens, emails, or secrets.
- The stored message reference is `(channel, ts)` on the request (`slackMessage` in the API).

Update after decision: replace the buttons with context, for example `Approved by <name> · <elapsed time>` (US4 independent test). Expired, revoked or cancelled messages show the current state (edge case).

## Inbound: interaction callback

`POST /api/access-requests/slack/interactions`

- Content type: `application/x-www-form-urlencoded` with one form field `payload` containing JSON, as Slack sends it.
- No Grafana session. Authentication is the Slack signature when a signing secret is configured, otherwise the channel and request match (FR-027).

### Verification (in order)

1. Parse the form and the `payload` JSON. Reject malformed input with `400`.
2. Identify the contact point. Match the request `uid` in the button value to a stored request, then the policy's Slack contact point.
3. If the contact point has a signing secret:
   - Require `X-Slack-Request-Timestamp` and `X-Slack-Signature`.
   - Reject when `|now - timestamp| > 300 seconds` (replay protection).
   - Compute `v0=HMAC_SHA256(signing_secret, "v0:" + timestamp + ":" + rawBody)` and compare in constant time with the signature header. Any mismatch → `401`, click refused (FR-027, US4 scenario 4).
4. If no signing secret:
   - Require the click's `channel.id` to equal the stored `slackMessage.channel`.
   - Require the button's request `uid` to match the stored message for that request.
   - Mismatch → `403`, click refused, message unchanged (US4 scenario 5).
5. Identify the Slack user:
   - Use `user.email` from the payload when present.
   - Otherwise call `users.info` with the contact point's token to read the email (FR-028).
   - Map the email to a Grafana user. No match → the click is refused and the user is told the account could not be matched (spec edge case).
6. Check the mapped user is a resolved approver (FR-028) or an org admin (FR-008) and is not the requester (FR-012). Otherwise refuse, and do not change the message (US4 scenario 3).
7. Check the request is still `pending`. If not, make no change and update the message to the current state (edge case).
8. Record the decision with `channel: "slack"` (FR-014). Apply state transitions as in data-model.md.

### Responses

Slack expects a fast response. Respond within 3 seconds:
- Valid decision: `200` with empty body, or a `replace_original` JSON response with the updated message text.
- Refused: `200` with an ephemeral message such as "We could not match your Slack account to a Grafana approver." Use `response_type: "ephemeral"` so the channel does not see the refusal. Status code is `200` for the ephemeral refusal and `401`/`403` only for signature and channel failures.
- Post-decision click: `200`, ephemeral "This request was already approved", and the message is refreshed to the current state.

Long work (apply, update message) runs after the response is sent, through the service, with the result written to the timeline.

## Errors and logging

- Never log the payload in full. Log request `uid`, outcome, and reason code only.
- Never log tokens, signing secrets or raw signatures.
- Metric: `grafana_access_requests_decided_total{channel="slack"}` on success; a separate refusal counter `grafana_access_requests_slack_refused_total{reason}` with bounded reasons: `signature`, `channel_mismatch`, `unmatched_user`, `not_approver`, `self_approval`, `already_decided`.

## Security notes

- Constant-time comparison for signatures.
- Timestamp window to prevent replay.
- Only the request `uid` in button values; no authority is conveyed by the button itself, because the decision is re-checked against the stored approver snapshot.
- The route must not be behind the session middleware, but must be rate-limited by the same mechanism as other public callbacks, if one exists (research.md V-6 scope).

## Compatibility

- Existing Slack contact points keep working without a signing secret (spec assumptions).
- Adding a signing secret later strengthens verification without changing the message format.
- Microsoft Teams buttons are out of scope (FR-047).

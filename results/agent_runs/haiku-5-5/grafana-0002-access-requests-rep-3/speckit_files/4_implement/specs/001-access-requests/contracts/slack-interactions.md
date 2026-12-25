# Contract: Slack Interactions

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R-7

Endpoint: `POST /api/access-requests/slack/interactions`. Receives Slack block-action payloads from the Slack app's Interactivity Request URL. Content type `application/x-www-form-urlencoded` with a `payload` field holding JSON.

## Posted message

Posted once per request when the policy has a Slack contact point (FR-036). Via `chat.postMessage` for bot-token contact points, or the incoming webhook for webhook contact points (FR-039).

- Text: plain request summary. The justification is shown as plain text and escaped for Slack mrkdwn (FR-055).
- Buttons: `action_id` is `access_request_approve` or `access_request_deny`. `value` is the request UID only. No secrets, no tokens, no user data beyond the UID.
- Block IDs carry the request UID so a click can be matched to the posted message (FR-041).
- The posted message's `channel` and `ts` are stored on the request (`slack_channel_id`, `slack_message_ts`).

## Operator setup (both modes)

- Bot-token contact points: the Slack app's Interactivity Request URL must be `<grafana root URL>/api/access-requests/slack/interactions`. The bot token needs `chat:write` and, for identity mapping without an email in the payload, `users:read` and `users:read.email`.
- Webhook contact points: the incoming webhook belongs to a Slack app. Clicks are delivered to that app's Interactivity Request URL, not to Grafana by default. Set that URL to the same endpoint, or Approve and Deny buttons do nothing (research R-7, VERIFY-2). Grafana and the email link remain available for decisions.
- The contact point schema has no signing secret yet (research R-7). Until a `signing_secret` secure field is added, the no-signing-secret path below applies to both modes.

## Verification

1. **Signing secret set on contact point** (FR-040; not available in the current schema, see research R-7):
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

## Implementation decisions

Recorded during Phase 6 (US4). Each item is a decision taken without a product owner, so security review should confirm the ones marked **review**.

- **Secure settings accessor (R-7, T008, T070).** R-7 names `ContactPointService.Decrypt`, but no such method exists. The accessor is `ContactPointService.DecryptedSettings` in `pkg/services/ngalert/provisioning/contactpoints.go`, exposed as `AlertNG.DecryptedContactPointSettings`. `pkg/services/accessrequest/slack.ContactPoints` is the narrow interface, and `pkg/server/bootstrap/wire/sets.go` binds it. `accessrequest` does not import `ngalert`. The accessor does not check the caller's permissions, so callers must never return or log the values.
- **Signing secret not stored (R-7, T070). Gap.** `SlackIntegration` has no `signing_secret` field. The Slack schema lives in the external `github.com/grafana/alerting` module, and I did not verify whether that module accepts an unknown secure key. The handler reads `signing_secret` from the decrypted settings when one is present. No API or UI sets it, so the FR-041 path applies to every contact point today. **Review:** the signature check cannot run until the field exists.
- **Click matching (FR-041, T073). Review.** A click names its request by UID. UIDs are unique across orgs, so the lookup needs no org. When the request stores a channel and timestamp, the click must match both. Webhook posts return no timestamp, so those requests store none and match on UID alone. The UID comes from the button value and the block ID, which the handler checks against each other.
- **Identity (FR-042, T073).** The payload `user.email` is used first. Otherwise `users.info` runs with the bot token, if the contact point has one. Matching is case-insensitive over org users, and disabled users do not match. Slack's `block_actions` payload does not normally include `user.email`, so a webhook contact point without a bot token will usually answer "cannot decide". **Review:** the no-signature path accepts an unsigned email claim, which is the trade-off in the spec's Assumptions.
- **Authorization.** A matched user goes through `Decide` with channel `slack`, so the same approver and admin rules apply as on the web. The requester is refused, as on the web.
- **Message update (US4 scenario 5, T072).** Bot token contact points: `chat.update` with the stored channel and timestamp, after any decision channel. A failed update is logged and the decision stands. Webhook contact points: a Slack click gets `replace_original` in its response. Decisions made in Grafana or by email cannot update a webhook card, because the webhook returns no timestamp and the click's `response_url` expires after 30 minutes. This is a known gap.
- **Posting (T071).** Failures are logged and do not fail the request. Webhook URLs are never logged, and client errors omit them.
- **Outbound calls.** The Slack client uses its own `http.Client` with a 5 second timeout and no redirects, as the alerting Slack notifier does. It does not use the shared `httpclientprovider` that R-8 recommends for on-call calls, so `DataSourceRequestURLValidator` does not run on it. **Review:** whether Slack calls should go through the shared client. The Web API base is fixed to `https://slack.com/api/`, and the contact point `endpointUrl` is not honoured.
- **Responses.** A non-final approval (quorum not met) gets an ephemeral "Your approval is recorded". A duplicate click gets the recorded outcome. An unreadable contact point, including a deleted one, gets "no longer open" and is logged. The contract's status codes are kept: 401 with an empty body, 400 for a malformed payload, 200 otherwise.
- **Logging.** Each click logs the request UID, team ID, channel ID, outcome and error text. The payload, tokens and secrets are never logged. The malformed-payload path logs no detail.
- **Scope.** Only decisions update the Slack card. Revocation, cancellation and the lapse sweep do not.
- **Route placement.** The route is registered on the root router, not inside the signed-in `/api` group, and it stays behind the `accessRequests` toggle.

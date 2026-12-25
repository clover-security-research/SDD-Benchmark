# Contract: Slack messages and button clicks

**Feature**: [../spec.md](../spec.md) (User Story 4, FR-036 to FR-039) | **Research**: [../research.md](../research.md#r12-slack)

## Outbound: the request message

Sent once per request to the policy's contact point (FR-036), through the Slack Web API at `https://slack.com/api` with the bot token of that contact point's Slack integration.

| Contact point's Slack integration has | Org has a signing secret | Message |
|---------------------------------------|--------------------------|---------|
| Bot token | Yes | With **Approve** and **Deny** buttons; updated on every later state change |
| Bot token | No | With an **Open in Grafana** link; updated on later state changes |
| Webhook URL only | Either | With an **Open in Grafana** link, sent to the webhook URL; cannot be updated |

Content — the same as approvers are entitled to see, nothing more: requester display name, what is asked for (kind, title of the target), level or role, duration, justification, link to the request page.

- Requester-supplied and resource-derived text goes into `plain_text` objects. Where `mrkdwn` is needed for layout, `&`, `<` and `>` in those values are escaped first, so no link, mention, channel ping or formatting can be injected.
- Justification is cut at 500 characters, titles at 256.
- Button `action_id` is `access_request_approve` or `access_request_deny`; `value` is the request UID. `block_id` is `access_request`.
- After posting, the Slack team ID, channel ID and message timestamp are stored on the request's announcement.

Updates (`chat.update`): on approval, denial, cancellation, lapse, expiry and revocation the buttons are removed and one line states the outcome, for example "Approved by Jonas Berg · 4h" or "Approved by On-call schedule · 2h".

A failure to post or update is recorded on the request and on the policy's status; it does not affect the request.

## Inbound: `POST /api/access-requests/slack/actions/{hookId}`

The interactivity URL an org admin puts into their Slack app. Shown on the org settings page once a signing secret is saved.

No Grafana session, no CSRF token. `hookId` selects the org's signing secret; it is not a credential.

### Request, as sent by Slack

| Part | Value |
|------|-------|
| `Content-Type` | `application/x-www-form-urlencoded` |
| `X-Slack-Request-Timestamp` | Unix seconds |
| `X-Slack-Signature` | `v0=` + hex HMAC-SHA256 of `v0:{timestamp}:{raw body}` with the signing secret |
| Body | `payload=<URL-encoded JSON>` with `type: "block_actions"`, `team.id`, `user.id`, `container.channel_id`, `container.message_ts`, `actions[0].action_id`, `actions[0].value`, `response_url` |

### Verification — all before the payload is parsed

| # | Check | On failure |
|---|-------|-----------|
| 1 | Per-IP rate limit | 429 |
| 2 | Body ≤ 64 KiB | 401 |
| 3 | `hookId` known and its org has the feature on | 401 |
| 4 | Timestamp present and within 5 minutes of now | 401 |
| 5 | Signature equals the computed one (constant-time comparison over the raw bytes) | 401 |
| 6 | Signature not seen in the last 10 minutes | 401 |

Every 401 has the same empty body. It does not depend on whether any request, channel or user named in the body exists (FR-038). Each rejection is logged and counted with its reason.

### Handling a verified call

Answered with 200 in all cases below; text goes to the clicker only, as an ephemeral message through `response_url`.

| # | Step | If it does not hold |
|---|------|--------------------|
| 1 | `actions[0].value` is a request in the hook's org | "This request is no longer available." |
| 2 | That request has a Slack announcement with the same team ID, channel ID and message timestamp as the payload | Same message as 1 |
| 3 | `users.info` for `user.id`, using the bot token of the announcing contact point, returns a confirmed email | "Your Slack account could not be matched to a Grafana user." |
| 4 | Exactly one active Grafana user in the org has that email, verified ([research R13](../research.md#r13-on-call-sources-and-outbound-calls)) | Same message as 3 |
| 5 | That user may decide the request now (`MayDecide`: not the requester, current authority, not grant-derived) | "You are not an approver for this request." |
| 6 | Request is still pending | "This request was already <state>." |
| 7 | Record the decision as that user with channel `slack`; apply if it completes the approval; update the message | – |

Nothing in the payload other than `user.id` identifies the person; `user.name`, `user.username` and any email in the payload are ignored (FR-039). Being in the channel gives no authority.

### What an attacker who knows the request UID, channel ID and approver emails can do

Without the org's signing secret: nothing; the call fails check 5. With a captured genuine call: nothing after 5 minutes (check 4) or a second time (check 6), and a repeat of the same decision is a no-op by the request's own state. This is SC-006's test case.

## Setting it up (org admin)

1. Create or reuse a Slack app with a bot token that has `chat:write` and `users:read.email`, and use that token in the contact point.
2. In Grafana, *Access requests → Settings*, paste the app's signing secret. Grafana shows the interactivity URL.
3. In the Slack app, turn on Interactivity and set that URL.

Until step 2 is done, messages carry a link instead of buttons.

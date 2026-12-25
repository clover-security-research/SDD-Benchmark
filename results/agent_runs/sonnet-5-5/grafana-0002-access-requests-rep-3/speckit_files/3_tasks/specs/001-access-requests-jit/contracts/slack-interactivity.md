# Contract: Slack interactivity

Endpoint: `POST /api/access-requests/slack/interactions`, `application/x-www-form-urlencoded` with a `payload` JSON field (Slack block actions).

1. Read the raw body. Require headers `X-Slack-Request-Timestamp` and `X-Slack-Signature`.
2. Reject if the timestamp is more than 5 minutes from now, or if the `(timestamp, signature)` pair was already seen (replay).
3. Compute `v0=` + HMAC-SHA256(signingSecret, `v0:{ts}:{rawBody}`) for the contact point named by the `action_id`'s request and compare in constant time. If the contact point has no signing secret, respond 401 (no buttons are ever rendered for it, FR-026).
4. Map the click to a Grafana user by verified email (payload email, else `users.info`). Reject unless exactly one user matches, that user is a resolved approver (or org admin) with standing access, and is not the requester.
5. Record the decision with channel `slack`, then update the original message (`chat.update` or `response_url`) with the outcome and decider.

Button `value`: `{requestUid}`. Neither the channel ID nor the request UID is treated as a credential. Responses never expose why a click was refused beyond a generic ephemeral message. Messages contain plain text only, with mentions escaped.

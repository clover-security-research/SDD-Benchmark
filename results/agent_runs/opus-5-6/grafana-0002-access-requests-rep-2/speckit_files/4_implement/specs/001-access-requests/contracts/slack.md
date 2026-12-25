# Contract: Slack

## Callback: `POST /api/access-requests/integrations/slack/actions`

Registered without a session requirement. Body: `application/x-www-form-urlencoded` with a `payload` field, at most 256 KiB. The Slack app's interactivity URL must point here.

Checks, in order. The first five answer an identical 401 and write a log entry:

1. `X-Slack-Request-Timestamp` is within 300 s and `X-Slack-Signature` is present.
2. The message token in `actions[0].value` finds a stored message (or a pending verification). It is used for lookup only.
3. The contact point still has a signing secret, and its fingerprint equals the policy's verified one.
4. `v0=` HMAC-SHA256 of `v0:{timestamp}:{raw body}` matches, compared in constant time.
5. `team.id`, `container.channel_id` and, when known, `container.message_ts` match what was posted.

Then answer 200 with an empty body, and continue in a bounded worker:

6. `users.info` with the contact point's token. Require the same workspace, not deleted, not a bot, not a guest or external user.
7. The email matches exactly one active Grafana user in the request's org by confirmed address.
8. The ordinary decision service decides, with channel `slack`. Same rules as the web.

Results go to `response_url` (host must be `hooks.slack.com`, HTTPS): refusals as an ephemeral message only the clicking person sees. A repeated click reports the existing outcome and changes nothing.

## Messages

- Content: requester name, resource, level, duration, justification, approvals so far. Actions: **Approve** and **Deny** when verified, otherwise only **Review in Grafana**.
- User-supplied text goes only in `plain_text` elements. The fallback `text` escapes `&`, `<` and `>`. `link_names`, `unfurl_links` and `unfurl_media` are false. The contact point's mention settings are not applied.
- After a decision the buttons are replaced: "Approved by Jonas Berg · 4h". Where Slack gives no way to edit (webhook message decided elsewhere), a follow-up is posted.

## Dependency

`signingSecret` (secure, optional) on the Slack v1 schema in `github.com/grafana/alerting`. Bot scopes: `chat:write`, `users:read`, `users:read.email`.

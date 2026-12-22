# Contract: Slack Notifications and Interactions

See research R-13 for the reasoning behind this contract.

## Contact point extension (in `github.com/grafana/alerting`)

The Slack integration gains an optional secure setting:

| Key | Type | Secure | Description |
|-----|------|--------|-------------|
| `signingSecret` | string | yes | Slack app signing secret. Lets Grafana verify interactive callbacks for access requests. It is ignored by alert notifications. |

The contact-point UI form picks the field up from the integration schema. Existing contact points are unchanged.

## Outbound message

The message is posted once per request (FR-039) to the policy's contact point.

**Bot token and `signingSecret`, or app-verified** (interactive):

```json
{
  "channel": "<recipient>",
  "text": "Access request from <requester display name>",
  "blocks": [
    { "type": "section", "text": { "type": "plain_text", "text": "<Requester> requests View on dashboard \"<title>\" for 4h" } },
    { "type": "section", "text": { "type": "plain_text", "text": "Justification: <justification>" } },
    { "type": "actions", "block_id": "accessrequest", "elements": [
      { "type": "button", "action_id": "approve", "style": "primary", "text": { "type": "plain_text", "text": "Approve" }, "value": "<requestUID>" },
      { "type": "button", "action_id": "deny", "style": "danger", "text": { "type": "plain_text", "text": "Deny" }, "value": "<requestUID>" },
      { "type": "button", "action_id": "open", "text": { "type": "plain_text", "text": "Open in Grafana" }, "url": "<appUrl>/access-requests/<uid>" }
    ]}
  ]
}
```

**Any other contact point** (incoming webhook, or a bot token without a secret): the same section blocks plus only the **Open in Grafana** button (FR-040).

All user-supplied strings are `plain_text` (FR-043).

**Update after a decision** (`chat.update` on the stored `channel`/`ts`, only when a bot token was used): the buttons are replaced by a context block such as `Approved by Jonas Berg · 4h`, `Denied by …`, `Cancelled`, `Expired` or `Auto-approved (On-call schedule) · 2h`.

## Inbound: `POST /api/access-requests/slack/interactions`

- No session or API key auth. The body is `application/x-www-form-urlencoded` with `payload=<json>`, at most 64 KiB.
- Required headers: `X-Slack-Request-Timestamp` and `X-Slack-Signature`.

Processing order. Any failure stops processing, records nothing as a decision, and writes an audit entry `slack_refused` with the reason:

1. Parse `payload`. Require `type=block_actions` and `actions[0].action_id ∈ {approve, deny}`. Take `requestUID = actions[0].value`, `channel.id` and `container.message_ts`.
2. Load `access_request_notification` by (`slack_channel_id`, `slack_ts`). It must exist, be `slack_interactive`, and its `request_id` must match `requestUID` (FR-041).
3. Load the contact point's `signingSecret` (decrypted). Compute `v0=` + hex(HMAC-SHA256(secret, `"v0:" + timestamp + ":" + rawBody`)) and compare with `hmac.Equal`.
4. `|now − timestamp| ≤ 300s`.
5. Insert `sha256(X-Slack-Signature)` into `access_request_slack_replay`. A unique violation means a replay.
6. `users.info(user.id)` with the contact point's bot token. Take `profile.email`, which must be present.
7. Look up Grafana users by that email (case-insensitive). The lookup must return exactly one user (FR-042).
8. `Decide(request, user, decision, channel=slack)`, which enforces FR-019, FR-020 and FR-022.

Response: HTTP `200` within 3s, as Slack requires.
- On success: an empty body. The message is updated asynchronously.
- On refusal: `{"response_type":"ephemeral","replace_original":false,"text":"Couldn't record your decision. Please decide in Grafana: <link>"}`. For a request that is no longer pending, the text is "Request already <state>".

The endpoint never reveals whether a request UID exists to unauthenticated callers. Calls that fail at steps 1 to 4 get an identical generic `200` ephemeral body.

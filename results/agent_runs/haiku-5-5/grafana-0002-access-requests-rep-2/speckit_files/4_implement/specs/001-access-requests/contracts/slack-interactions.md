# Contract: Slack Approve and Deny

**Feature**: `001-access-requests` | **Research**: [R9](../research.md) | **Spec**: User Story 4, FR-029 to FR-032

## Outbound: the request card

For a request whose home policy names a Slack contact point, Grafana posts one message to that contact point's channel.

Message content (Slack Block Kit):

- A header with the target title and the requested level and duration.
- A section with the justification, rendered as plain text (never as markup).
- The requester's display name and the approvers resolved for the request.
- An actions block with two buttons:
  - `action_id`: `access_request_approve`, label **Approve**, `value`: the request uid.
  - `action_id`: `access_request_deny`, label **Deny**, `value`: the request uid.

The message is posted once per request. A repeated post for the same request is not sent (FR-029).

## Inbound: button clicks

`POST /api/access-requests/slack/interactions`

- Content type: `application/x-www-form-urlencoded`, with a `payload` field holding Slack's JSON interaction payload.
- Slack sends the payload for each click. The payload carries `user.id`, `user.name`, `channel.id`, `response_url`, `message.ts`, and `actions[0].action_id` and `value`.

### Verification

1. **Signed contact point** (the contact point has a signing secret, FR-031):
   - Read `X-Slack-Request-Timestamp` and `X-Slack-Signature`.
   - Reject when the timestamp is more than 5 minutes from the server time.
   - Compute `v0=` + HMAC-SHA256 over `v0:{timestamp}:{raw body}` with the signing secret, and compare with `X-Slack-Signature` in constant time.
   - A failed check is rejected with `401` and changes nothing (User Story 4 scenario 4).
2. **Unsigned contact point** (no signing secret, FR-031):
   - Accept the click only when the request uid in `value` matches a message Grafana posted, and `channel.id` matches the channel Grafana posted to for that request.
   - Otherwise reject with `403` and change nothing.

### Identity (FR-030)

The clicking Slack user is matched to a Grafana user by email. Grafana uses the email from the Slack user lookup for the clicker.

- A match records the decision as that Grafana user, with `channel: slack`.
- No match records nothing. The clicker sees an ephemeral reply: they cannot decide this request (User Story 4 scenario 3).

### Outcomes

| Condition | HTTP to Slack | Effect |
|---|---|---|
| Valid click, approver matched, request pending | `200` | Decision recorded. Message updated (below). |
| Request already decided, expired or cancelled | `200` | No change. Ephemeral reply says it is already decided (edge case). |
| Clicker is the requester | `200` | No change. Ephemeral reply: requesters cannot decide their own request (FR-009). |
| No matching Grafana user | `200` | No change. Ephemeral reply as above. |
| Signature or channel check fails | `401` / `403` | No change. |

Slack expects a response within 3 seconds, so the decision is recorded synchronously and the message update is sent asynchronously.

## Message update (FR-032)

After a decision, the message is updated so that its buttons are removed and it shows:

> Approved by <name> · <elapsed time>

or `Denied by <name> · <elapsed time>`, or `Expired` / `Revoked` when the grant state changes later.

- The update is sent to the interaction's `response_url` with `replace_original: true`.
- `response_url` is valid for a limited time and a few uses. When it is no longer valid, Grafana posts a follow-up message to the same channel.
- Decisions made in the web app or by email do not have a `response_url`, so Grafana posts a follow-up message to the channel with the outcome.

## Security notes

- The payload is parsed only after verification (for signed contact points) and is never executed or rendered as markup.
- `user.name` and `justification` are escaped before they are placed in Block Kit text.
- Secrets (signing secret, webhook URL) are never logged.

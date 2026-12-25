# Message Review email and classifier contracts

## Email delivery

After the sender has been continuously offline for 15 minutes following submission, recheck presence and pending state. Send one reminder per item, naming the channel and offering View and Withdraw. Reviewer digest and push preferences are independent. At dispatch, select currently unclaimed pending items in the recipient's current review channels. Reserve at most one dispatch per recipient and transport per ten minutes, including retries. Push contains only counts and channel names. The review digest includes channel, topic, sender, content at mailing time and the eligible actions below.

Immediate personal mention, group mention and alert-word alerts use the recipient's enabled desktop, push and email channels. Only send to recipients who can already open the conversation. Link to a channel view that omits the topic and held identifier. Omit sender, topic, excerpt, filename and matched word from the notification and URL. Track emitted alerts for suppression on publication. Newly applicable recipients on delivery follow normal notification rules.

## Signed-out phone pages

Issue an opaque, high-entropy bearer grant scoped to realm, intended recipient, item, role, allowed actions and the version shown in the mailing. Build on the confirmation-link conventions in `confirmation/models.py`. Each link opens an HTTPS, mobile-readable, server-rendered page. GET and HEAD have no decision side effects, including when followed by an email scanner. Suppress referrer transmission and shared caching and redact tokens from logs.

| Recipient | Pending page | Explicit form POST |
| --- | --- | --- |
| Sender | Own current submission, version and status | Withdraw |
| Reviewer | Authorized current submission with Open, Approve and Reject choices and eligible Approve & trust choice | Approve, reject with optional reason, approve and trust |

Action links can preselect a choice. Show other permitted choices while undecided. Validate CSRF and recheck recipient activity, realm, current rights, claim, trust-group eligibility and displayed version inside the decision transaction. Never establish a general Zulip login from a grant. An edit requires a fresh inspection of the current version and a fresh confirmation form before any decision. An item claimed by someone else is unavailable for email decision. Invalid grants and revoked pending access reveal no item data.

A successful POST shows the chosen outcome and destination, with an ordinary message link only where independently accessible. Reopening or replaying a valid grant after closure shows only recorded result and decision time. Store a content-free receipt so that purging retained material preserves this behavior. Attribute reviewer decisions to the channel's review team via email, recording recipient identity in restricted audit data.

## Classifier exchange

For each submission or edit, enqueue the held identifier and immutable version after commit. Resolve the channel's selected service, inherited organization default or disabled setting. POST an application/json body to the permitted service with a ten-second end-to-end deadline. Example body:

```json
{
  "held_id": 31,
  "version": 2,
  "organization": {"id": 1, "name": "Example"},
  "channel": {"id": 17, "name": "help"},
  "topic": "Equipment",
  "content": "How do I return this item?",
  "sender": {"id": 22, "role": "member", "account_age_days": 2},
  "attachments": [{"name": "receipt.pdf", "size_bytes": 3100}]
}
```

Identifiers and sizes are integers. Account age is elapsed whole days at the version's creation. Content is the submitted Markdown. Send attachment metadata only. A successful 2xx response is a JSON object with a required string `verdict` equal to `approve`, `reject` or `review`, and an optional plain-text `reason`. Bind the response to the request's held identifier and version on the server. Record verdict, reason and classifier identity. Apply approve or reject through the same serialized decision path as human review. Preserve ownership if a human has claimed the item and route the result to the claimer for decision. A review verdict leaves the item pending. Discard stale results once a newer version exists or a final decision has committed.

Connection failures and 5xx responses schedule a single retry 30 seconds later, conditional on the same pending version and current service authorization. On timeout, malformed or oversized reply, invalid verdict or other failure, leave the item available to humans and display a sanitized error. Disable transport retries. Avoid holding database locks during outbound I/O.

Use the same permitted-destination resolver and `zerver.lib.outgoing_http.OutgoingSession` for test and live calls. An organization or channel administrator selects within their authorized scope. An internal endpoint requires explicit self-hosted operator authorization. Reject redirects and enforce network policy at connection time through the configured egress controls. Do not rely on the session's role label for access control.

An administrator test sends synthetic field values using this schema, reports HTTP status when available (otherwise a transport error), elapsed milliseconds and at most the first 2,000 response characters as escaped plain text. Limit response bytes and processing time, including slow streams. Test calls have no held item, decision, retry or notification side effects.

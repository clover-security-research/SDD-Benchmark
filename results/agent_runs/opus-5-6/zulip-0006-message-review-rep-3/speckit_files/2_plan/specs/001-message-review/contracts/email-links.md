# Contract: Emails and one-click pages

## Emails

| Template | To | Content |
|---|---|---|
| `held_message_waiting` | Sender, once per item | The message; **View**, **Withdraw** |
| `review_queue` | Reviewer, at most every 10 minutes | Each waiting item: channel, topic, sender, content; **Approve**, **Reject**, **Open**. Unsubscribe link |

If message content in emails is off for the organization or recipient, content and topic are left out.

## Link

```text
https://<realm host>/message_review/email#credential=<token>&action=<action>
```

The fragment is never sent to a server. `action` is `approve`, `reject`, `open`, `view` or `withdraw`; it only preselects a button.

## Endpoints

These accept no API key and are not part of the public API. CSRF protection applies.

| Endpoint | Body | Effect |
|---|---|---|
| `GET /message_review/email` | none | Static page, the same for everybody |
| `POST /message_review/email/view` | `credential` | Current state; changes nothing |
| `POST /message_review/email/act` | `credential`, `version`, `action`, `reason` | Performs the action |

`view` returns one of:

| `status` | Data |
|---|---|
| `active` | Message without uploaded media, attachment names and sizes, `version`, allowed `actions` |
| `in_review` | Nothing else; claimed by somebody else |
| `resolved` | Outcome and time only |
| `login_required` | Nothing else; content in emails is off. The session user must be the recipient |
| `unavailable` | Nothing else; unknown credential, deactivated user or lost access, not distinguished |

`act` uses the error codes in [rest-api.md](./rest-api.md). On a version mismatch the page shows the new version and asks again.

| Role | Actions |
|---|---|
| sender | view, withdraw |
| reviewer | view, approve, reject; approve & trust if a channel reviewer |

Responses carry `Cache-Control: no-store`, `X-Robots-Tag: noindex` and `Referrer-Policy: no-referrer`. Both `POST` endpoints are rate limited per IP address (30 per minute).

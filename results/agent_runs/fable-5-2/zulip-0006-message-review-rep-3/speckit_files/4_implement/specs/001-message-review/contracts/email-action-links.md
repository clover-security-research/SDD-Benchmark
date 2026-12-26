# Contract: Email action links

**Feature**: [../spec.md](../spec.md) (FR-041 to FR-044, User Story 6) | **Research**: [../research.md](../research.md) (R8) | **Data model**: [../data-model.md](../data-model.md) (`HeldMessageActionLink`)

These pages are served by the Django server as ordinary HTML (Jinja2 templates under `templates/zerver/`), work without JavaScript and without a login session, and are not part of the JSON API.

## Link

```text
https://<organization host>/review/email/<token>[?action=approve|reject|withdraw]
```

- `<token>` is 256 bits of randomness, URL-safe. The server stores only its SHA-256 hash.
- A token belongs to one held message, one recipient and one audience (`reviewer` or `sender`).
- `action` is a hint for which choice is pre-selected. It grants nothing.

## What each audience can do

| Audience | View current content | Approve | Approve & trust | Reject | Withdraw |
|---|---|---|---|---|---|
| `reviewer` | yes | yes | yes | yes | no |
| `sender` | yes | no | no | no | yes |

A request for an action outside the row's audience is refused whatever the URL or form says.

## `GET /review/email/<token>`

Never changes anything.

| Situation | Page |
|---|---|
| Token unknown; organization deactivated; recipient deactivated; reviewer no longer in the channel's review group | "This link is no longer valid." No content, no hint which case applies. |
| Message pending, recipient entitled | Channel, topic, sender, **current** content with attachments listed, the pre-selected action, the other permitted actions, an optional reason field for reject, and a **Confirm** button. If the content changed since the email, a note says so. |
| Message pending but claimed by another reviewer | Content and "Claimed by …"; no action buttons. |
| Reviewer is the sender, the sender's bot owner or the review subject | No approve actions offered. |
| Message resolved (reviewer link) | "Already approved by … at 10:42" / rejected / withdrawn / expired. No content. |
| Message resolved (sender link) | Outcome and time, without the reviewer's name. No content. |

Headers on every response: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`. The page includes no third-party resources. Attachments are listed by name; opening one requires signing in.

## `POST /review/email/<token>`

Form fields: `csrfmiddlewaretoken`, `action`, `version` (the version shown on the page), `reason` (optional).

Processing:

1. Resolve the token as for `GET`; the same "no longer valid" page on failure.
2. Refuse an `action` outside the audience.
3. Run the same server function as the queue (`do_approve_held_message`, `do_reject_held_message`, `do_withdraw_held_message`) acting as the link's recipient with `via=email`. All rules apply: pending, version match, claim, no approval of one's own message, the sender may still post, trust only for review group members.
4. Show the result: done (with the time), or the current page again with the reason it was not done (for example "The sender changed this message; please look again").

The decision is recorded in the audit log with the recipient as `acting_user` and `via: email` (FR-044).

## Limits

- Requests to these URLs are rate limited by IP address.
- Links stop working when the message is resolved and are deleted with it; a pending message lives at most 14 days.
- No session cookie is set; following a link does not sign the user in.

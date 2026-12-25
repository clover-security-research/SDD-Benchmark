# Contract: Events, Notifications, Emails, Activity and Audit Log

**API**: [http-api.md](./http-api.md) | **Data**: [data-model.md](../data-model.md)

## PHP events

| Event | Sent by | Purpose |
|---|---|---|
| `OCA\Files\Event\InternalLinkNotFoundEvent` | `ViewController::showFile()` | Carries the file ID and user. A listener may call `setResponse()`; without one, today's redirect is used |
| `OCA\Files\Event\InternalLinkOpenedEvent` | `ViewController::showFile()` | Sent for every internal link a user opens, so that the share of links ending in "not found" can be counted (FR-063). It does not change the response |

`files_sharing` listens to both, `UserDeletedEvent` and `GroupDeletedEvent`.

## Core HTTP client scope

`OC\Http\Client\TrustedDestinationScope::run(TrustedDestinations $destinations, bool $strict, callable $callback): mixed`

- Affects only requests made inside the callback. The previous state is restored in `finally`, also after exceptions. Nested scopes are refused.
- Outside a scope, `Client` and `DnsPinMiddleware` behave exactly as today.
- Rules are listed in [research R12](../research.md#r12-reaching-trusted-internal-servers-for-access-requests-only).

## Notifications

App `files_sharing`, object type `access_request`, object ID the request ID.

| Subject | To | Actions |
|---|---|---|
| `access_request_new` | Up to 50 deciders | Approve as requested, Approve as View only, Decline |
| `access_request_headsup` | Last modifier while the owner is away | None. Names the item only: no message, name or contact details |
| `access_request_approved`, `_declined`, `_expired` | Local requester | None |

- "Approve as requested" appears only if the decider can grant that level. "View only" is not shown for upgrades or when View was requested.
- `access_request_declined` and `_expired` do not name the item unless the requester can see it.
- All decider and heads-up notifications disappear when the request closes.

## Emails

Every email shows the reference number, is marked auto-submitted, and escapes user text.

| Email | To | Contains | Must not contain |
|---|---|---|---|
| New request | Same people as the notification | Requester type, identifier, name (marked unverified if external), item, level, message, decision buttons | Status link |
| Heads-up | Last modifier | Item, and that a request is waiting | Requester details, links to decide |
| Confirmation | Local and email requesters | Neutral text, status link | Submitted name or message, item details, decision link |
| Outcome: approved | Email requesters | The normal share email carries the access link | – |
| Outcome: declined, expired | Email requesters | State, note, status link | Item details |

Email buttons open `…/access-requests/decision#<secret>&action=approve|approve-view|decline`. They decide nothing by themselves.

## Activity

Type `access_request`, for the owner and the notified deciders:

| Subject | Extra information |
|---|---|
| `request_created` | Requester, level |
| `request_approved` | Decider, level |
| `request_auto_approved` | "approved automatically (rule by …)" |
| `request_declined` | Decider |
| `request_withdrawn`, `request_expired` | – |
| `rule_added`, `rule_removed` | Kind, value, who |

A viewer who is no longer a decider sees the entry without requester details. Shadow requests create no activity.

## Audit log

Sent as `CriticalActionPerformedEvent`:

| Operation | Extra parameters |
|---|---|
| `files_sharing.access_request.created` | Level |
| `files_sharing.access_request.approved` | Decider, level, `via` (`session`, `email_link`, `rule`), share ID, rule ID |
| `files_sharing.access_request.declined` | Decider, `via` |
| `files_sharing.access_request.withdrawn`, `.expired` | – |
| `files_sharing.access_request_rule.added`, `.removed` | Folder, kind, value, actor |
| `files_sharing.access_request_visibility.changed` | Item, old and new audience, actor |

Request operations also carry the reference, requester type, requester identifier and item ID. Shadow requests are logged as `created` with `deliverable: false`, so administrators can spot probing. No secret, message or note is ever logged.

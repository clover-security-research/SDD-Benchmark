# Contract: Pages, Messages and Records

## Pages

| Page | URL | Content |
|---|---|---|
| Request card | Files view `access-request/{fileId}` | Level, message, **Request access**; pending state with **Withdraw** |
| Public request | `/apps/files_sharing/request-access/{fileId}` | One-step form. Signed-in visitors are redirected to `/f/{fileId}` |
| Status | `/apps/files_sharing/request-status/{token}` | See status endpoint |
| Decision | `/apps/files_sharing/request-decision/{token}?answer=approve\|view\|decline` | What will happen, and one confirming button |

Rules for the three public pages:

- `GET` renders the same shell for any ID or token. It does not check the token, load files, or emit events (R11).
- `answer` only preselects. Levels come from the preview endpoint.
- Headers: `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `X-Robots-Tag: noindex`.
- Usable at 320 px width, by keyboard and by screen reader. Results are announced in a live region.

Fixed text on the card and the public form (FR-006): people who can share the item will be told if it is available; items in group folders or external storage must be requested from the folder administrator.

The login page shows **"Don't have an account here? Request access"** only if the redirect target is `/f/{id}` or `/apps/files/files/{id}` on this server and an external type is available.

## Sidebar (Sharing tab, both sidebar modes)

- **Requests**: for deciders. Each request has a level picker, **Approve** and **Decline** with optional note. Folders also show **Rules**.
- **Request edit access**: for people with a received share below Edit & share.
- For items in group folders or external storage without enough access: "Ask the folder administrator".

## Notifications

App `files_sharing`, object type `access_request`, object ID = request ID. The notifier must handle this type before its existing share lookup.

| Subject | To | Actions |
|---|---|---|
| `access_request_new` | Deciders | Approve as requested, Approve as View only, Decline |
| `access_request_approved` | Local requester | Link to the item |
| `access_request_declined` | Local requester | Shows the note |
| `access_request_expired` | Local requester | |

- If the request is for View, there is only one approve action.
- If the decider cannot grant the requested level, the action names the highest level they can grant.
- `prepare()` checks again that the user is a decider and the request is pending. Otherwise it throws `AlreadyProcessedException`.
- Closing calls `markProcessed()` for the object, for all users.
- If the item was deleted, deciders are told it no longer exists.

## Emails

| Email | To | Content |
|---|---|---|
| Decision | Each decider with an address | Item, requester with identifier and picture, "unverified" mark, message, level, three buttons, reference, forwarding warning, owner-away note |
| Confirmation | Email requesters; local users with an address | **See your request**, reference, how to withdraw and ask again |
| Declined, expired | Email requesters | Outcome, reference, note if given |
| Share link | Email requesters | The existing email share message, unchanged |

- One email per decider, in their language, with their own token.
- The confirmation to an email requester contains neither the submitted name nor the message (FR-047), and nothing about the item.
- No requester email contains a decision link. No decider email contains a status link.

## Activity

Type `access_requests`, object = the file, for the owner and current deciders. Only for requests that reached deciders or a rule.

`access_request_created`, `_approved`, `_auto_approved`, `_declined`, `_withdrawn`, `_expired`, `access_rule_added`, `access_rule_removed`.

The automatic one reads "approved automatically (rule by {user})".

## Audit log

One `CriticalActionPerformedEvent` per event, with these operations:

`files_sharing.access_request.created`, `.approved`, `.auto_approved`, `.declined`, `.withdrawn`, `.expired`, and `files_sharing.access_rule.added`, `.removed`.

Parameters: reference, requester type and identifier, file ID, path (empty if unresolved), level, granted level, decider or rule creator, method, share ID.

Tokens and links are never parameters. Because the log records the request URL, no code that runs during a token-bearing `GET` may emit an event.

## Metrics

OpenMetrics families, totals only: requests by requester type, decisions by method, median seconds to decision, internal link opens by result (`found`, `not_found`).

## Event from the Files app

`OCA\Files\Event\InternalLinkOpenedEvent(bool $found)`, sent by `ViewController::showFile()`. It carries no file ID or user.

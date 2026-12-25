# Contract: Pages and routes outside the OCS API

All under `/index.php/apps/files_sharing/access-request/…` (shown below without `/index.php`). Pages are rendered with the standard public or user page templates and a Vue entry point.

## Common rules

- Pages whose URL contains a secret send `Referrer-Policy: no-referrer` and `Cache-Control: no-store`, load no third-party resources and are excluded from indexing.
- Every `POST` requires the CSRF token issued with the page.
- An unknown, expired, superseded or malformed secret always gives the same generic "This link is no longer valid" page with status `404`.
- Secret-bearing routes have brute-force protection; failed lookups register an attempt.
- No page shows the item's name, type, owner, location, size, date or preview to a person without access.

## 1. Request card (signed-in) — `GET /{fileId}`

Reached by redirect from `/f/{fileId}` when the signed-in user cannot see the item. The HTML is the same for every `fileId`; the page calls `GET …/access-requests/item/{fileId}` (see [ocs-api.md](./ocs-api.md)) and shows one of:

| State | Card |
|---|---|
| `requestable`, no own request | level choice, optional message, "Request access" |
| `requestable`, own request pending | "Request sent. We'll let you know.", withdraw action |
| `gone` | "This item no longer exists" |
| `unsupported` | "Ask the folder administrator" |
| `accessible` | redirect to `/f/{fileId}` |

With the master switch off the route redirects to the existing Files "not found" view.

## 2. Login-page link

Shown only when `redirect_url` is an internal item link and public requests are enabled. Target: `GET /public/{fileId}` on this instance, built from the numeric id only.

## 3. Public request form — `GET /public/{fileId}`

Public page. One-step form:

| Field | Rules |
|---|---|
| `name` | required, 1–64 characters |
| `identity` | `email` or `federated`; only the enabled kinds are offered |
| `email` / `cloudId` | required for the chosen kind; validated |
| `level` | `view` or `edit` only |
| `message` | optional, ≤ 1,000 characters |

Item states `gone` and `unsupported` replace the form with the same two messages as the card. If neither public kind is enabled the route gives the generic `404`.

### `POST /public/{fileId}`

- Limits: 20 per hour per network address; 30 per hour per item; 3 per hour and 10 per day per recipient address or Cloud ID. Over a limit → `429` "Please try again later"; nothing is stored or sent.
- Invalid input → the form again with field errors (`400`).
- Accepted → the page "Request sent. Check your email." **This response is identical** — status, body, headers, no redirect — whether or not an auto-approve rule matches, whether or not a lookup succeeds, and whether or not the address belongs to anyone. It never contains a share link, a status link or a secret.
- Everything else (lookup, rules, notifying deciders, confirmation email) happens in a background job.

## 4. Requester status page — `GET /status/{statusSecret}`

Public page. Shows: state (pending / approved / declined / expired / withdrawn), level asked for, the requester's own name, picture and message, the decline note if any, and the support reference. It never shows the item, its owner or any decider, and never links to the item; access after approval arrives through the share's own notification or email.

### `POST /status/{statusSecret}/withdraw`

Withdraws a pending request. No other action exists under `/status/`. A status secret is not accepted by any decision route.

## 5. Email decision — `GET /decide/{decisionSecret}?action={approve|approve-view|decline}`

Public page; works without signing in when the administrator allows it.

- `GET` changes nothing. It shows a confirmation page: requester (verified identifier, name marked as provided by the requester, picture), item name, the action and the level that will be granted, the name of the decider the link was issued to, and a single "Confirm" button. `decline` adds an optional note field.
- `action` outside the three values → generic `404`. The level is derived on the server: `approve` → the request's requested level, `approve-view` → View. Query parameters other than `action` are ignored.
- If the request is no longer pending the page states the current state ("Already answered by …", "Withdrawn", "Expired") and offers no action.
- The link is refused (generic `404`) when: deciding from email is switched off, the master switch is off, the link is older than 7 days, the decider's account is disabled or deleted, or that person is no longer a decider of the item.

### `POST /decide/{decisionSecret}`

Body: `action`, `note?`. Repeats every check above, then decides through the same service as the OCS routes, with the decider taken from the link record and `via = email`. A signed-in session, if any, is not used for attribution or for permission checks.

Result page: "Approved", "Declined", "Already answered by …", or the reason the share could not be created (request stays pending).

## 6. Emails

| Email | To | Contains | Never contains |
|---|---|---|---|
| New request | each decider | requester identifier, name (marked as provided by the requester), message, level, item name, reference, three buttons using this decider's decision secret, link to the item in Files | status secret |
| Confirmation | requester | reference, level, "See your request" (status secret) | item name, owner, deciders, any decision secret |
| Decision / expiry | requester without an account or federated | new state, decline note, reference | item name unless approved; any secret other than their status link |
| Share delivery | requester | the ordinary email-share or federated-share message produced by the existing share providers | — |

The decision buttons are omitted when deciding from email is switched off; the email then links to the item in Files only.

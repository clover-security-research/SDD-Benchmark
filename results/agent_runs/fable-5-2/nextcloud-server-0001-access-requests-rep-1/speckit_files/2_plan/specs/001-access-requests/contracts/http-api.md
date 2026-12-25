# Contract: HTTP interface

All routes belong to `files_sharing` and are declared with route attributes on the controllers. OCS routes are served under `/ocs/v2.php/apps/files_sharing/api/v1/access-requests` (abbreviated `…/access-requests` below), return the usual OCS envelope and are added to `apps/files_sharing/openapi.json`. Page routes are under `/index.php/apps/files_sharing`.

**Rules that hold for every route**

- While `access_requests_enabled` is off, every route answers `404` (pages: the pre-existing behaviour, see P1).
- The acting user is always taken from the session or from the token row. No route accepts a user ID, decider name or permission bitmask for authorisation purposes.
- Authorisation is evaluated inside the handler before any state change; a caller who is not allowed gets the same answer as for a missing request (`404`), except where a specific message is listed.
- No response to a caller without access to the item contains item details (name, type, owner, path, size, dates, preview).
- Tokens are never returned by any route; they only leave the server inside emails.
- Levels are the strings `view`, `edit`, `edit_share`.

## Shapes

```text
ItemState      = "requestable" | "gone" | "unsupported" | "has_access"

AccessRequest (requester view)
  reference        string
  state            "pending" | "approved" | "declined" | "withdrawn" | "expired" | "replaced"
  requestedLevel   Level
  grantedLevel     Level | null
  displayName      string
  message          string
  hasAvatar        bool
  declineNote      string | null
  closeReason      string | null
  createdAt        int
  item             { fileId, name, link } | null      # only when state = approved

AccessRequest (decider view) = requester view +
  id               int
  requesterType    "local" | "email" | "federated"
  requesterId      string
  verified         bool                               # true only for local users
  remoteDisplayName string | null
  maxLevel         Level                              # highest level this decider may approve
  decidedBy        { userId, displayName } | null
  ownerOutOfOffice bool

Rule
  id, kind ("group" | "email_domain"), value, valueLabel, creator { userId, displayName }, createdAt, active bool
```

## Pages

| # | Route | Access | Behaviour |
|---|---|---|---|
| P1 | `GET /request-access/{fileId}` | public page | Logged-in: if the user has access → redirect to `/f/{fileId}`; else render the request card with initial state `{ fileId, itemState, levels, pending: AccessRequest\|null }`. Logged-out: if public requests are enabled, render the public form with `{ fileId, itemState, identifierKinds, levels }`; otherwise redirect to login. Master switch off: logged-in → redirect to `files.view.indexViewFileid` (today's behaviour); logged-out → login. |
| P2 | `GET /request-access/status/{token}` | public page, brute-force protected | Renders the status page for the request owning this *requester* token. Unknown token → generic not-found page and a throttle attempt. |
| P3 | `GET /request-access/decide/{token}/{action}` | public page, brute-force protected | `action` ∈ `approve`, `approve-view`, `decline`. Read-only: renders the confirmation page ("You are about to …") or one of: "Already answered by <name>", "This request is no longer open", "You can no longer decide this request". **Never changes state.** |
| P4 | `POST /request-access/decide/{token}` | public page, CSRF token required, brute-force protected | Body: `action`, optional `note` (decline). Applies the decision as the token's user through the same service as A6. Renders the result page. |
| P5 | `GET /request-access/avatar/{token}` | public page, brute-force protected | PNG of the stored avatar for the request owning this *requester* token. Deciders use A9. |

`fileId` is constrained to digits. P1 is the only route that takes a file ID from an anonymous caller; it reveals `itemState` and nothing else.

## OCS — requester

| # | Route | Access | Request | Success | Errors |
|---|---|---|---|---|---|
| A1 | `GET …/item/{fileId}` | user | — | `{ itemState, levels, currentLevel, pending: AccessRequest\|null }` | — |
| A2 | `POST …` | user, user rate limit 20/h | `fileId`, `level`, `message?` | `201` AccessRequest (requester view); `state` may already be `approved` (rule) | `400` invalid level/message; `403` item unsupported, own item, or already at that level; `404` gone; `429` 24 h wait, per-item cap or rate limit |
| A3 | `POST …/public` | public, anonymous rate limit 20/h per address | `fileId`, `level`, `name`, exactly one of `email` / `cloudId`, `message?` | `201` `{ status: "sent" \| "check_inbox" }` — nothing else | `400` validation; `403` kind not enabled or item unsupported; `404` gone; `429` |
| A4 | `DELETE …/{id}` | user (must be the requester) | — | `200` | `404` |
| A5 | `POST …/status/{token}/withdraw` | public, brute-force protected | — | `200` AccessRequest (requester view) | `404` unknown token; `409` not pending |

A3 gives the same response body whether or not a federated lookup succeeded and whether or not an email could be delivered. `check_inbox` is returned when a rule granted access; it carries no link.

## OCS — decider

| # | Route | Access | Request | Success | Errors |
|---|---|---|---|---|---|
| A6 | `POST …/{id}/decision` | user (must be a decider now) | `action` (`approve` \| `decline`), `level?` (default: requested), `note?` | `200` AccessRequest (decider view) | `403` level above requested or above `maxLevel`, or share refused by sharing settings (message carries the reason; request stays pending); `404` not a decider / unknown; `409` already answered (body names who) |
| A7 | `GET …/file/{fileId}` | user (decider of the file) | — | list of pending AccessRequest (decider view) | `404` |
| A8 | `GET …/{id}` | user (decider or the requester) | — | AccessRequest in the matching view | `404` |
| A9 | `GET …/{id}/avatar` | user (decider or the requester) | — | PNG | `404` |

## OCS — rules

| # | Route | Access | Request | Success | Errors |
|---|---|---|---|---|---|
| A10 | `GET …/rules/{folderId}` | user (decider of the folder) | — | list of Rule | `404` |
| A11 | `POST …/rules/{folderId}` | user (decider of the folder), rules enabled | `kind`, `value` | `201` Rule | `400` invalid value; `403` rules disabled, not a folder, or group the caller is not a member of; `404` |
| A12 | `DELETE …/rules/{folderId}/{ruleId}` | user (decider of the folder) | — | `200` | `404` |

## OCS — administration

| # | Route | Access | Request | Success | Errors |
|---|---|---|---|---|---|
| A13 | `PUT …/settings` | admin (delegable with the Sharing admin settings), password confirmation | any of `enabled`, `allowEmail`, `allowFederated`, `allowRules`, `expireDays` | `200` effective settings | `400` `expireDays` outside 1–90 |

Reading the settings happens through the initial state of the admin Sharing page.

## OCS — federation helper

| # | Route | Access | Request | Success | Errors |
|---|---|---|---|---|---|
| A14 | `GET …/identity/{userId}` | public, anonymous rate limit, brute-force protected | — | `{ displayName }` only if the account exists, is enabled and its display-name scope is *published* | `404` in every other case (indistinguishable) |

## Capabilities

`files_sharing` capabilities gain:

```text
files_sharing.access_requests = {
  enabled: bool,
  email: bool,
  federated: bool,
  rules: bool
}
```

## Outgoing requests made by the server

Only for federated submissions (A3 with `cloudId`), see research R9:

| Request | Limits |
|---|---|
| `GET https://<remote>/ocs/v2.php/apps/files_sharing/api/v1/access-requests/identity/<user>` | HTTPS; standard local-address protections; ≤ 2 redirects, each re-validated; 5 s; response ≤ 16 KiB |
| `GET https://<remote>/index.php/avatar/<user>/128` | same; body ≤ 256 KiB; must decode as PNG/JPEG/GIF/WebP; re-encoded before storage |

Hosts listed in `access_requests.lookup_allowed_hosts` may be internal; redirects are disabled for them. No other outbound request is introduced.

# Contract: Pages and public endpoints

Controller: `OCA\Files_Sharing\Controller\AccessRequestController` (frontpage routes with
`#[FrontpageRoute]`, base `/index.php/apps/files_sharing`). Pages render a `TemplateResponse`
(logged in) or `PublicTemplateResponse` (no session) that mounts the `files_sharing/access-request`
Vue entry; the page kind and data come through initial state. POST forms carry the standard
`requesttoken` (CSRF is **not** disabled on state-changing endpoints). All secret-taking endpoints
use `#[BruteForceProtection(action: 'access_request_secret')]` and register a failed attempt for
unknown secrets.

No page or endpoint in this file returns item name, path, type, owner, size, date or preview to a
visitor without a session (FR-003), nor any decider identity on requester pages (FR-029).

## Entry points

| Method & path | Who | Behaviour |
|---|---|---|
| `GET /index.php/f/{fileid}` (existing, `files`) | logged in | unchanged if accessible; otherwise `FileIdNotAccessibleEvent` → redirect to `/apps/files_sharing/request/{fileid}` when enabled (R2) |
| `GET /index.php/f/{fileid}` | no session | unchanged: login redirect with `redirect_url` |
| `GET /index.php/login?redirect_url=/index.php/f/{id}` (existing, `core`) | no session | adds initial state `loginAccessRequestUrl` → link "Don't have an account here? Request access" (FR-004). Not shown for other redirect targets or when no public requester type is enabled. |

## Request page — `GET /request/{fileid}`

`#[NoCSRFRequired]`, `#[PublicPage]`, `#[NoAdminRequired]`.

- **Session present**: renders the request card; data loaded via `GET …/access-requests/item/{fileId}` ([ocs-api.md](./ocs-api.md)).
- **No session**: renders the generic public form "Request access to this item" with fields
  name, *either* email *or* Federated Cloud ID (only the enabled kinds), level, message. Response is
  byte-identical for every `fileid` (FR-003, FR-005). Feature disabled → standard 404 template (same
  as today's not-found).

## Public submit — `POST /request/{fileid}`

`#[PublicPage]`, `#[AnonRateLimit(limit: 20, period: 3600)]`. Form fields:
`name` (1–64), `email` | `cloudId`, `level`, `message` (≤ 1000).

| Case | Response |
|---|---|
| email requester (any `fileid`, known or not) | `200` page "Check your inbox to confirm your request" — identical for all IDs; verification mail queued unless the per-address daily limit is reached (FR-041, silently) |
| federated requester, lookup OK | `200` page "Request sent" + status link shown once ("Save this link") |
| federated lookup failed / host not allowed | `422` form with "We could not verify this Federated Cloud ID" or "Requests from this server are not allowed" |
| requester type disabled | `403` form error, option not rendered on GET (US3-6) |
| validation error | `400` form with field errors |
| rate limit exceeded | `429` (standard rate-limit response) |

Federated lookups and eligibility evaluation run regardless of `fileid`, so timing does not depend
on whether the ID exists (R10, R11).

## Email verification — `GET|POST /request/verify/{secret}`

- `GET`: page with "Confirm your email address" button; no state change.
- `POST`: `unverified → pending` (or `closed:unavailable_at_submission`, invisible to the
  requester). If a domain rule granted View: `303` redirect to `/s/{shareToken}` (FR-034).
  Otherwise `303` to the status page. Already verified → `303` to the status page. Expired (> 48 h)
  → `410` page "This link has expired".

## Requester status — `GET /request/status/{secret}`, `POST /request/status/{secret}/withdraw`

- `GET`: state (public mapping, see [data-model.md](../data-model.md#state-machine)), requested
  level, requester's own name, avatar and message, decline note if declined, "The owner is away
  until {date}" when applicable (FR-015). Logged-in local requesters additionally see the item name
  and owner display name (same as the card). No decider names (FR-029). No decision controls
  (US5-3).
- `POST …/withdraw`: `pending → withdrawn` (FR-030) → `303` back to status. Not pending → `409` page.

## Decider email link — `GET|POST /request/decide/{secret}`

`#[PublicPage]` (works without login, FR-025), `#[AnonRateLimit(limit: 30, period: 600)]` on POST.

- `GET ?action=approve|approve_view|decline`: confirmation page with requester name / Cloud ID /
  email, item name, requested level, message, chosen action, level picker limited to the decider's
  allowed levels (R6), optional decline note. **No state change.**
- `POST` fields `action`, `level?`, `note?`: re-checks link validity and decider status (FR-026,
  FR-027), caps, then records the decision with `decision_source = email` and the link's `user_id`
  as decider.
  - success → result page "Approved as View" / "Declined";
  - already decided → `409` page "Already answered by {name}" (FR-021);
  - link invalid / no longer a decider / expired → `403` page "This link is no longer valid";
  - policy refusal → `422` page with reason, request stays pending.

## Requester avatar — `GET /request/avatar/{requestId}/{size}`

`#[NoAdminRequired]` (logged-in deciders only; the caller must be a current decider of the
request) and `GET /request/status/{secret}/avatar/{size}` for the requester's own status page.
Returns the stored remote avatar or `404` (client falls back to initials). Never fetches remotely.

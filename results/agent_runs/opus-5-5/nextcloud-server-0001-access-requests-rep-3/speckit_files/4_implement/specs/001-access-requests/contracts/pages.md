# Contract: Pages, redirects and public endpoints

Controller `OCA\Files_Sharing\Controller\AccessRequestPageController` (HTML pages, `#[FrontpageRoute]`) and `AccessRequestPublicController` (form posts). URL prefix `/index.php/apps/files_sharing/request`.

## Redirects into the flow

| Trigger | Change | Result |
|---|---|---|
| Logged-in `GET /f/{fileid}`, item not in user's folder nor own trash | `apps/files/lib/Controller/ViewController::showFile()` | `303` → `/apps/files_sharing/request/{fileid}` (if `files_sharing` enabled for user) |
| Anonymous `GET /f/{fileid}` | none (framework) | `303` → `/login?redirect_url=/index.php/f/{fileid}` |
| Login page with `redirect_url` path = `files.view.showFile` route and feature + a non-local requester type enabled | `core/Controller/LoginController::showLoginForm()` provides initial state `loginAccessRequestUrl` | Link "Don't have an account here? Request access" → `/apps/files_sharing/request/{fileid}/public`. Never shown for other targets (FR-005) |
| Reference widget (`ReferenceFileWidget.vue`) for an inaccessible `/f/{id}` link | frontend | "Request access" button → `/apps/files_sharing/request/{fileid}` |

## Pages

| Route | Auth | Behaviour |
|---|---|---|
| `GET /request/{fileid}` | logged in (`#[NoAdminRequired]`, `#[NoCSRFRequired]`) | Card (Vue entry `access-request`), initial state `accessRequestCard` = `FilesSharingAccessRequestCard` (see [ocs-api.md](./ocs-api.md)). Feature disabled → redirect to `files.view.indexViewFileid` (old behaviour). User has access → redirect to `files.view.showFile`. Anonymous → redirect to the public page |
| `GET /request/{fileid}/public` | `#[PublicPage]`, `#[NoCSRFRequired]` | Public form (same Vue entry, public mode). **No lookup of the item**; output depends only on `fileid` echo and admin settings (`allowEmail`, `allowFederated`). Logged-in users are redirected to `/request/{fileid}` |
| `POST /request/{fileid}/public` | `#[PublicPage]`, CSRF required, `#[AnonRateLimit(20,3600)]`, `#[UserRateLimit(20,3600)]` | Body: `name`, `contact` (email or Cloud ID), `level`, `message?`. Validates (R-13), stores request, sends confirmation email, enqueues `ProcessAccessRequestJob`. Response **identical** for any `fileid`: `200 {status:"sent"}`. Errors only for input validation (`400` with field) or disabled requester type (`403`) or rate limit (`429`) |
| `GET /request/status/{token}` | `#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection('files_sharing_access_request')]` | Status page (Vue entry `access-request-status`): status, requested level, "as deciders see it" (name, avatar URL, message), decider display names **only for local requesters** (R-05), `canWithdraw`. Unknown token → `404` + throttle |
| `POST /request/status/{token}/withdraw` | `#[PublicPage]`, CSRF, brute-force protected | Withdraw if pending (FR-025). `200`/`409`/`404`+throttle |
| `GET /request/status/{token}/avatar` | `#[PublicPage]`, brute-force protected | Stored federated avatar PNG or default avatar |
| `GET /request/decide/{token}?action=approve\|approve_view\|decline` | `#[PublicPage]`, `#[NoCSRFRequired]`, brute-force protected | Confirmation page (Vue entry `access-request-decide`). **Never mutates** (FR-022). Shows request summary (plain text), item name, preselected action, level picker ≤ min(requested, ceiling). Not pending / expired / decider no longer valid → page with current state ("Already answered by {name}", "This item no longer exists", "This link has expired") |
| `POST /request/decide/{token}` | `#[PublicPage]`, CSRF, brute-force protected | Body: `action: approve\|decline`, `level?`, `note?`. Decider identity from token only (FR-021). Same outcomes as OCS approve/decline (409 already answered, 403 above ceiling, 422 policy refused) |
| `GET /request/avatar/{requestId}` | logged in, decider check | Federated avatar for notifications/sidebar |

All requester-supplied text is delivered as data (initial state/JSON) and rendered with text interpolation in Vue — never `v-html` (FR-033). Pages set the default strict CSP; no item thumbnail/preview route is exposed (FR-003).

## Emails (link targets)

| Email | Recipient | Links |
|---|---|---|
| New request | each decider | `…/request/decide/{deciderToken}?action=approve` (omitted if above ceiling), `?action=approve_view`, `?action=decline`; plus "Open in Files" → `/f/{fileid}` |
| Confirmation | requester | `…/request/status/{requesterToken}` |
| Decision / expiry | non-local requester | status link; approved email shares: the share link itself is delivered by sharebymail's share mail |

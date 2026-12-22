# Contract: HTML pages and public endpoints

Every page is a `TemplateResponse` (`PublicTemplateResponse` for public pages) rendered by
`OCA\Files_Sharing\Controller\AccessRequestPageController`. A Vue entry point
(`apps/files_sharing/src/accessRequest.ts`, added to `vite.config.ts` as `files_sharing/access-request`)
reads the initial state. Routes use `#[FrontpageRoute]`, and URLs are relative to
`/index.php/apps/files_sharing`.

**Uniformity invariant (FR-002, SC-007)**: for the pages marked ⚖, the status code, headers,
template and initial state depend only on the numeric `fileid`, the session state (logged in or
not) and the admin flags. They never depend on whether the item exists or who can see it. A test
asserts byte-identical bodies (after removing the CSRF token and nonce) for existing, missing,
trashed, out-of-scope and other-owner IDs.

---

## `GET /f/{fileid}` (existing, `files` app) — changed

| Caller | Result |
|---|---|
| Logged in, can open the item | Unchanged: redirect into Files (FR-004). |
| Logged in, item in own trash | Unchanged: redirect to the trash bin view. |
| Logged in, otherwise | `303` → `/apps/files_sharing/access-request/{fileid}` (when `files_sharing` is enabled). |
| Not logged in | Unchanged: redirect to `/login?redirect_url=/index.php/f/{fileid}` (the login page then shows the request link, see below). |

## ⚖ `GET /access-request/{fileid}` — logged-in request page (US1)
`#[NoAdminRequired] #[NoCSRFRequired]`. `fileid` requirement: `\d+`.

- Master switch off → 303 to `files.view.indexViewFileid` (the old "not found" behaviour).
- Initial state `files_sharing/accessRequest`: `{ fileId, mode: 'user', levels: ['view','edit','edit_share'] }`.
- The page shows the generic text "You don't have access to this item", the level picker, the
  message box (counter up to 1 000) and **Request access**. After submitting, or when
  `GET /access-requests/mine` returns an open request, it shows "Request sent. We'll let you know."
  with **Withdraw**. When the response is `already_has_access`, the page navigates to `redirect`.
- No item name, type, owner, path, size, date or thumbnail (FR-002).

## ⚖ `GET /access-request/{fileid}/public` — public request page (US4)
`#[PublicPage] #[NoCSRFRequired]`. If a user is logged in → 303 to the logged-in page.

Initial state: `{ fileId, mode: 'public', allowEmail: bool, allowFederated: bool }`. If both are false,
the page shows "Requests are not available" for every ID.

Form: name (1–64), a radio choice "I don't have an account" (email) / "I have an account on another
Nextcloud" (Cloud ID), the matching input, level, message.

### ⚖ `POST /access-request/{fileid}/public`
`#[PublicPage] #[AnonRateLimit(limit: 20, period: 3600)] #[BruteForceProtection(action: 'access_request_submit')]`.
CSRF is required (the form carries `requesttoken`).

Body: `{ name, type: 'email'|'federated', email?, cloudId?, level, message? }`

| Status | JSON | When |
|---|---|---|
| 202 | `{ status: 'confirm_email' }` | type = email (US4-AS3). Confirmation and status email sent. |
| 202 | `{ status: 'sent', statusUrl: string }` | type = federated (US4-AS4). A federated requester has no email address, so the status link is returned once and shown on the page to copy or bookmark (research R22). |
| 400 | `{ error: 'invalid_input', fields: string[] }` | Validation, or a type that is disabled (US4-AS8). `throttle()` is called. |
| 429 | – | More than 20 per IP per hour (US4-AS9). |

The responses are identical for every `fileid`.

---

## Requester status page (US5, FR-027–029)

### `GET /access-request/status/{token}`
`#[PublicPage] #[NoCSRFRequired] #[BruteForceProtection(action: 'access_request_token')]`.
An unknown token gives `404` with the generic "This link is invalid or has expired" and calls
`throttle()`.

Initial state `files_sharing/accessRequestStatus`:

```ts
{
  status: PublicStatus,             // see data-model mapping
  needsEmailConfirmation: boolean,
  requestedLevel: Level,
  decidedLevel: Level | null,
  declineNote: string | null,
  requester: { name: string, avatarUrl: string | null, identifier: string, type: RequesterType, verified: boolean },
  message: string | null,
  createdAt: number, expiresAt: number,
  item: { name: string, url: string } | null, // only when approved AND the share still exists
  canWithdraw: boolean,
}
```

Never included: deciders' identities, decider names (the decline is shown without a name), decision
links, the file path (FR-028, US5-AS2).

### `POST /access-request/status/{token}/confirm`
CSRF required. Turns an `unconfirmed` request into `received` (FR-010) and starts processing. The
emailed link opens the status page, which shows a **Confirm my email address** button.
Opening the link alone confirms nothing, which is resilient to link scanners.

### `POST /access-request/status/{token}/withdraw`
CSRF required. Turns an open request into `withdrawn`. Returns 200 or 409 if the request is not open.

The status token grants no decision capability. No decision route accepts it (US5-AS4).

---

## Decider email decision page (US2, FR-016/017)

### `GET /access-request/decide/{token}?action=approve|approve_view|decline`
`#[PublicPage] #[NoCSRFRequired] #[BruteForceProtection(action: 'access_request_token')]`. Changes no
state.

- Valid link: a summary card (requester name, avatar, type, "unverified" marker, item name, requested
  level, message) shown to the decider the link was issued to. The item name may be shown because
  the token proves the link was issued to a decider. A level picker capped at
  `maxGrantableLevel`, a note field for decline, and one **Confirm** button for the preselected
  action. A footer says "You are acting as {decider display name}".
- Invalid, used, expired, withdrawn or decided request, or the recipient is no longer a decider: a page with
  the current state ("Already answered by {name}", "This request was withdrawn", "expired",
  "You can no longer decide on this request") and no form (US2-AS3, US2-AS8). Unknown token → 404
  and `throttle()`.

### `POST /access-request/decide/{token}`
`#[PublicPage] #[AnonRateLimit(limit: 60, period: 3600)] #[BruteForceProtection(action: 'access_request_token')]`.
CSRF is required.

Body: `{ action: 'approve'|'decline', level?: Level, note?: string }`. The decider is taken from the
link row only. It calls the same `DecisionService::decide()` as OCS with `via = email`. It then renders
the result page (approved / declined / the same errors as the OCS contract, in human form).

---

## Login page (FR-003)

When `redirect_url` is exactly the path of `files.view.showFile` with a decimal `fileid`, and the
master switch is on, initial state `files_sharing/loginAccessRequestUrl` =
absolute URL of `GET /access-request/{fileid}/public`. `core/src/views/Login.vue` renders below the
form: "Don't have an account here? **Request access**". For any other redirect, the state is not
provided and nothing is rendered.

---

## Admin settings (FR-032)

These fields are added to the sharing admin section (`apps/settings/src/sections/sharing`) under the
heading **Access requests**:

| Control | Config key | Notes |
|---|---|---|
| Toggle "Allow people to request access to files and folders" | `access_requests_enabled` | When off, all other controls are disabled. |
| Toggle "Allow requests from people without an account" | `access_requests_allow_email` | Shows the effective default when unset. Disabled with a hint if share-by-mail is unavailable. |
| Toggle "Allow requests from people on other servers" | `access_requests_allow_federated` | Same, for outgoing federated sharing. |
| Toggle "Allow automatic approval rules" | `access_requests_allow_rules` | |
| Number "Requests expire after N days" (1–90) | `access_requests_expiry_days` | Validated client- and server-side (the ConfigLexicon clamps it). |

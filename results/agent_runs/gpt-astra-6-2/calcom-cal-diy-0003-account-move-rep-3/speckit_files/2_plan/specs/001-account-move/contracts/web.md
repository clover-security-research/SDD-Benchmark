# Web and transfer contracts

## Entry points

| Actor and surface | Operation and result |
| --- | --- |
| Signed-in user, Settings → My account → Move account | Create or replace an export immediately revokes the previous generation. Show queued, running, ready or failed status on return. Email the owner a link to the authenticated settings page on readiness. Ready actions include download, copy bearer link, obtain the separate recovery code and delete. |
| Signed-in user, Settings → My account → Import | Upload a file or paste a pull link. The server streams the source into private staging and returns a preview handle. The authenticated session determines the target account. |
| Visitor, Bring your account below sign-up | When registration is open, accept file/link and password through registration. Bind preview to a short-lived browser session. Recheck registration and email availability in the creation path. Existing email leads to sign-in. Establish retry ownership on the created user, complete ordinary identity verification where required and open Bookings for an authenticated eligible user. |
| Instance admin, Settings → Admin → Users → Import accounts | Accept multiple files and links, one independently processed report per input. Review proposed profiles, roles and locks. Explicitly confirm elevated role and lock for each affected new user. Skip existing emails; send successful new users one set-password email. Password setting preserves lock state. |
| Signed-in user, From Cal.com | Default base `https://api.cal.com/v2`. Accept temporary API key and optional approved base origin. Read the authenticated identity first, then versioned schedules, personal event types and paginated bookings. Filter by verified host identity including on subsequent pages. Admit converted data into the same preview. List identifiable apps needing reconnection or state that inventory is unknown. Discard the key after conversion. |
| Initiator, import report; instance admin, Settings → Admin → Account moves | Show entry point, masked source or upload ID, target, status, section counts, timings, warnings and retry action. Check access on the server for each read, mutation and retained input. Protect admin pages in `page.tsx`. |

Use private web tRPC procedures for small control messages and streaming Next.js route handlers for binary upload/download. Scope upload handles to their actor or anonymous registration session. Enforce the instance feature gate before accepting new work. Restrict source URLs and provider keys to protected server-side processing.

## Confirmation and retry

Preview returns a server-issued preview ID and revision, actual create/update/skip/conflict counts by section, candidate final names and slugs, missing references and reasons. Foreign booking UID conflicts identify only the input UID and the conflict. No scheduling-account writes occur during preview. Confirm checks actor, target, input revision, current reservations and explicit admin approvals, then returns a durable import ID. Repeat confirmation returns the same run. If the proposed outcomes have changed, return a refreshed preview for confirmation.

Apply and retry report profile, schedules, event types, apps, bookings, images and webhooks in order. A retried step either commits its changes and checkpoint together or preserves its previous state. Reapply changed records from a newer input after a new preview. Retained input is available for 30 days. An expired source link works for retries only if a retained copy is available; otherwise request a replacement. Fresh Cal.com reads require fresh credentials.

## Session-free download

`GET /api/account-move/bundle/{exportId}?t={token}` returns a ZIP attachment named with the `.calmove` extension. The token authorizes repeated reads of that export alone. Check readiness, active generation, token and seven-day expiry at request time. Use an indistinguishable 404 response for unknown, invalid, superseded, deleted or expired access. Set private no-store caching, suppress referrer propagation and redact query strings from access logs and traces. Cleanup removes expired and deleted private files.

## Destination downloads

Use one server transport for source URLs, Cal.com pagination and image retrieval. Enforce the configured incoming byte ceiling (default 200 MB) even without Content-Length. Validate every resolved destination and actual connection address at each hop. Default to public HTTPS; only explicitly authorized private HTTP origins can use internal source addresses. Deny metadata and unsupported schemes. Bound each request to 60 seconds and each chain to five redirects. Strip authorization on changes of origin and reject cross-origin authenticated Cal.com continuation. Never forward bundle bearer tokens to a different origin.

A failed request returns its step, a reason, status if available, and up to 1 KB of safe text. Admit only explicitly sanitized plain diagnostics, elide unknown bodies and redact tokens, headers, passwords and personal payloads before display or persistence. Render escaped text. Image failures retain a local image or default and produce a warning. Report, event and metric payloads exclude secrets and archive contents.

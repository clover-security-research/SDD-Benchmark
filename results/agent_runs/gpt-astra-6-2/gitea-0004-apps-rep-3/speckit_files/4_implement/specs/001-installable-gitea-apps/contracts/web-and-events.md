# Browser, protocol and delivery contracts

## Browser interactions

- The Apps area in personal and organization settings lists registrations, keys and deliveries. An owner can rotate either of two active keys. Registration displays App ID and client credentials, and key creation offers a one-time PEM download. Duplicate slug, occupied bot name, owner quota or key quota returns a field or form error before committing changes.
- The `/apps` directory lists public profiles. Direct links to `/apps/{slug}/installations/new` apply the same installability checks. The owner reviews account, requested permissions, events and all/selected repositories in plain language. A successful confirmation redirects to the chosen registered callback with `installation_id`. Private registrations can be newly installed only on the owning account. Existing reviewed installations survive visibility changes.
- Account settings list installations, approved scope, pending changes and suspend/restore/uninstall controls. Email and in-app notifications identify changes. Mark each changed permission or event “Updated” and show before/after values. Review confirms the displayed revision. Repository admins can inspect coverage and send an install request to the account owners. Only a covering installed bot is selectable in a repository's protected-branch push, merge or bypass allowlist.
- The site administration Apps page lists registrations with installation counts and instance suspension controls. Gate all credential paths and delivery workers on the instance Apps switch. Suspension blocks the next affected operation and restoration permits new credentials.

## Manifest handoff and logo field

A developer website submits a form using POST to `/user/settings/apps/new` or `/org/{org}/settings/apps/new`, with a JSON `manifest` field and optional opaque `state`. This entry point stages a preview after sign-in and owner validation. A separate same-origin, CSRF-protected confirmation creates the app. Bind the preview to the submitting developer, owning account, immutable reviewed values and validated return destination. Recheck ownership, quota and unique names at confirmation.

| Manifest field | Meaning |
| --- | --- |
| name, url, description, logo_url | Display name, homepage, descriptive text, remote logo. Derive the slug from the name and display it for review |
| hook_attributes.url, hook_attributes.active | Destination and outbound delivery switch |
| redirect_url | Absolute HTTPS return address on the submitting website’s origin, with no userinfo or fragment |
| callback_urls | Approved absolute OAuth and installation callback addresses |
| public | Public or private registration |
| default_permissions, default_events | Requested permissions map and event-name array |

Validate submitted URLs and permission/event combinations before confirmation. Display errors beside fields while retaining safe submitted values and masking secrets. Redirect successful confirmation with `code` and the original `state` to the validated return address. The conversion operation in [the REST contract](rest.md) consumes the code in one transaction within ten minutes. Generate the webhook secret and first key during confirmation and discard temporary private material after handoff or expiry.

Preview and logo edits fetch approved public or explicitly allowed internal image sources using the instance security egress policy. Validate scheme, host and resolved destination on each hop including redirects. Limit the entire operation to ten seconds, five redirects and LOGO_MAX_SIZE bytes. Decode bounded image dimensions before resizing and store the resulting 256 × 256 avatar for local rendering. For a permitted source with unusable content, show available HTTP status and media type. Show at most 2 KB of escaped, positively recognized non-sensitive diagnostic text; use a generic message for unclassifiable text. Omit response content and credentials for any denied destination or redirect. Render a staged local logo in preview.

## Git, LFS and package clients

Authenticate Git HTTPS using HTTP Basic with the issued installation token as password and the app bot login. Require contents read for fetch/clone and contents write for pushes. Enforce normal protected-branch checks after confirming coverage. LFS batch, downloads, uploads, verify and lock operations apply the matching contents permission. Bind any follow-up transfer authority to the installation and recheck before serving bytes. Packages use the registry's existing authentication exchange, with packages read for listing/pull and packages write for publish/delete. Bind derived registry credentials to the installation; on each operation require a determinable covered repository. Filter paged results, totals and manifests to that scope. Owner-only or unlinked package operations require an unambiguous covered repository before disclosing or changing data.

## Webhook events

Deliver JSON to the registration's single configured destination. Preserve the Gitea repository event shape and existing event name/type headers. Include `installation: {id, account: {id, login, type}}` on each app payload. Set `X-Gitea-Delivery` to the deliverer's UUID and `X-Gitea-Signature` to the existing hex HMAC-SHA256 over the exact body, keyed by the app webhook secret.

| Subscription | Required approved read permission |
| --- | --- |
| push, create, delete | contents |
| issues, issue_comment | issues for issues, pull_requests for pull request comments |
| pull_request, pull_request_review | pull_requests |
| release | releases |
| status, check_run | statuses and checks respectively |
| repository | metadata on the covered repository |
| member | members on the installed organization, plus coverage for any attached repository |

The `installation` event identifies created, suspend, unsuspend and deleted actions. The `installation_repositories` event reports added or removed IDs and the installation account. Retain the minimal lifecycle payload needed to notify an app even when the change ended access. Ordinary events require an active installation, current coverage, accepted subscription and matching permission both when queued and immediately before every delivery. Skip all sends while Apps or outbound delivery are disabled. A lifecycle notice conveys only its own transition. Account suspension suppresses ordinary deliveries for that installation alone.

A 2xx response completes an attempt. Queue bounded retries for transport failure, HTTP 429 or 5xx after 1, 5 and 30 minutes. Revalidate on automatic retry and owner-triggered replay. Keep attempts linked to the original event and scope owner-visible results to that registration. Redelivery of a repository payload fails closed after access ends. Expose delivery time, status and identity without leaking configured secrets.
